"""Background music, sound effects + typewriter text.

How it works (so you can tweak it):
  * ui/escape_fx.js holds a tiny browser-side engine. It plays one looping music track
    (static/escape_bgm.mp3) and synthesises the room sounds with the Web Audio API.
    Typing / key-press / "writing" sounds were removed on purpose.
  * plan_for_turn() decides WHICH sounds belong to a turn (dial clicks, opening a book, a
    rattling lock, ...) from what the player typed and what the game engine reported.
  * inject_effects() hands that plan to the browser. The engine plays the sounds and types the
    Game Master's message out letter by letter, like a typewriter.
"""

import json
import re
from hashlib import sha1
from pathlib import Path

import streamlit as st

_JS_PATH = Path(__file__).parent / "escape_fx.js"
_cache = {"mtime": None, "version": "", "engine": ""}


def _engine() -> tuple[str, str]:
    """(version, script). Re-read whenever escape_fx.js changes, so edits show up without restarting Streamlit."""
    mtime = _JS_PATH.stat().st_mtime
    if _cache["mtime"] != mtime:
        js = _JS_PATH.read_text(encoding="utf-8")
        version = sha1(js.encode("utf-8")).hexdigest()[:10]
        _cache.update(mtime=mtime, version=version, engine=js.replace("__V__", version))
    return _cache["version"], _cache["engine"]

DIAL_MS = 800          # length of the dial-clicking sound (matches S.dial in escape_fx.js)
LIGHTS_OUT_SNUFF_MS = 2150   # the flame dies at about this moment of the lights-out animation

# words that tell us what the player is doing
_ATTEMPT = r"\b(try|tried|enter|input|code|answer|password|combination|guess|dial|spin|turn)\b|\d{2,}"
_BOOK = r"\b(books?|bookshelf|bookcase|shelf|shelves|library|read|reads|reading|pages?|journal|diary|tome|volumes?|titles?|spines?)\b"
_PAINTING = r"\b(paintings?|pictures?|frames?|portraits?|lighthouse|mountain|ship|wall)\b"
_DESK = r"\b(desk|drawers?)\b"
_CLOCK = r"\b(clock|mantel|hands?)\b"
_DOOR = r"\b(door|exit|handle|knob|hatch)\b"
_FIRE = r"\b(fire|fireplace|hearth|candles?|lamps?|flames?|lantern)\b"
_WINDOW = r"\b(windows?|curtains?|drapes?|shutters?)\b"
_FLOOR = r"\b(floor|floorboards?|rug|carpet|chair|stool)\b"
# ship's cabin (theme "ship")
_LOGBOOK = r"\b(logbook|log|entry|entries|chart|map|star)\b"
_CHEST = r"\b(chest|trunk|lid)\b"
_LANTERN = r"\b(lantern|beam|chain)\b"
_PORTHOLE = r"\b(porthole|glass|fog|sea|ocean|waves?|ship|stern)\b"
_ROPE = r"\b(ropes?|knots?|rigging|hammock|sails?|cord)\b"


def tw_ms(text: str) -> int:
    """How long the typewriter takes for this text (about 22 ms per letter, 0.9 s to 5.2 s)."""
    return int(min(5200, max(900, len(text or "") * 22)))


def _has(rx: str, s: str) -> bool:
    return re.search(rx, s) is not None


def plan_for_turn(msg_id: str, player_text: str, msg: dict, is_intro: bool = False,
                  theme: str = "study", turns_left: int | None = None, max_turns: int | None = None):
    """Return a plan dict for the newest Game Master message, or None for no effects."""
    text = (player_text or "").lower()
    narr = (msg.get("text") or "").lower()
    event = msg.get("event")
    if not event:  # a message without an event: guess from what is there
        event = "hint" if msg.get("hint_tier") else ("puzzle_solved" if msg.get("unlocks") else "explore")
    if is_intro:
        event = "intro"
    if event in ("game_lost", "game_over"):
        return None  # the lights-out sequence has its own sound (see lights_out_plan)

    got_item = any(u.get("kind") == "item" for u in (msg.get("unlocks") or []))
    dialed = _has(_ATTEMPT, text) or _has(r"\bdial\b", narr)
    before, after = [], []
    start = 500

    if event == "intro":
        before, start = [("slam", 0)], 900
    elif event == "hint":
        before, start = [("paper", 0), ("chime", 260)], 700
    elif event == "wrong_attempt":
        if dialed:
            before, start = [("dial", 0), ("rattle", DIAL_MS)], DIAL_MS + 350
        else:
            before, start = [("rattle", 0)], 500
    elif event in ("puzzle_solved", "game_won"):
        t = 0
        if dialed:
            before.append(("dial", 0))
            t = DIAL_MS
        before.append(("unlock", t))
        t += 350
        if _has(r"drawer", narr):
            before.append(("drawer", t))
        elif _has(r"painting|swing|frame", narr):
            before.append(("frame", t))
        elif theme == "ship" and _has(r"\bchest\b|\blid\b", narr):
            before.append(("chest", t))
        elif theme == "ship" and _has(r"panel|slides|dial", narr):
            before.append(("panel", t))
        if _has(r"\bsafe\b|clunk|vault", narr):
            before.append(("clunk", t))
        start = t + 350
        if event == "game_won":
            after = [("creak", 0), ("stamp", 250), ("win", 320)]
        else:
            if got_item:
                after.append(("keys", 0))
            after.append(("paper", 500 if got_item else 0))
    else:  # explore
        if theme == "ship" and _has(_LOGBOOK, text):
            before, start = [("book", 0)], 800
        elif theme == "ship" and _has(_CHEST, text):
            before, start = [("chest", 0)], 800
        elif theme == "ship" and _has(_LANTERN, text):
            before, start = [("lantern", 0)], 700
        elif theme == "ship" and _has(_PORTHOLE, text):
            before, start = [("porthole", 0)], 800
        elif theme == "ship" and _has(_ROPE, text):
            before, start = [("rope", 0)], 600
        elif _has(_BOOK, text):
            before, start = [("book", 0)], 800
        elif _has(_PAINTING, text):
            before, start = [("frame", 0)], 550
        elif _has(_DESK, text):
            before, start = [("drawer", 0)], 600
        elif _has(_CLOCK, text):
            before, start = [("clock", 0)], 500
        elif _has(_DOOR, text):
            before, start = [("rattle", 0)], 450
        elif _has(_FIRE, text):
            before, start = [("flare", 0)], 600
        elif _has(_WINDOW, text):
            before, start = [("wind", 0)], 700
        elif _has(_FLOOR, text):
            before, start = [("floor", 0)], 550
        else:
            before, start = [("rustle", 0)], 350

    # each "Added to kit" / "Noted" chip pops in 250 ms after the typing ends, 170 ms apart
    for i, _u in enumerate(msg.get("unlocks") or []):
        after.append(("pop", 250 + i * 170))

    duration = tw_ms(msg.get("text", ""))
    end = start + duration
    return {
        "id": msg_id,
        "tw": True,
        "twStart": start,
        "twMs": duration,
        "before": [list(x) for x in before],
        "after": [list(x) for x in after],
        # used by the CSS side (see render_message / render_end_banner)
        "event": event,
        "endMs": end,
        # for the browser engine: room sound pack, turns left (tension music), item pickup animation
        "theme": theme,
        "left": turns_left,
        "max": max_turns,
        "item": got_item,
    }


def lights_out_plan(game_no: int, theme: str = "study") -> dict:
    return {"id": f"lo-{game_no}", "tw": False, "twStart": 0, "twMs": 0,
            "before": [["snuff", LIGHTS_OUT_SNUFF_MS]], "after": [], "event": "game_lost", "endMs": 0,
            "theme": theme}


_TEMPLATE = """<script>
(function () {
  var P;
  try { P = window.parent; void P.document.body; } catch (e) { return; }
  var V = "__V__";
  if (!P.__esc || P.__esc.v !== V) {
    if (P.__esc && P.__esc.destroy) { try { P.__esc.destroy(); } catch (e) {} }
    var s = P.document.createElement("script");
    s.textContent = __ENGINE__;
    P.document.head.appendChild(s);
  }
  if (P.__esc) P.__esc.run(__PLAN__);
})();
</script>"""


def inject_effects(plan=None) -> None:
    """Mount the (invisible) script that plays this turn's sounds and typewriters the message."""
    public = None
    if plan:
        public = {k: plan[k] for k in ("id", "tw", "twStart", "twMs", "before", "after", "event", "theme", "left", "max", "item")
                  if k in plan}
    version, engine = _engine()
    doc = (
        _TEMPLATE.replace("__V__", version)
        .replace("__ENGINE__", json.dumps(engine).replace("</", "<\\/"))
        .replace("__PLAN__", json.dumps(public))
    )
    try:
        # components.html runs the script in an iframe that can reach the real page (window.parent).
        # Streamlit logs a harmless deprecation notice for it; sound matters more than a quiet terminal.
        import streamlit.components.v1 as components

        components.html(doc, height=0)
    except Exception:
        try:  # newer Streamlit can run scripts directly; window.parent is then the page itself
            st.html(doc, unsafe_allow_javascript=True)
        except Exception:
            pass  # sound is a bonus: never let it break the game
