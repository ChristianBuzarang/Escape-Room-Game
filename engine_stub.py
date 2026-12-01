"""
PLACEHOLDER ENGINE — lets the UI run on its own.

The real rule engine / RAG / LLM team replaces this file. The UI only needs:

    new_game() -> dict
    take_action(game: dict, text: str) -> dict      # returns a GM message dict
    get_hint(game: dict) -> dict                    # returns a GM message dict

The game dict keys the UI reads:
    turns_left, max_turns, stage, status ("playing"|"won"|"lost"),
    inventory [{name, icon, desc}]   # icon = a key in ui/icons.py ICONS (e.g. "matchbox"), clues [str | {title, text, kind, source, turn}], clue_total (optional int), hint_tier (0-3), new_item (str|None)

A GM message dict:
    {"role": "gm", "text": str, "turn": int, "unlocks": [{"kind","label"}], "hint_tier": int|None}
"""

import re

STAGES = ["The Desk", "The Portrait", "The Bookcase", "The Door"]
MAX_TURNS = 20
SOLUTION = "4172"

INTRO = (
    "The heavy oak door **thuds** shut behind you, and somewhere a lock turns over with a satisfied click.\n\n"
    "Candlelight trembles across a mahogany *writing desk*, a dusty *portrait* of a stern gentleman, "
    "a towering *bookcase*, and the iron-banded *door* with a four-digit brass dial. "
    "The candle on the mantel is already shorter than you'd like. What do you do?"
)

HINTS = {
    0: ["Desks keep secrets in more than one place.",
        "Try examining the desk, then opening its drawer.",
        "Type: open the drawer — the Brass Matchbox is inside."],
    1: ["The note said light reveals what the dark conceals.",
        "The portrait looks oddly blank near the bottom corner. A flame might help.",
        "Type: use matchbox on portrait — it reveals the digits 41."],
    2: ["One book doesn't sit quite flush with the others.",
        "Examine the bookcase, and take whatever is tucked inside the odd book.",
        "Type: take the bookmark — it marks page 72."],
    3: ["You've seen two halves of something. Put them in order.",
        "The portrait gave the first two digits, the book the last two.",
        "Type: try code 4172."],
}


def new_game() -> dict:
    return {
        "turns_left": MAX_TURNS, "max_turns": MAX_TURNS, "turn": 0,
        "stage": 0, "status": "playing",
        "inventory": [], "clues": [], "clue_total": 3, "hint_tier": 0, "new_item": None,
        "flags": set(),
    }


def intro_message() -> dict:
    return {"role": "gm", "text": INTRO, "turn": None}


def _msg(game, text, unlocks=None, hint_tier=None):
    return {"role": "gm", "text": text, "turn": game["turn"], "unlocks": unlocks or [], "hint_tier": hint_tier}


def _advance(game):
    game["stage"] += 1
    game["hint_tier"] = 0


def take_action(game: dict, text: str) -> dict:
    t = text.lower()
    game["turn"] += 1
    game["turns_left"] -= 1
    game["new_item"] = None
    unlocks = []

    code = re.search(r"\b(\d{4})\b", t)
    if code:
        if code.group(1) == SOLUTION and game["stage"] >= 3:
            game["status"] = "won"
            game["stage"] = len(STAGES)
            return _msg(game, "You spin the dial: **4… 1… 7… 2.** A deep *clunk* echoes through the frame, and the door eases open.")
        reply = "The dial clicks through the numbers… and the lock refuses you with a dry rattle."
    elif "drawer" in t and game["stage"] == 0 and "desk" in game["flags"]:
        game["inventory"].append({"name": "Brass Matchbox", "icon": "matchbox", "desc": "Three matches left. Smells of sulphur."})
        game["clues"].append({"title": "Drawer Note", "text": "“Light reveals what the dark conceals.”", "kind": "note", "source": "The Desk", "turn": game["turn"]})
        game["new_item"] = "Brass Matchbox"
        unlocks = [{"kind": "item", "label": "Brass Matchbox"}, {"kind": "clue", "label": "Drawer note"}]
        _advance(game)
        reply = "The drawer sticks, then gives. Inside: a **brass matchbox** resting on a folded note in spidery ink."
    elif "desk" in t:
        game["flags"].add("desk")
        reply = "Ink-stained blotter, a dried-up quill… and a shallow *drawer* with a tarnished pull."
    elif ("match" in t or "light" in t or "flame" in t) and game["stage"] == 1:
        game["clues"].append({"title": "Hidden Ink", "text": "Heat on the canvas reveals: 4 1 _ _", "kind": "inscription", "source": "The Portrait", "turn": game["turn"]})
        unlocks = [{"kind": "clue", "label": "Hidden ink on portrait"}]
        _advance(game)
        reply = "You strike a match and hold it near the canvas. Brown numerals bloom from nowhere: **4 1**."
    elif "portrait" in t or "painting" in t:
        reply = "The gentleman glares down at you. The lower corner of the canvas is curiously, *suspiciously* blank."
    elif ("bookmark" in t or "take" in t) and game["stage"] == 2 and "shelf" in game["flags"]:
        game["inventory"].append({"name": "Silver Bookmark", "icon": "bookmark", "desc": "Engraved with a tiny keyhole."})
        game["clues"].append({"title": "Silver Bookmark", "text": "Marks page 72, the number underlined twice.", "kind": "evidence", "source": "The Bookcase", "turn": game["turn"]})
        game["new_item"] = "Silver Bookmark"
        unlocks = [{"kind": "item", "label": "Silver Bookmark"}, {"kind": "clue", "label": "Page 72"}]
        _advance(game)
        reply = "You slide out a cool **silver bookmark**. It was holding page **72**, the number underlined twice."
    elif "book" in t or "shelf" in t:
        game["flags"].add("shelf")
        reply = "Rows of cracked spines. One volume, *A Study in Locks*, juts out — something silver peeks from its pages."
    elif "door" in t:
        reply = "Iron bands, a four-digit brass dial, and no keyhole at all. Whoever built this liked numbers."
    elif "look" in t or "around" in t:
        reply = "The desk, the portrait, the bookcase, the door. The candle ticks lower. Something here is waiting to be noticed."
    else:
        reply = "You hesitate. That doesn't seem to do anything useful in this study — the candle flickers impatiently."

    if game["turns_left"] <= 0 and game["status"] == "playing":
        game["status"] = "lost"
    return _msg(game, reply, unlocks)


def get_hint(game: dict) -> dict:
    stage = min(game["stage"], 3)
    game["hint_tier"] = min(game["hint_tier"] + 1, 3)
    return _msg(game, HINTS[stage][game["hint_tier"] - 1], hint_tier=game["hint_tier"])
