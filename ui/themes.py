"""Per-room look and feel.

A room picks its theme with the THEME line in its room file ("study", "ship", "attic", "lab",
"workshop" or "tomb"). resolve_theme() reads that line and, for rooms without one (e.g. uploaded
rooms), falls back to guessing from the room's name. scene_css() returns the unified background
animation CSS so every scene uses assets/study_bg.jpg (defined in ui/styles.py).
"""

_KEYWORDS = {
    "ship": ("ship", "cabin", "captain", "gull", "vessel", "boat", "sea ", "harbor", "harbour", "galleon"),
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
@media (prefers-reduced-motion:reduce){
  [data-testid="stAppViewContainer"]::before, .stApp::before{animation:none !important;}
}
"""

_UNIFIED_SCENE = _COMMON + """
/* unified background: assets/study_bg.jpg from ui/styles.py drifts slowly across all scenes */
[data-testid="stAppViewContainer"]::before{animation:scene-drift 55s ease-in-out infinite alternate;}
"""


def scene_css(theme: str) -> str:
    return "<style>" + _UNIFIED_SCENE + "</style>"
