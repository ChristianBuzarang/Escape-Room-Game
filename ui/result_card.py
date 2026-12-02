"""Shareable result card: a PNG the player can download after escaping."""

import io
import math
from datetime import date

from PIL import Image, ImageDraw, ImageFont

W, H = 1000, 560
INK, PARCH, BRASS, BRASS_HI, WAX = (28, 16, 10), (244, 232, 201), (201, 162, 74), (240, 213, 138), (139, 31, 26)

_FONTS = {
    "serif": ["georgia.ttf", "Georgia.ttf", "times.ttf", "DejaVuSerif.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "LiberationSerif-Regular.ttf"],
    "bold": ["georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"],
}


def _font(kind, size):
    for name in _FONTS[kind]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)  # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def _centered(d, y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill)


def _star(d, cx, cy, r, fill, outline):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill, outline=outline)


def build_card(stats: dict) -> bytes:
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    for y in range(H):  # soft vertical glow
        k = 1 - abs(y - H * 0.35) / H
        d.line([(0, y), (W, y)], fill=(int(28 + 26 * k), int(16 + 14 * k), int(10 + 8 * k)))
    d.rectangle([18, 18, W - 18, H - 18], outline=BRASS, width=3)
    d.rectangle([28, 28, W - 28, H - 28], outline=(120, 92, 40), width=1)

    _centered(d, 52, "CASE CLOSED  ·  AN ESCAPE MYSTERY", _font("serif", 20), BRASS)
    _centered(d, 92, "ESCAPED!" if stats["won"] else "LOCKED IN", _font("bold", 74), BRASS_HI)
    _centered(d, 190, stats["room"], _font("serif", 34), PARCH)

    for i in range(3):
        on = i < stats["stars"] and stats["won"]
        _star(d, W / 2 + (i - 1) * 84, 285, 34, BRASS_HI if on else (60, 44, 28), BRASS if on else (90, 70, 40))

    tiles = [("TURNS", f'{stats["turns_used"]}/{stats["max_turns"]}'), ("HINTS", str(stats["hints"])),
             ("WRONG TRIES", str(stats["wrong"])), ("DIFFICULTY", stats["difficulty"])]
    tw = 200
    x0 = (W - tw * len(tiles)) / 2
    for i, (k, v) in enumerate(tiles):
        x = x0 + i * tw
        d.rounded_rectangle([x + 8, 350, x + tw - 8, 440], radius=10, fill=(52, 34, 22), outline=(120, 92, 40))
        vw = d.textlength(v, font=_font("bold", 34))
        d.text((x + (tw - vw) / 2, 362), v, font=_font("bold", 34), fill=PARCH)
        kw = d.textlength(k, font=_font("serif", 15))
        d.text((x + (tw - kw) / 2, 410), k, font=_font("serif", 15), fill=BRASS)

    _centered(d, 462, f'SCORE  {stats["score"]:,}', _font("bold", 36), BRASS_HI)
    _centered(d, 512, date.today().strftime("%d %B %Y"), _font("serif", 16), (150, 130, 100))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def summary_text(stats: dict) -> str:
    stars = "★" * stats["stars"] + "☆" * (3 - stats["stars"])
    hint_word = "hint" if stats["hints"] == 1 else "hints"
    return (f'I escaped {stats["room"]} on {stats["difficulty"]}! {stars}  '
            f'{stats["turns_used"]}/{stats["max_turns"]} turns, {stats["hints"]} {hint_word}, '
            f'score {stats["score"]:,}.')
