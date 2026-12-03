import time
from pathlib import Path

import streamlit as st

import engine_adapter as engine
from ui.components import (
    render_end_banner,
    render_header,
    render_lights_out,
    render_message,
    render_loader,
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
    st.session_state.gm_busy = False  # True while the Game Master is writing a reply (input locked)
    st.session_state.gm_pending = None  # the queued turn: ("act", text) or ("hint", None)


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
    loading = st.empty()
    render_loader(loading, "The Game Master is setting up the room")
    start_game(pending)
    loading.empty()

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


# ───────────────────────── turn queue ─────────────────────────
# Sending an action (chat box, quick action or hint) only queues it and locks the controls. The page is
# then drawn with the chat box, quick actions and hint button disabled, the Game Master's reply is
# generated at the bottom of that run, and a final rerun unlocks everything. So a player can never
# send a second message while a reply is still being written.
def _can_send() -> bool:
    return game["status"] == "playing" and not st.session_state.get("gm_busy")


def queue_action(text: str) -> None:
    text = (text or "").strip()
    if not text or not _can_send():
        return
    st.session_state.messages.append({"role": "player", "text": text, "turn": game["turn"] + 1})
    st.session_state.gm_pending = ("act", text)
    st.session_state.gm_busy = True


def request_hint() -> None:
    if not _can_send():
        return
    st.session_state.messages.append({"role": "player", "text": "(asks the Game Master for a hint)", "turn": None})
    st.session_state.gm_pending = ("hint", None)
    st.session_state.gm_busy = True


busy = st.session_state.get("gm_busy", False)

# on_submit runs before this script, so this very run already draws the input locked.
st.chat_input(
    "What do you want to do?",
    key="chat_box",
    on_submit=lambda: queue_action(st.session_state.get("chat_box")),
    disabled=busy or game["status"] != "playing",
    max_chars=300,  # keeps one huge message from burning API credit
)

if err := st.session_state.pop("gm_error", None):
    st.toast(err)


# ───────────────────────── layout ─────────────────────────
render_sidebar(game, game["stages"], on_hint=request_hint, on_restart=restart_game, on_rooms=go_to_lobby,
               busy=busy)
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
        render_quick_actions(engine.quick_actions(game), on_pick=queue_action, disabled=busy)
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

inject_effects(plan)  # after the feed, so the message it animates is already on the page

# ───────────────────────── Game Master reply ─────────────────────────
# Runs only on the locked run drawn above (player's message already on the page, controls disabled).
# The chat box was already sent disabled; the dialog also covers the page until the reply is in.
if st.session_state.get("gm_pending"):
    loading = st.empty()
    render_loader(loading)  # modal "thinking" dialog: covers the page, so nothing can be clicked or sent
    # No Streamlit calls between claiming the turn and unlocking: an interrupted run (e.g. the
    # theme switch clicked mid-reply) then either leaves the turn queued for the next run or
    # has already finished it, so a turn is never lost or generated twice.
    kind, text = st.session_state.gm_pending
    st.session_state.gm_pending = None
    try:
        reply = engine.get_hint(game) if kind == "hint" else engine.take_action(game, text)
        st.session_state.messages.append(reply)
    except Exception as exc:  # keep the game usable: drop the unanswered message so it can be retried
        print(f"[turn error] {type(exc).__name__}: {exc}")
        if st.session_state.messages and st.session_state.messages[-1]["role"] == "player":
            st.session_state.messages.pop()
        st.session_state.gm_error = "The Game Master lost the thread. Please try that again."
    finally:
        st.session_state.gm_busy = False
    st.rerun()  # redraw with the reply and the controls unlocked
