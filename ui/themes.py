"""Per-room look and feel.

A room picks its theme with the THEME line in its room file ("study", "ship", "attic", "lab",
"workshop" or "tomb"). resolve_theme() reads that line and, for rooms without one (e.g. uploaded
rooms), falls back to guessing from the room's name. scene_css() returns the CSS for the theme's
background art: a slow parallax drift and a flickering light. Everything is drawn inline (SVG),
so there are no extra image files.

To add a theme: draw a scene in ui/scenes.py, add it to _SCENES below (plus ROOM_NOUN, LIGHT_NOUN
and TAGLINE). The sound pack is shared: only "ship" has its own ambience and extra sounds in
ui/escape_fx.js, every other theme uses the warm "study" sounds.
"""

import base64

from ui.scenes import attic_svg, lab_svg, tomb_svg, workshop_svg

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


# A foggy ship's cabin: dark planks, a brass porthole onto grey sea, a swinging lantern glow.
_SHIP_SVG = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<linearGradient id='w' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#22343a'/><stop offset='1' stop-color='#0b1215'/></linearGradient>
<radialGradient id='fog' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#b4c7ca' stop-opacity='.75'/><stop offset='1' stop-color='#5d777d' stop-opacity='.35'/></radialGradient>
<linearGradient id='sea' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#7f979c' stop-opacity='.9'/><stop offset='1' stop-color='#2f444a' stop-opacity='.95'/></linearGradient>
<radialGradient id='lamp' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#ffd58a' stop-opacity='.7'/><stop offset='1' stop-color='#ffd58a' stop-opacity='0'/></radialGradient>
<clipPath id='hole'><circle cx='1180' cy='380' r='178'/></clipPath>
</defs>
<rect width='1600' height='1000' fill='url(#w)'/>
<g stroke='#05090a' stroke-opacity='.55' stroke-width='4'>
<path d='M0 150H1600M0 330H1600M0 510H1600M0 690H1600M0 870H1600' stroke-opacity='.3'/>
<path d='M130 0V1000M390 0V1000M650 0V1000M910 0V1000M1170 0V1000M1430 0V1000' stroke-opacity='.4'/>
</g>
<circle cx='1180' cy='380' r='232' fill='#3a2a14'/>
<circle cx='1180' cy='380' r='214' fill='none' stroke='#c9a24a' stroke-width='16' stroke-opacity='.8'/>
<g clip-path='url(#hole)'>
<rect x='1000' y='200' width='360' height='360' fill='url(#fog)'/>
<rect x='1000' y='400' width='360' height='170' fill='url(#sea)'/>
<path d='M1000 420 q30 -14 60 0 t60 0 t60 0 t60 0 t60 0 t60 0' fill='none' stroke='#cfe0e2' stroke-opacity='.45' stroke-width='3'/>
<path d='M1000 460 q40 -16 80 0 t80 0 t80 0 t80 0 t80 0' fill='none' stroke='#cfe0e2' stroke-opacity='.3' stroke-width='3'/>
<path d='M1230 405 l8 -52 l10 0 l-2 -26 l14 26 l10 0 l8 52 z' fill='#1a2a2e' fill-opacity='.65'/>
</g>
<circle cx='1180' cy='380' r='178' fill='none' stroke='#05090a' stroke-opacity='.6' stroke-width='6'/>
<circle cx='260' cy='160' r='360' fill='url(#lamp)'/>
<path d='M260 0V90' stroke='#1b1208' stroke-width='5'/>
<rect x='240' y='90' width='40' height='56' rx='8' fill='#e8b968' fill-opacity='.8'/>
</svg>"""

_SHIP_URL = "url('data:image/svg+xml;base64," + base64.b64encode(_SHIP_SVG.encode("utf-8")).decode("ascii") + "')"

_COMMON = """
@keyframes scene-drift{
  0%{transform:scale(1.04) translate3d(0,0,0)}
  100%{transform:scale(1.09) translate3d(-1.1%,-.8%,0)}
}
@keyframes lantern-sway{
  0%,100%{opacity:.8; transform:translateX(-1.2%) rotate(-.4deg)}
  50%{opacity:1; transform:translateX(1.2%) rotate(.4deg)}
}
@media (prefers-reduced-motion:reduce){
  [data-testid="stAppViewContainer"]::before, .stApp::before{animation:none !important;}
}
"""

_STUDY = _COMMON + """
/* study: the photo drifts very slowly, like a camera breathing */
[data-testid="stAppViewContainer"]::before{animation:scene-drift 55s ease-in-out infinite alternate;}
"""

_SHIP = _COMMON + """
/* ship's cabin: drawn scene instead of the study photo, plus a swaying lantern glow */
[data-testid="stAppViewContainer"]::before{
  background-image:""" + _SHIP_URL + """ !important;
  background-size:cover !important;
  filter:brightness(.85) saturate(.9) !important;
  opacity:.95 !important;
  animation:scene-drift 50s ease-in-out infinite alternate;
}
.stApp::before{
  inset:0 !important; width:auto !important; height:auto !important;
  background:
    radial-gradient(ellipse 38% 46% at 16% 10%, rgba(255,205,120,.20), transparent 70%),
    linear-gradient(180deg, rgba(10,22,26,.0) 40%, rgba(10,22,26,.45)) !important;
  transform-origin:16% 0;
  animation:lantern-sway 5.5s ease-in-out infinite !important;
}
"""

def _url(svg: str) -> str:
    return "url('data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii") + "')"


def _scene(svg: str, glow: str, *, bright: float = 1.0, origin: str = "50% 0", anim: str = "lantern-sway 6s") -> str:
    """Same recipe as the ship: the drawn scene replaces the study photo, plus a gently moving glow."""
    return _COMMON + f"""
[data-testid="stAppViewContainer"]::before{{
  background-image:{_url(svg)} !important;
  background-size:cover !important;
  filter:brightness({bright}) saturate(.95) !important;
  opacity:.95 !important;
  animation:scene-drift 52s ease-in-out infinite alternate;
}}
.stApp::before{{
  inset:0 !important; width:auto !important; height:auto !important;
  background:{glow} !important;
  transform-origin:{origin};
  animation:{anim} ease-in-out infinite !important;
}}
"""


_ATTIC = _scene(attic_svg(), """
    radial-gradient(ellipse 34% 42% at 19% 12%, rgba(255,214,140,.16), transparent 70%),
    linear-gradient(180deg, rgba(12,10,8,0) 45%, rgba(12,10,8,.45))""", bright=.95, origin="19% 0", anim="lantern-sway 7s")
_LAB = _scene(lab_svg(), """
    radial-gradient(ellipse 40% 42% at 20% 62%, rgba(109,255,176,.14), transparent 70%),
    linear-gradient(180deg, rgba(5,10,10,0) 45%, rgba(5,10,10,.45))""", bright=.95, origin="20% 60%", anim="lantern-sway 4.5s")
_WORKSHOP = _scene(workshop_svg(), """
    radial-gradient(ellipse 36% 40% at 50% 12%, rgba(255,200,110,.18), transparent 70%),
    linear-gradient(180deg, rgba(10,6,3,0) 45%, rgba(10,6,3,.45))""", bright=.95, origin="50% 0", anim="lantern-sway 6s")
_TOMB = _scene(tomb_svg(), """
    radial-gradient(ellipse 26% 40% at 16% 36%, rgba(255,160,70,.17), transparent 70%),
    radial-gradient(ellipse 26% 40% at 84% 36%, rgba(255,160,70,.17), transparent 70%),
    linear-gradient(180deg, rgba(10,6,2,0) 45%, rgba(10,6,2,.45))""", bright=.95, origin="50% 30%", anim="lantern-sway 3.8s")

_SCENES = {"study": _STUDY, "ship": _SHIP, "attic": _ATTIC, "lab": _LAB, "workshop": _WORKSHOP, "tomb": _TOMB}


def scene_css(theme: str) -> str:
    return "<style>" + _SCENES.get(theme, _STUDY) + "</style>"
