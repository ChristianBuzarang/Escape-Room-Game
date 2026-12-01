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
from ui.styles import inject_css

st.set_page_config(
    page_title="Escape Room",
    page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
    layout="centered",
    initial_sidebar_state="expanded",
)
inject_css()


# ───────────────────────── state ─────────────────────────
def reset_game() -> None:
    st.session_state.game = engine.new_game()
    st.session_state.messages = [engine.intro_message(st.session_state.game)]
    st.session_state.lights_out_played = False  # lights-out animation plays once per defeat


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
    "What do you do?  e.g. examine the desk, try code 1234…",
    disabled=game["status"] != "playing",
)
if prompt:
    was_playing = game["status"] == "playing"
    with st.spinner("The Game Master consults the shadows…"):
        submit_action(prompt)
    if was_playing and game["status"] != "playing":
        st.rerun()  # re-render so the chat input disables on game end


# ───────────────────────── layout ─────────────────────────
render_sidebar(game, engine.STAGES, on_hint=request_hint, on_restart=reset_game)
render_header(engine.STAGES, game["stage"])

for msg in st.session_state.messages:
    render_message(msg)

if game["status"] == "playing":
    if len(st.session_state.messages) <= 2:
        render_quick_actions(["Look around", "Examine the desk", "Inspect the door"], on_pick=submit_action)
elif game["status"] == "lost":
    # Full-screen "lights out": animates only on the first render after defeat,
    # later reruns (e.g. opening the sidebar) show the settled dark state.
    render_lights_out(animate=not st.session_state.get("lights_out_played", False))
    st.session_state.lights_out_played = True
    with st.container(key="relight_zone"):
        st.button("Strike a new match", on_click=reset_game, key="replay")
else:
    render_end_banner(game["status"], game["turns_left"])
    _, mid, _ = st.columns([1, 2, 1])
    with mid.container(key="replay_zone"):
        st.button("Enter the study again", on_click=reset_game, key="replay")
