"""The real game backend for the UI.

Exposes exactly what the UI expects (STAGES, new_game, intro_message, take_action,
get_hint) but runs on the real backend: room file -> RAG -> game engine -> AI narration.

Assumption: the room is a linear chain of puzzles, so "stage" = number of puzzles solved
and the stage names in the UI header are the puzzle TITLEs, in file order.
"""

import os
import threading
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from game_engine import GameEngine
from llm import GameMaster
from room_loader import load_room
from vector_store import build_store

load_dotenv()

ROOT = Path(__file__).parent
ROOMS = [
    {"label": "Professor's Study (Easy)", "path": str(ROOT / "rooms" / "professors_study.txt")},
    {"label": "Captain's Cabin (Hard)", "path": str(ROOT / "rooms" / "captains_cabin.txt")},
]
ROOM_FILE = os.getenv("ROOM_FILE", ROOMS[0]["path"])
MAX_TURNS = int(os.getenv("MAX_TURNS", "20"))


@lru_cache(maxsize=4)
def _room(path):
    return load_room(path)


_STORES = {}
_STORE_LOCK = threading.Lock()


def _store(path):
    # Built once per room and shared by all players (read-only), so the embedding model
    # and vector DB are not reloaded on every "new game". The lock matters: Streamlit runs
    # each browser tab in its own thread, and two tabs opening at the same moment must not
    # both try to start ChromaDB at once.
    with _STORE_LOCK:
        if path not in _STORES:
            _STORES[path] = build_store(_room(path))
        return _STORES[path]


STAGES = [p.title or p.id for p in _room(ROOM_FILE).puzzles]
ROOM_NAME = _room(ROOM_FILE).name  # used by the UI to pick the room's look and sound pack


def room_stages(room_file=None) -> list[str]:
    return [p.title or p.id for p in _room(room_file or ROOM_FILE).puzzles]


def room_name(room_file=None) -> str:
    return _room(room_file or ROOM_FILE).name

_ICON_RULES = [("key", "key"), ("match", "matchbox"), ("bookmark", "bookmark"),
               ("map", "scroll"), ("note", "scroll"), ("scroll", "scroll")]


def _icon_for(name):
    n = name.lower()
    for word, icon in _ICON_RULES:
        if word in n:
            return icon
    return "gem"


_FALLBACK = {
    "game_lost": "The last candle gutters out, and the study falls into darkness.",
    "game_over": "The game has ended.",
}


# ---------------------------------------------------------------- public API
def new_game(room_file=None) -> dict:
    path = room_file or ROOM_FILE
    room = _room(path)
    engine = GameEngine(room, _store(path), max_turns=MAX_TURNS)
    engine.focus = engine.available()[0]
    game = {
        "_engine": engine, "_gm": GameMaster(), "_room": room, "_solved_turn": {},
        "turn": 0, "new_item": None, "just_solved": False,
    }
    _sync(game)
    return game


def intro_message(game) -> dict:
    # Taken straight from the room file (no AI call), so the page loads instantly.
    return {"role": "gm", "text": game["_room"].intro, "turn": None}


def take_action(game: dict, text: str) -> dict:
    engine, room = game["_engine"], game["_room"]
    game["turn"] += 1
    already_solved = list(engine.solved)

    result = engine.handle_message(text)
    reply = _narrate(game, result, text)

    unlocks = []
    game["new_item"] = None
    for pid in engine.solved:
        if pid in already_solved:
            continue
        puzzle = room.get(pid)
        game["_solved_turn"][pid] = game["turn"]
        if puzzle.reward:
            unlocks.append({"kind": "item", "label": puzzle.reward})
            game["new_item"] = puzzle.reward
        unlocks.append({"kind": "clue", "label": puzzle.title or puzzle.id})

    game["just_solved"] = bool(unlocks)  # lets the UI animate the lock that just opened
    _sync(game)
    return {"role": "gm", "text": reply, "turn": game["turn"], "unlocks": unlocks, "hint_tier": None,
            "event": result["event"]}


def get_hint(game: dict) -> dict:
    result = game["_engine"].request_hint()
    reply = _narrate(game, result, "(asks the Game Master for a hint)")
    game["just_solved"] = False
    _sync(game)
    return {"role": "gm", "text": reply, "turn": game["turn"], "unlocks": [],
            "hint_tier": result.get("hint_level"), "event": "hint"}


# ---------------------------------------------------------------- internals
def _narrate(game, result, player_text):
    try:
        return game["_gm"].respond(result, player_text)
    except Exception as exc:  # no key, no internet, rate limit...
        print(f"[GameMaster error] {type(exc).__name__}: {exc}")
        raw = " ".join(c["text"] for c in result["chunks"])
        return raw or _FALLBACK.get(result["event"], "The Game Master is silent for a moment...")


def _sync(game):
    """Copy engine state into the plain dict keys the UI reads."""
    engine, room = game["_engine"], game["_room"]
    snap = engine.snapshot()

    game["status"] = snap["status"]
    game["turns_left"] = snap["turns_left"]
    game["max_turns"] = snap["max_turns"]
    game["stage"] = len(engine.solved)

    game["inventory"] = []
    game["clues"] = []
    for pid in engine.solved:
        p = room.get(pid)
        if p.reward:
            game["inventory"].append({"name": p.reward, "icon": _icon_for(p.reward),
                                      "desc": f"Found by solving: {p.title or p.id}"})
        game["clues"].append({"title": p.title or p.id, "text": p.success, "kind": "evidence",
                              "source": p.title or p.id, "turn": game["_solved_turn"].get(pid, 0)})
    game["clue_total"] = len(room.puzzles)
    game["quick_actions"] = list(room.quick_actions)

    current = engine.current_puzzle_id()
    game["hint_tier"] = engine.hints_used.get(current, 0) if current else 0