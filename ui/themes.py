"""Per-room look and feel.

A room picks its theme with the THEME line in its room file ("study", "ship", "attic", "lab",
"workshop" or "tomb"). resolve_theme() reads that line and, for rooms without one (e.g. uploaded
rooms), falls back to guessing from the room's name. scene_css() returns the room's background
image and drift animation CSS from assets/.
"""

import base64
from functools import lru_cache
from pathlib import Path

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

_BG_FILES = {
    "default": "default_bg.jpg",
    "study": "study_bg.jpg",
    "ship": "cabin_bg.jpeg",
    "attic": "attic_bg.jpg",
    "lab": "lab_bg.jpg",
    "workshop": "workshop_bg.png",
    "tomb": "sarcophagus_bg.png",
}

_KEYWORDS = {
    "ship": ("ship", "cabin", "captain", "gull", "vessel", "boat", "sea ", "harbor", "harbour", "galleon"),
    "attic": ("attic", "grandmother", "trunk", "music box", "loft"),
    "lab": ("lab", "laboratory", "alchemist", "cauldron", "potion", "alchemy"),
    "workshop": ("workshop", "clockmaker", "clock", "gear", "watchmaker"),
    "tomb": ("tomb", "pharaoh", "sarcophagus", "pyramid", "egypt", "hieroglyph"),
}

# What the player is "inside", used in the defeat text.
ROOM_NOUN = {"study": "study", "ship": "cabin", "attic": "attic", "lab": "laboratory",
             "workshop": "workshop", "tomb": "tomb"}
LIGHT_NOUN = {"study": "candle", "ship": "lantern", "attic": "bulb", "lab": "flame",
              "workshop": "lamp", "tomb": "torch"}
# One line under each room's name in the room picker.
TAGLINE = {
    "study": "Dusty shelves, a locked drawer and a professor who never came home.",
    "ship": "A drifting ship, a swinging lantern and a captain nobody can find.",
    "attic": "Moonlight, an old trunk and a music box that is waiting for you.",
    "lab": "Glowing bottles, a bubbling cauldron and an alchemist's last experiment.",
    "workshop": "Every clock has stopped. The clockmaker left the way out in their gears.",
    "tomb": "Torchlight, hieroglyphs and a stone slab that will not open from inside.",
}


def resolve_theme(declared: str = "", *names: str) -> str:
    """The room's THEME line if it names a known theme, otherwise a guess from its file / room name."""
    d = (declared or "").strip().lower()
    return d if d in ROOM_NOUN else theme_for(*names)


def theme_for(*names: str) -> str:
    text = " ".join(n or "" for n in names).lower().replace("_", " ")
    for theme, words in _KEYWORDS.items():
        if any(w in text for w in words):
            return theme
    return "study"


_COMMON = """
@keyframes scene-drift{
  0%{transform:scale(1.04) translate3d(0,0,0)}
  100%{transform:scale(1.09) translate3d(-1.1%,-.8%,0)}
}
@keyframes scene-drift-lab{
  0%{transform:scale(1.18) translate3d(0,0,0)}
  100%{transform:scale(1.23) translate3d(-1.1%,-.8%,0)}
}
@media (prefers-reduced-motion:reduce){
  [data-testid="stAppViewContainer"]::before, .stApp::before{animation:none !important;}
}
"""

_SCENE_FILTERS = {
    "study": "blur(2px) sepia(.38) brightness(.36) contrast(1.08) saturate(.74)",
    "attic": "blur(2px) sepia(.35) brightness(.36) contrast(1.08) saturate(.78)",
    "tomb": "blur(2px) sepia(.65) brightness(.42) contrast(1.08) saturate(1.55) hue-rotate(-10deg)",
}


@lru_cache(maxsize=8)
def bg_data_url(theme: str) -> str:
    """Return a CSS url(...) data URI for the theme's background image, falling back to default_bg.jpg."""
    filename = _BG_FILES.get(theme, _BG_FILES["default"])
    path = _ASSETS_DIR / filename
    if not path.exists():
        path = _ASSETS_DIR / _BG_FILES["default"]
    if not path.exists():
        return "none"
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"url('data:{mime};base64,{b64}')"


def scene_css(theme: str) -> str:
    bg_url = bg_data_url(theme)
    flt = _SCENE_FILTERS.get(theme)
    filter_rule = f"  filter:{flt};\n" if flt else ""
    anim = "scene-drift-lab" if theme == "lab" else "scene-drift"
    return (
        "<style>"
        + _COMMON
        + f"""
[data-testid="stAppViewContainer"]::before{{
  background-image:{bg_url};
{filter_rule}  animation:{anim} 55s ease-in-out infinite alternate;
}}
</style>"""
    )
