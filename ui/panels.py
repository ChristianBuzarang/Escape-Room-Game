"""Sidebar panels: choose a room / difficulty / upload a room, and save / resume.

Every widget here uses an on_change / on_click callback. Callbacks run BEFORE the page is
redrawn, so switching rooms, restoring a save, etc. is reflected on the same run.
"""

import json
from datetime import datetime

import streamlit as st

from room_loader import TEMPLATE_TEXT, RoomFormatError

UPLOAD_LABEL = "Upload my own room…"


def setup_panel(eng, start_game):
    """Room picker + room upload + difficulty. `eng` is the engine_adapter module."""
    rooms = eng.list_rooms()
    labels = [r["label"] for r in rooms]
    by_label = {r["label"]: r["path"] for r in rooms}

    def on_room():
        choice = st.session_state.room_choice
        st.session_state.room_error = None
        if choice != UPLOAD_LABEL and choice in by_label:
            start_game(ref={"path": by_label[choice]})

    def on_upload():
        f = st.session_state.get("room_upload")
        if f is None:
            return
        try:
            ref = eng.parse_upload(f)
        except RoomFormatError as exc:
            st.session_state.room_error = str(exc)
            return
        except Exception as exc:  # unreadable PDF, wrong encoding...
            st.session_state.room_error = f"Couldn't read that file ({type(exc).__name__})."
            return
        st.session_state.room_error = None
        start_game(ref=ref)

    def on_difficulty():
        start_game(difficulty=st.session_state.difficulty_choice)

    with st.container(key="setup_zone"):
        with st.expander("Room & Difficulty"):
            st.selectbox("Room", labels + [UPLOAD_LABEL], key="room_choice", on_change=on_room)
            if st.session_state.get("room_choice") == UPLOAD_LABEL:
                st.file_uploader("Room file (.txt, .md or .pdf)", type=["txt", "md", "pdf"],
                                 key="room_upload", on_change=on_upload)
                if st.session_state.get("room_error"):
                    st.error(st.session_state.room_error)
                st.download_button("Download the room template", TEMPLATE_TEXT,
                                   file_name="room_template.txt", key="tpl_dl",
                                   use_container_width=True)
            st.radio("Difficulty", list(eng.DIFFICULTY), key="difficulty_choice",
                     horizontal=True, on_change=on_difficulty)
            cfg = eng.DIFFICULTY[st.session_state.get("difficulty_choice", "Normal")]
            st.caption(f"{cfg['turns']} turns. {cfg['blurb']} Changing room or difficulty restarts the game.")


def save_panel(eng, restore_into_session):
    """Download the current game as a file, or load one back in."""
    def on_resume():
        f = st.session_state.get("resume_upload")
        if f is None:
            return
        try:
            data = json.loads(f.getvalue().decode("utf-8"))
            restore_into_session(*eng.restore_game(data))
            st.session_state.resume_error = None
        except (ValueError, UnicodeDecodeError) as exc:
            st.session_state.resume_error = str(exc) or "That file isn't a valid save."

    with st.container(key="save_zone"):
        with st.expander("Save / Resume"):
            game = st.session_state.game
            data = eng.export_game(game, st.session_state.messages,
                                   st.session_state.room_ref, st.session_state.difficulty)
            name = "escape-room-save-" + datetime.now().strftime("%Y%m%d-%H%M") + ".json"
            st.download_button("Save game", json.dumps(data), file_name=name,
                               mime="application/json", key="save_dl", use_container_width=True)
            st.file_uploader("Resume a saved game", type=["json"], key="resume_upload",
                             on_change=on_resume)
            if st.session_state.get("resume_error"):
                st.error(st.session_state.resume_error)
