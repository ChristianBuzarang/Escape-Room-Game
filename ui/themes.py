"""Per-room look and feel.

theme_for() decides which "sound + scene pack" a room uses ("study" or "ship") from its name.
scene_css() returns the CSS for that room's background art: a slow parallax drift and a
flickering light. Everything is drawn inline (SVG), so there are no extra image files.
Add a new theme by adding a keyword list to _KEYWORDS, a scene to _SCENES and sounds in
ui/escape_fx.js.
"""

import base64

_KEYWORDS = {
    "ship": ("ship", "cabin", "captain", "gull", "vessel", "boat", "sea ", "harbor", "harbour", "galleon"),
}

# What the player is "inside", used in the defeat text.
ROOM_NOUN = {"study": "study", "ship": "cabin"}
LIGHT_NOUN = {"study": "candle", "ship": "lantern"}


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

_SCENES = {"study": _STUDY, "ship": _SHIP}


def scene_css(theme: str) -> str:
    return "<style>" + _SCENES.get(theme, _STUDY) + "</style>"
