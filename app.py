import time
from pathlib import Path

import streamlit as st

import engine_adapter as engine
from ui.components import (
    render_end_banner,
    render_header,
    render_lights_out,
    render_message,
    render_quick_actions,
    render_sidebar,
)
from ui.effects import inject_effects, lights_out_plan, plan_for_turn
from ui.styles import inject_css
from ui.themes import ROOM_NOUN, theme_for

st.set_page_config(
    page_title="Escape Room",
    page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
    layout="centered",
    initial_sidebar_state="expanded",
)

# Theme: "Dark Mode" (dark scrolls) is a switch in the sidebar. Off = the original parchment look.
# The choice is remembered in the URL (?theme=dark) so a browser refresh keeps it.
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = st.query_params.get("theme", "light") == "dark"
if "selected_room" not in st.session_state:
    st.session_state.selected_room = engine.ROOM_FILE

selected_room = st.session_state.selected_room
# Each room has its own look + sound pack ("study", "ship"), picked from the room's name.
THEME = theme_for(selected_room, engine.room_name(selected_room))
STAGES = engine.room_stages(selected_room)
inject_css(dark=st.session_state.dark_mode, theme=THEME)


# ───────────────────────── state ─────────────────────────
def reset_game() -> None:
    st.session_state.game = engine.new_game(room_file=st.session_state.selected_room)
    st.session_state.messages = [engine.intro_message(st.session_state.game)]
    st.session_state.lights_out_played = False  # lights-out animation plays once per defeat
    st.session_state.game_no = st.session_state.get("game_no", 0) + 1
    st.session_state.fx_done = set()  # message indexes whose sounds/typewriter already played
    st.session_state.start_ts = time.time()  # for the win-screen stats
    st.session_state.end_ts = None


def on_room_change() -> None:
    st.session_state.selected_room = st.session_state.room_select
    reset_game()


if "game" not in st.session_state:
    reset_game()

game = st.session_state.game


def submit_action(text: str) -> None:
    text = text.strip()
    if not text or game["status"] != "playing":
        return
    st.session_state.messages.append({"role": "player", "text": text, "turn": game["turn"] + 1})
    st.session_state.messages.append(engine.take_action(game, text))


def request_hint() -> None:
    if game["status"] != "playing":
        return
    st.session_state.messages.append({"role": "player", "text": "(asks the Game Master for a hint)", "turn": None})
    st.session_state.messages.append(engine.get_hint(game))


# Read the chat input first so the sidebar and feed render the updated state on this same run.
prompt = st.chat_input(
    "What do you want to do?",
    disabled=game["status"] != "playing",
)
if prompt:
    was_playing = game["status"] == "playing"
    with st.spinner("The Game Master dips the quill"):
        submit_action(prompt)
    if was_playing and game["status"] != "playing":
        st.rerun()  # re-render so the chat input disables on game end


# ───────────────────────── layout ─────────────────────────
render_sidebar(
    game,
    STAGES,
    on_hint=request_hint,
    on_restart=reset_game,
    rooms=engine.ROOMS,
    selected_room=selected_room,
    on_room_change=on_room_change,
)
render_header(STAGES, game["stage"], just_solved=game.get("just_solved", False))

# Effects for the newest Game Master message: sounds + typewriter text. Each message is
# animated once (tracked in fx_done) so later reruns, e.g. opening the sidebar, stay quiet.
messages = st.session_state.messages
last = len(messages) - 1
plan = None
if last >= 0 and messages[last]["role"] == "gm" and last not in st.session_state.fx_done:
    st.session_state.fx_done.add(last)
    prev = messages[last - 1]["text"] if last > 0 and messages[last - 1]["role"] == "player" else ""
    plan = plan_for_turn(f"{st.session_state.game_no}-{last}", prev, messages[last], is_intro=(last == 0),
                         theme=THEME, turns_left=game["turns_left"], max_turns=game["max_turns"])

for i, msg in enumerate(messages):
    render_message(msg, fresh=plan if (plan and i == last) else None)

if game["status"] == "playing":
    if len(st.session_state.messages) <= 2:
        quick = game.get("quick_actions") or ["Look around", "Examine the desk", "Inspect the door"]
        render_quick_actions(quick, on_pick=submit_action)
elif game["status"] == "lost":
    # Full-screen "lights out": animates only on the first render after defeat,
    # later reruns (e.g. opening the sidebar) show the settled dark state.
    animate_lights = not st.session_state.get("lights_out_played", False)
    render_lights_out(animate=animate_lights, theme=THEME)
    if animate_lights:
        plan = lights_out_plan(st.session_state.game_no, THEME)  # candle-snuff sound, timed to the flame dying
    st.session_state.lights_out_played = True
    with st.container(key="relight_zone"):
        st.button("Strike a new match", on_click=reset_game, key="replay")
else:
    banner_delay = plan["endMs"] + 200 if plan and plan.get("event") == "game_won" else 0
    if st.session_state.get("end_ts") is None:
        st.session_state.end_ts = time.time()  # freeze the clock when the game ends
    stats = None
    if game["status"] == "won":
        hints = sum(game["_engine"].hints_used.values()) if "_engine" in game else 0
        used = game["max_turns"] - game["turns_left"]
        stars = 3 - (1 if hints > 2 else 0) - (1 if game["turns_left"] < game["max_turns"] / 3 else 0)
        stats = {"turns_used": used, "max_turns": game["max_turns"], "hints": hints,
                 "seconds": st.session_state.end_ts - st.session_state.start_ts, "stars": max(1, stars)}
    render_end_banner(game["status"], game["turns_left"], delay_ms=banner_delay, stats=stats, theme=THEME)
    _, mid, _ = st.columns([1, 2, 1])
    with mid.container(key="replay_zone"):
        st.button(f"Enter the {ROOM_NOUN.get(THEME, 'study')} again", on_click=reset_game, key="replay")

inject_effects(plan)  # last, so the message it animates is already on the page
