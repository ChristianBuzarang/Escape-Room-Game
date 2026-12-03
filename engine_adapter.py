"""The real game backend for the UI.

Exposes exactly what the UI expects (list_rooms, new_game, intro_message, take_action,
get_hint) but runs on the real backend: room file -> RAG -> game engine -> AI narration.

Assumption: the room is a linear chain of puzzles, so "stage" = number of puzzles solved
and the stage names in the UI header are the puzzle TITLEs, in file order.

Rooms live in rooms/. Each room file carries its own DIFFICULTY (Easy / Medium / Hard); the
difficulty decides how many turns the player gets and whether hints cost a turn (see DIFFICULTY).
list_rooms() feeds the room picker, and new_game(path) starts any room.
"""

import os
import re
import threading
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from game_engine import GameEngine, normalize
from llm import GameMaster
from room_loader import DIFFICULTIES, load_room
from vector_store import build_store

load_dotenv()

ROOT = Path(__file__).resolve().parent
ROOMS_DIR = ROOT / "rooms"
# Optional: set ROOM_FILE in .env to skip the room picker and start straight in one room.
START_ROOM = str(Path(os.environ["ROOM_FILE"]).resolve()) if os.getenv("ROOM_FILE") else None
# Optional: set MAX_TURNS in .env to give every room the same number of turns (overrides DIFFICULTY).
_MAX_TURNS_ENV = os.getenv("MAX_TURNS")

# What each difficulty changes. "turns" = candle (turns) the player starts with.
# "hint_cost" = extra turns burned by pressing the Ask for a Hint button (0 = free).
DIFFICULTY = {
    "Easy":   {"turns": 25, "hint_cost": 0, "blurb": "Plenty of candle. Hints are free."},
    "Medium": {"turns": 20, "hint_cost": 0, "blurb": "A fair challenge. Hints are free."},
    "Hard":   {"turns": 16, "hint_cost": 1, "blurb": "Little candle. Every hint burns an extra turn."},
}
assert tuple(DIFFICULTY) == DIFFICULTIES


def settings_for(difficulty):
    """(max_turns, hint_cost) for a difficulty name."""
    cfg = DIFFICULTY.get(difficulty, DIFFICULTY["Medium"])
    turns = int(_MAX_TURNS_ENV) if _MAX_TURNS_ENV else cfg["turns"]
    return turns, cfg["hint_cost"]


@lru_cache(maxsize=32)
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


_ICON_RULES = [("key", "key"), ("match", "matchbox"), ("bookmark", "bookmark"),
               ("night", "moon"), ("moon", "moon"), ("disc", "sun"), ("sun", "sun"),
               ("map", "scroll"), ("note", "scroll"), ("scroll", "scroll"), ("page", "scroll"),
               ("ledger", "scroll"), ("recipe", "scroll"), ("letter", "envelope")]


def _icon_for(name):
    n = name.lower()
    for word, icon in _ICON_RULES:
        if word in n:
            return icon
    return "gem"


_FALLBACK = {
    "game_lost": "The last light gutters out, and the room falls into darkness.",
    "game_over": "The game has ended.",
}


# ---------------------------------------------------------------- room catalog
def room_info(path) -> dict:
    """Everything the UI needs to know about a room without starting it."""
    path = str(Path(path).resolve())
    room = _room(path)
    turns, hint_cost = settings_for(room.difficulty)
    return {
        "path": path, "name": room.name, "difficulty": room.difficulty, "theme": room.theme,
        "intro": room.intro, "stages": [p.title or p.id for p in room.puzzles],
        "puzzles": len(room.puzzles), "turns": turns, "hint_cost": hint_cost,
    }


def list_rooms() -> list:
    """Every room file in rooms/, easiest first (then by name). A broken file is skipped, not fatal."""
    found = []
    for f in sorted(ROOMS_DIR.glob("*")):
        if f.suffix.lower() not in (".txt", ".md", ".pdf"):
            continue
        try:
            found.append(room_info(f))
        except Exception as exc:
            print(f"[rooms] skipped {f.name}: {exc}")
    order = {d: i for i, d in enumerate(DIFFICULTIES)}
    found.sort(key=lambda r: (order.get(r["difficulty"], 1), r["puzzles"], r["name"]))
    return found


def quick_actions(game) -> list:
    """The room's own QUICK ACTIONS buttons (or generic ones if the room file has none)."""
    return game["_room"].quick_actions or ["Look around", "Examine the room", "Inspect the door"]


# ---------------------------------------------------------------- public API
def new_game(room_file=None) -> dict:
    path = str(Path(room_file or START_ROOM or list_rooms()[0]["path"]).resolve())
    room = _room(path)
    max_turns, hint_cost = settings_for(room.difficulty)
    engine = GameEngine(room, _store(path), max_turns=max_turns, hint_cost=hint_cost)
    engine.focus = engine.available()[0]
    game = {
        "_engine": engine, "_gm": GameMaster(), "_room": room, "_solved_turn": {},
        "turn": 0, "new_item": None, "just_solved": False,
        "room_file": path, "room_name": room.name, "difficulty": room.difficulty,
        "stages": [p.title or p.id for p in room.puzzles], "hint_cost": hint_cost,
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
# A reply "states" an answer when it calls it the answer/code/word..., spells it letter by letter,
# shouts it, bolds it or quotes it. Plain narration ("the flame flickers") is not a leak.
_ANSWER_CUE = r"(answer|solution|code|password|passcode|word|combination|combo|key|secret|it s|it is|spells?|set (it|them|the \w+) to)"


def _states_answer(raw_reply, norm_reply, spelled, ns):
    flat = ns.replace(" ", "")
    if flat.isdigit() and len(flat) >= 2:
        return f" {ns} " in f" {norm_reply} " or flat in spelled  # a code number at all
    if flat in spelled and len(flat) >= 3:
        return True  # "F - L - A - M - E"
    if f" {ns} " not in f" {norm_reply} ":
        return False
    word = re.escape(ns).replace(r"\ ", r"[\W_]+")
    emphasised = (re.search(rf"(\*\*|\*|_|[\"“”'‘’«])\s*{word}\s*(\*\*|\*|_|[\"“”'‘’»])", raw_reply, re.I)
                  or re.search(rf"\b{word.upper()}\b", raw_reply) and len(flat) >= 3)
    cued = re.search(rf"{_ANSWER_CUE}\W+(\w+\W+){{0,4}}{re.escape(ns)}\b", norm_reply)
    return bool(emphasised or cued)


def _reply_is_safe(game, result, player_text, reply):
    """Reject a reply that gives away an unsolved puzzle's answer the player has not earned:
    allowed only if this turn's room data (e.g. a level-3 hint), the player's own words, or an
    earlier Game Master reply already contained it."""
    engine = game["_engine"]
    norm_reply = normalize(reply)
    spelled = GameEngine._spelled_runs(norm_reply)
    earned = " ".join([c["text"] for c in result["chunks"]] + [player_text]
                      + [m["content"] for m in game["_gm"].history if m["role"] == "assistant"])
    earned = f" {normalize(earned)} "
    for p in game["_room"].puzzles:
        if p.id in engine.solved:
            continue
        for sol in p.solutions:
            ns = normalize(sol)
            if ns and f" {ns} " not in earned and _states_answer(reply, norm_reply, spelled, ns):
                return False
    return True


def _narrate(game, result, player_text):
    try:
        return game["_gm"].respond(result, player_text,
                                   check=lambda reply: _reply_is_safe(game, result, player_text, reply))
    except Exception as exc:  # no key, no internet, rate limit, or a reply that broke the rules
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

    current = engine.current_puzzle_id()
    game["hint_tier"] = engine.hints_used.get(current, 0) if current else 0