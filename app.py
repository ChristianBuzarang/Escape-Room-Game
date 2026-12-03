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
from ui.lobby import inject_lobby_css, render_lobby, render_lobby_sidebar
from ui.styles import inject_css
from ui.themes import ROOM_NOUN, resolve_theme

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


# ───────────────────────── state ─────────────────────────
# screen = "lobby" (pick a room) or "game" (playing / finished a room)
if "screen" not in st.session_state:
    st.session_state.screen = "lobby"
    st.session_state.results = {}  # room file -> {"stars": best stars} for every room escaped so far
    if engine.START_ROOM:  # ROOM_FILE in .env: skip the picker and start straight in that room
        st.session_state.pending_room = engine.START_ROOM


def start_game(path: str) -> None:
    st.session_state.game = engine.new_game(path)
    st.session_state.messages = [engine.intro_message(st.session_state.game)]
    st.session_state.screen = "game"
    st.session_state.lights_out_played = False  # lights-out animation plays once per defeat
    st.session_state.game_no = st.session_state.get("game_no", 0) + 1
    st.session_state.fx_done = set()  # message indexes whose sounds/typewriter already played
    st.session_state.start_ts = time.time()  # for the win-screen stats
    st.session_state.end_ts = None
    st.session_state.result_saved = False


def restart_game() -> None:
    start_game(st.session_state.game["room_file"])


def pick_room(path: str) -> None:
    # Starting a room can take a few seconds the first time (its search index is built), so the
    # click only records the choice; the page body below starts it behind a loading message.
    st.session_state.pending_room = path


def go_to_lobby() -> None:
    st.session_state.screen = "lobby"


pending = st.session_state.pop("pending_room", None)

# The look of the page follows the room being (or about to be) played; the picker uses the default backdrop.
if pending:
    _info = engine.room_info(pending)
    THEME = resolve_theme(_info["theme"], pending, _info["name"])
elif st.session_state.screen == "game":
    _g = st.session_state.game
    THEME = resolve_theme(_g["_room"].theme, _g["room_file"], _g["room_name"])
else:
    THEME = "default"
inject_css(dark=st.session_state.dark_mode, theme=THEME)
inject_lobby_css()


def toggle_dark_mode() -> None:
    st.session_state.dark_mode = not st.session_state.get("dark_mode", False)
    st.query_params["theme"] = "dark" if st.session_state.dark_mode else "light"


with st.container(key="theme_zone"):
    st.button(
        "Theme",
        key="dark_mode_btn",
        on_click=toggle_dark_mode,
        help="Switch to light parchment" if st.session_state.dark_mode else "Switch to dark mode",
    )

if pending:
    with st.spinner("The Game Master is setting up the room"):
        start_game(pending)

# ───────────────────────── room picker ─────────────────────────
if st.session_state.screen == "lobby":
    render_lobby_sidebar()
    render_lobby(engine.list_rooms(), st.session_state.results, on_pick=pick_room,
                 difficulty_info=engine.DIFFICULTY)
    # leaving a game stops its room sounds; the plan id is per game so it only fires once
    inject_effects({"id": f"leave-{st.session_state.get('game_no', 0)}", "tw": False, "twStart": 0, "twMs": 0,
                    "before": [], "after": [], "event": "leave", "theme": "study"})
    st.stop()

# ───────────────────────── the game ─────────────────────────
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
    max_chars=300,  # keeps one huge message from burning API credit
)
if prompt:
    was_playing = game["status"] == "playing"
    with st.container(key="gm_spinner"):
        with st.spinner("The Game Master dips the quill"):
            submit_action(prompt)
    if was_playing and game["status"] != "playing":
        st.rerun()  # re-render so the chat input disables on game end


# ───────────────────────── layout ─────────────────────────
render_sidebar(game, game["stages"], on_hint=request_hint, on_restart=restart_game, on_rooms=go_to_lobby)
render_header(game["stages"], game["stage"], just_solved=game.get("just_solved", False),
              room_name=game["room_name"], difficulty=game["difficulty"], theme=THEME)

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

place = ROOM_NOUN.get(THEME, "room")

if game["status"] == "playing":
    if len(st.session_state.messages) <= 2:
        render_quick_actions(engine.quick_actions(game), on_pick=submit_action)
elif game["status"] == "lost":
    # Full-screen "lights out": animates only on the first render after defeat,
    # later reruns (e.g. opening the sidebar) show the settled dark state.
    animate_lights = not st.session_state.get("lights_out_played", False)
    render_lights_out(animate=animate_lights, theme=THEME)
    if animate_lights:
        plan = lights_out_plan(st.session_state.game_no, THEME)  # candle-snuff sound, timed to the flame dying
    st.session_state.lights_out_played = True
    with st.container(key="relight_zone"):
        st.button("Strike a new match", on_click=restart_game, key="replay")
    with st.container(key="lostrooms_zone"):
        st.button("Choose another room", on_click=go_to_lobby, key="rooms_after_loss")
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
        if not st.session_state.result_saved:  # remember it for the room picker (keep the best stars)
            best = st.session_state.results.get(game["room_file"], {}).get("stars", 0)
            st.session_state.results[game["room_file"]] = {"stars": max(best, stats["stars"])}
            st.session_state.result_saved = True
    render_end_banner(game["status"], game["turns_left"], delay_ms=banner_delay, stats=stats, theme=THEME)
    _, mid, _ = st.columns([1, 2, 1])
    with mid.container(key="replay_zone"):
        st.button(f"Enter the {place} again", on_click=restart_game, key="replay")
    with mid.container(key="endrooms_zone"):
        st.button("Choose another room", on_click=go_to_lobby, key="rooms_after_win")

inject_effects(plan)  # last, so the message it animates is already on the page
