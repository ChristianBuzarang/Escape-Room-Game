"""Background art for the rooms, drawn as inline SVG (no image files needed).

Each function returns a complete <svg> string on a 1600 x 1000 canvas. ui/themes.py turns the
string into a CSS background and adds the flicker / sway animation for that room.
The art is kept dim and low-contrast on purpose: it sits behind the game text.
"""

import math


def _gear(cx, cy, r_out, r_in, teeth, rot=0.0):
    """SVG path for a cog: `teeth` trapezoid teeth around a body of radius r_in."""
    pts = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a = rot + i * step
        for off, r in ((-0.30, r_in), (-0.17, r_out), (0.17, r_out), (0.30, r_in)):
            pts.append((cx + r * math.cos(a + off * step * 1.6), cy + r * math.sin(a + off * step * 1.6)))
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"


# ───────────────────────────── the grandmother's attic ─────────────────────────────
def attic_svg() -> str:
    dust = "".join(
        f"<circle cx='{x}' cy='{y}' r='{r}' fill='#dfe8f5' fill-opacity='{o}'/>"
        for x, y, r, o in [(1010, 470, 3, .5), (940, 560, 2, .4), (870, 640, 3, .45), (780, 700, 2, .35),
                           (1090, 560, 2, .4), (990, 650, 3, .35), (860, 520, 2, .3), (1150, 640, 2, .35),
                           (720, 610, 2, .3), (930, 760, 3, .3), (1060, 720, 2, .3), (820, 800, 2, .25)]
    )
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<linearGradient id='bg' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#241a13'/><stop offset='1' stop-color='#0b0807'/></linearGradient>
<radialGradient id='moon' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#d8e6ff' stop-opacity='.95'/><stop offset='1' stop-color='#7d95bd' stop-opacity='.55'/></radialGradient>
<linearGradient id='ray' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#cfe0ff' stop-opacity='.30'/><stop offset='1' stop-color='#cfe0ff' stop-opacity='0'/></linearGradient>
<radialGradient id='bulb' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#ffd88a' stop-opacity='.75'/><stop offset='1' stop-color='#ffd88a' stop-opacity='0'/></radialGradient>
</defs>
<rect width='1600' height='1000' fill='url(#bg)'/>
<g stroke='#05030a' stroke-opacity='.55' stroke-width='3'>
<path d='M0 90H1600M0 200H1600M0 310H1600M0 420H1600' stroke-opacity='.18'/>
</g>
<g fill='none' stroke='#33251a' stroke-linecap='square'>
<path d='M-40 640 L800 -60 L1640 640' stroke-width='46'/>
<path d='M-40 780 L800 90 L1640 780' stroke-width='28' stroke-opacity='.8'/>
<path d='M330 330 H1270' stroke-width='34'/>
<path d='M520 215 V330M1080 215 V330' stroke-width='22' stroke-opacity='.8'/>
</g>
<circle cx='1260' cy='420' r='188' fill='#1b130d'/>
<circle cx='1260' cy='420' r='168' fill='url(#moon)'/>
<path d='M1092 420H1428M1260 252V588' stroke='#1b130d' stroke-width='12'/>
<circle cx='1260' cy='420' r='170' fill='none' stroke='#4a3624' stroke-width='16'/>
<path d='M1100 540 L270 930 L760 990 L1400 600 Z' fill='url(#ray)'/>
{dust}
<path d='M300 0V150' stroke='#120c07' stroke-width='5'/>
<circle cx='300' cy='178' r='290' fill='url(#bulb)'/>
<circle cx='300' cy='178' r='24' fill='#ffe3a6' fill-opacity='.92'/>
<g fill='#0a0706' fill-opacity='.92'>
<rect x='110' y='770' width='380' height='170' rx='10'/>
<path d='M110 770 Q300 690 490 770 Z'/>
<rect x='520' y='830' width='170' height='110' rx='6'/>
<rect x='560' y='760' width='120' height='72' rx='6'/>
<path d='M1260 740 q-70 40 -62 150 h124 q8 -110 -62 -150z'/>
<rect x='1254' y='880' width='12' height='70'/>
<path d='M1210 950 h100 v14 h-100z'/>
<circle cx='1260' cy='722' r='18'/>
</g>
<g fill='none' stroke='#4a3624' stroke-width='5' stroke-opacity='.8'>
<path d='M110 840 H490M160 770 V940M440 770 V940'/>
</g>
</svg>"""


# ───────────────────────────── the alchemist's laboratory ─────────────────────────────
def lab_svg() -> str:
    bricks = []
    for row, y in enumerate(range(0, 1000, 90)):
        bricks.append(f"<path d='M0 {y}H1600'/>")
        off = 0 if row % 2 == 0 else 100
        for x in range(off, 1600, 200):
            bricks.append(f"<path d='M{x} {y}V{y + 90}'/>")
    bottles = ""
    colours = ["#6fe3a0", "#ff7aa0", "#6aa8ff", "#f6c85a", "#b98cff", "#6fe3a0", "#ff9f5a"]
    for i, c in enumerate(colours):
        x = 960 + i * 80
        h = 70 + (i * 23) % 40
        bottles += (f"<circle cx='{x}' cy='{300 - h / 2}' r='56' fill='{c}' fill-opacity='.20'/>"
                    f"<rect x='{x - 22}' y='{300 - h}' width='44' height='{h}' rx='10' fill='{c}' fill-opacity='.55'/>"
                    f"<rect x='{x - 9}' y='{300 - h - 26}' width='18' height='30' rx='3' fill='{c}' fill-opacity='.4'/>"
                    f"<rect x='{x - 22}' y='{300 - h * .55}' width='44' height='{h * .55}' rx='10' fill='{c}' fill-opacity='.35'/>")
    bubbles = "".join(
        f"<circle cx='{x}' cy='{y}' r='{r}' fill='none' stroke='#9bffc4' stroke-opacity='.55' stroke-width='3'/>"
        for x, y, r in [(250, 640, 14), (330, 590, 9), (400, 560, 12), (300, 520, 7), (370, 480, 10), (220, 570, 8)]
    )
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<linearGradient id='w' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#1b2826'/><stop offset='1' stop-color='#080d0d'/></linearGradient>
<radialGradient id='green' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#6dffb0' stop-opacity='.5'/><stop offset='1' stop-color='#6dffb0' stop-opacity='0'/></radialGradient>
<radialGradient id='fire' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#ff9a3c' stop-opacity='.65'/><stop offset='1' stop-color='#ff9a3c' stop-opacity='0'/></radialGradient>
</defs>
<rect width='1600' height='1000' fill='url(#w)'/>
<g stroke='#030606' stroke-opacity='.55' stroke-width='4' fill='none'>{''.join(bricks)}</g>
<path d='M650 70 V260 a90 90 0 0 1 180 0 V70 Z' fill='#050a0a' stroke='#3b504d' stroke-width='10'/>
<path d='M740 70V350M690 160H790M700 250H780' stroke='#3b504d' stroke-width='6'/>
<rect x='900' y='300' width='640' height='22' fill='#2a1d14'/>
<rect x='960' y='322' width='14' height='60' fill='#2a1d14'/><rect x='1470' y='322' width='14' height='60' fill='#2a1d14'/>
{bottles}
<ellipse cx='310' cy='820' rx='260' ry='150' fill='url(#fire)'/>
<ellipse cx='310' cy='560' rx='240' ry='190' fill='url(#green)'/>
<path d='M130 700 q0 -140 180 -140 q180 0 180 140 q0 120 -180 120 q-180 0 -180 -120z' fill='#07100f' stroke='#2b3d3a' stroke-width='8'/>
<ellipse cx='310' cy='566' rx='170' ry='34' fill='#6dffb0' fill-opacity='.55'/>
{bubbles}
<path d='M170 830 L120 940M310 840V950M450 830L500 940' stroke='#07100f' stroke-width='22'/>
<rect x='0' y='940' width='1600' height='60' fill='#050808'/>
</svg>"""


# ───────────────────────────── the clockmaker's workshop ─────────────────────────────
def workshop_svg() -> str:
    planks = "".join(f"<path d='M{x} 0V1000'/>" for x in range(0, 1600, 160))
    ticks = "".join(
        f"<path d='M{1180 + 168 * math.sin(math.radians(a)):.1f} {360 - 168 * math.cos(math.radians(a)):.1f}"
        f"L{1180 + 190 * math.sin(math.radians(a)):.1f} {360 - 190 * math.cos(math.radians(a)):.1f}'/>"
        for a in range(0, 360, 30)
    )
    gears = (
        f"<path d='{_gear(930, 640, 120, 98, 16)}' fill='#a97f33' fill-opacity='.30' stroke='#d9b25a' stroke-opacity='.55' stroke-width='4'/>"
        f"<circle cx='930' cy='640' r='34' fill='#0d0805'/>"
        f"<path d='{_gear(1130, 760, 80, 64, 11, .3)}' fill='#a97f33' fill-opacity='.26' stroke='#d9b25a' stroke-opacity='.5' stroke-width='4'/>"
        f"<circle cx='1130' cy='760' r='22' fill='#0d0805'/>"
        f"<path d='{_gear(1420, 700, 100, 80, 14, .1)}' fill='#a97f33' fill-opacity='.28' stroke='#d9b25a' stroke-opacity='.5' stroke-width='4'/>"
        f"<circle cx='1420' cy='700' r='28' fill='#0d0805'/>"
        f"<path d='{_gear(640, 130, 70, 56, 12, .2)}' fill='#a97f33' fill-opacity='.22' stroke='#d9b25a' stroke-opacity='.4' stroke-width='3'/>"
    )
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<linearGradient id='w' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#2b1c11'/><stop offset='1' stop-color='#0c0704'/></linearGradient>
<radialGradient id='lamp' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#ffc866' stop-opacity='.65'/><stop offset='1' stop-color='#ffc866' stop-opacity='0'/></radialGradient>
<radialGradient id='face' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#e6d3a0' stop-opacity='.38'/><stop offset='1' stop-color='#b99654' stop-opacity='.22'/></radialGradient>
</defs>
<rect width='1600' height='1000' fill='url(#w)'/>
<g stroke='#050302' stroke-opacity='.5' stroke-width='5'>{planks}</g>
<circle cx='1180' cy='360' r='218' fill='#231508'/>
<circle cx='1180' cy='360' r='206' fill='url(#face)' stroke='#c9a24a' stroke-width='14' stroke-opacity='.8'/>
<g stroke='#e8c97a' stroke-opacity='.7' stroke-width='6' stroke-linecap='round'>{ticks}</g>
<path d='M1180 360 L1112 296' stroke='#0b0603' stroke-width='14' stroke-linecap='round'/>
<path d='M1180 360 L1298 238' stroke='#0b0603' stroke-width='9' stroke-linecap='round'/>
<circle cx='1180' cy='360' r='14' fill='#c9a24a'/>
{gears}
<rect x='90' y='170' width='210' height='760' rx='18' fill='#0a0604' stroke='#3a2615' stroke-width='8'/>
<rect x='118' y='200' width='154' height='200' rx='12' fill='#150d07'/>
<circle cx='195' cy='300' r='58' fill='none' stroke='#c9a24a' stroke-opacity='.5' stroke-width='6'/>
<path d='M195 300V268M195 300L218 312' stroke='#c9a24a' stroke-opacity='.6' stroke-width='5' stroke-linecap='round'/>
<path d='M195 430V760' stroke='#c9a24a' stroke-opacity='.45' stroke-width='6'/>
<circle cx='195' cy='790' r='46' fill='#c9a24a' fill-opacity='.35' stroke='#c9a24a' stroke-opacity='.6' stroke-width='5'/>
<path d='M800 0V110' stroke='#120a05' stroke-width='5'/>
<path d='M740 110 h120 l-26 60 h-68z' fill='#0e0805'/>
<ellipse cx='800' cy='180' rx='420' ry='300' fill='url(#lamp)'/>
<rect x='0' y='900' width='1600' height='100' fill='#080503'/>
<rect x='520' y='880' width='900' height='40' fill='#130b06'/>
</svg>"""


# ───────────────────────────── the pharaoh's tomb ─────────────────────────────
def tomb_svg() -> str:
    blocks = []
    for row, y in enumerate(range(0, 1000, 125)):
        blocks.append(f"<path d='M0 {y}H1600'/>")
        off = 0 if row % 2 == 0 else 150
        for x in range(off, 1600, 300):
            blocks.append(f"<path d='M{x} {y}V{y + 125}'/>")
    glyphs = ""
    for i, x in enumerate(range(90, 1600, 150)):
        kind = i % 4
        if kind == 0:   # eye
            glyphs += (f"<ellipse cx='{x}' cy='160' rx='34' ry='18'/><circle cx='{x}' cy='160' r='8'/>"
                       f"<path d='M{x - 14} 186q14 22 28 0'/>")
        elif kind == 1:  # ankh
            glyphs += f"<ellipse cx='{x}' cy='140' rx='15' ry='20'/><path d='M{x} 160V210M{x - 24} 178H{x + 24}'/>"
        elif kind == 2:  # waves
            glyphs += f"<path d='M{x - 36} 150q18 -20 36 0t36 0M{x - 36} 180q18 -20 36 0t36 0'/>"
        else:            # bird
            glyphs += (f"<path d='M{x - 30} 190q10 -50 40 -40q20 -26 36 4q-16 6 -20 20q-8 22 -56 16z'/>"
                       f"<path d='M{x + 6} 190V214'/>")
    torches = ""
    for tx in (250, 1350):
        torches += (f"<ellipse cx='{tx}' cy='360' rx='330' ry='400' fill='url(#fire)'/>"
                    f"<path d='M{tx} 520V400' stroke='#0a0603' stroke-width='18'/>"
                    f"<path d='M{tx - 24} 400h48l-8 -34h-32z' fill='#0a0603'/>"
                    f"<path d='M{tx} 366c-34 -34 -22 -70 0 -100c22 30 34 66 0 100z' fill='#ffb347' fill-opacity='.95'/>"
                    f"<path d='M{tx} 362c-16 -18 -10 -38 0 -54c10 16 16 36 0 54z' fill='#fff0b0' fill-opacity='.9'/>")
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<linearGradient id='w' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#3a2a17'/><stop offset='1' stop-color='#0e0904'/></linearGradient>
<radialGradient id='fire' cx='.5' cy='.5' r='.5'><stop offset='0' stop-color='#ff9a3c' stop-opacity='.42'/><stop offset='1' stop-color='#ff9a3c' stop-opacity='0'/></radialGradient>
</defs>
<rect width='1600' height='1000' fill='url(#w)'/>
<g stroke='#060301' stroke-opacity='.6' stroke-width='5' fill='none'>{''.join(blocks)}</g>
<rect x='0' y='96' width='1600' height='140' fill='#1a1109' fill-opacity='.55'/>
<g fill='none' stroke='#c9a24a' stroke-opacity='.42' stroke-width='5' stroke-linecap='round'>{glyphs}</g>
<path d='M0 96H1600M0 236H1600' stroke='#c9a24a' stroke-opacity='.4' stroke-width='6'/>
{torches}
<path d='M560 830 L640 700 H960 L1040 830 V900 H560 Z' fill='#0a0603' fill-opacity='.9' stroke='#3a2a17' stroke-width='6'/>
<path d='M600 800H1000' stroke='#c9a24a' stroke-opacity='.4' stroke-width='5'/>
<g fill='#080502'>
<path d='M150 900 L190 700 L230 900Z'/><circle cx='190' cy='680' r='26'/>
<path d='M1370 900 L1410 700 L1450 900Z'/><circle cx='1410' cy='680' r='26'/>
</g>
<rect x='0' y='900' width='1600' height='100' fill='#1b1208'/>
<path d='M0 930q200 -26 400 0t400 0t400 0t400 0' fill='none' stroke='#5a4224' stroke-opacity='.6' stroke-width='4'/>
</svg>"""
