"""The room picker ("lobby"): every room as a card, grouped by difficulty.

Shown when the app opens and whenever the player chooses another room. The cards are plain
Streamlit containers (keys "roomcard_<n>") styled in LOBBY_CSS, each with an "Enter the room"
button that calls on_pick(path). Rooms the player has already escaped carry an ESCAPED stamp.
"""

import html
import re

import streamlit as st

from ui.components import _html, _pips, _sync_theme
from ui.icons import icon
from ui.styles import _mask_icon
from ui.themes import TAGLINE, resolve_theme

TIER_INFO = {
    "Easy": ("Easy", 1),
    "Medium": ("Medium", 2),
    "Hard": ("Hard", 3),
}


def _tagline(room: dict) -> str:
    if room.get("theme"):  # the room file names its theme, so it has a ready-made tagline
        return TAGLINE.get(resolve_theme(room["theme"]), "")
    # a room without a THEME line: use the first sentence of its intro
    first = re.split(r"(?<=[.!?])\s", room["intro"].strip(), maxsplit=1)[0]
    return first if len(first) <= 120 else first[:117].rstrip() + "…"


def _stars(n: int) -> str:
    return "★" * n + "☆" * (3 - n)


def _card_html(room: dict, result: dict | None, next_up: bool) -> str:
    diff = room["difficulty"]
    n_on = TIER_INFO.get(diff, ("", 2))[1]
    badge = ""
    if result:
        badge = f'<div class="rc-badge done">ESCAPED &nbsp;{_stars(result["stars"])}</div>'
    elif next_up:
        badge = '<div class="rc-badge next">NEXT UP</div>'
    hints = "Hints free" if not room["hint_cost"] else f'Hints cost {room["hint_cost"]} turn'
    locks = f'{room["puzzles"]} locks'
    return f"""
    <div class="rc">
      {badge}
      <div class="rc-top"><span class="rc-diff {diff.lower()}">{html.escape(diff)}</span>{_pips(n_on)}</div>
      <h3 class="rc-name">{html.escape(room["name"])}</h3>
      <p class="rc-tag">{html.escape(_tagline(room))}</p>
      <div class="rc-meta">
        <span>{icon("lock")} {locks}</span>
        <span>{icon("candle")} {room["turns"]} turns</span>
        <span>{icon("envelope")} {hints}</span>
      </div>
    </div>"""


def render_lobby(rooms: list, results: dict, on_pick, difficulty_info: dict) -> None:
    """rooms = engine_adapter.list_rooms(); results = {room path: {"stars": n}}; on_pick(path) starts a room."""
    done = sum(1 for r in rooms if r["path"] in results)
    next_path = next((r["path"] for r in rooms if r["path"] not in results), None)
    sub = ("You have escaped every room. Try for three stars, or replay your favourite."
           if done == len(rooms) and rooms else "Pick a room. Escape it, then try another.")
    _html(f"""
    <div class="ls-header">
      <div class="ls-kicker">Choose your room &nbsp;·&nbsp; {done} of {len(rooms)} escaped</div>
      <h1 id="escape-room" class="ls-title">Escape Room</h1>
      <div class="ls-sub">{sub}</div>
    </div>""")

    n = 0
    for diff in difficulty_info:
        tier = [r for r in rooms if r["difficulty"] == diff]
        if not tier:
            continue
        _html(f'<div class="rc-tier"><span class="name">{html.escape(diff)}</span>'
              f'<span class="blurb">{html.escape(difficulty_info[diff]["blurb"])}</span></div>')
        for i in range(0, len(tier), 2):
            cols = st.columns(2)
            for col, room in zip(cols, tier[i:i + 2]):
                n += 1
                with col.container(key=f"roomcard_{n}"):
                    _html(_card_html(room, results.get(room["path"]), room["path"] == next_path))
                    st.button("Play again" if room["path"] in results else "Enter the room",
                              key=f"enter_{n}", on_click=on_pick, args=(room["path"],),
                              use_container_width=True)


def render_lobby_sidebar() -> None:
    with st.sidebar:
        _html("""
        <div class="kit-head">
          <div class="s">Property of the Investigator</div>
          <div class="t">Case Files</div>
        </div>""")
        with st.container(key="guide"):
            with st.expander("How it works", expanded=True):
                _html("""
                <div class="field-guide">
                Every room is a locked puzzle chain. Type what you would do, in plain words,
                and solve each lock to escape.<br><br>
                <b>Easy</b> rooms give you the most turns and free hints.
                <b>Hard</b> rooms give you the fewest, and every hint burns an extra turn.<br><br>
                Escape a room, then come back here to pick another.
                </div>""")
        st.write("")
        with st.container(key="theme_zone"):
            st.toggle("Dark Mode", key="dark_mode", on_change=_sync_theme,
                      help="Dark scrolls and darker paper, easier on the eyes at night.")


LOBBY_CSS = "<style>" + """
/* ───────────────────────── room picker ───────────────────────── */
.rc-tier{display:flex; align-items:baseline; gap:.9rem; margin:1.6rem 0 .7rem; padding-bottom:.35rem;
  border-bottom:1px solid rgba(201,162,74,.35);}
.rc-tier .name{font-family:var(--f-display); font-size:2.3rem; line-height:1; color:var(--brass-hi);
  text-shadow:0 0 14px rgba(240,213,138,.22);}
.rc-tier .blurb{font-family:var(--f-type); font-size:.78rem; letter-spacing:.08em; color:var(--muted); text-transform:uppercase;}

[class*="st-key-roomcard_"]{
  position:relative; padding:1rem 1.1rem .9rem; border-radius:10px;
  background:linear-gradient(180deg,#3a2418,#22140c); border:1px solid rgba(201,162,74,.5);
  box-shadow:0 0 0 1px rgba(0,0,0,.5), 0 10px 26px rgba(0,0,0,.5), inset 0 1px 0 rgba(240,213,138,.12);
  transition:transform .15s, border-color .15s, box-shadow .15s;
}
[class*="st-key-roomcard_"]:hover{transform:translateY(-2px); border-color:var(--brass-hi);
  box-shadow:0 0 0 1px rgba(0,0,0,.5), 0 14px 30px rgba(0,0,0,.55), 0 0 22px rgba(232,169,72,.18);}
.rc{position:relative; min-height:11.2rem;}
.rc-top{display:flex; align-items:center; justify-content:space-between; margin-bottom:.45rem;}
.rc-diff{font-family:var(--f-type); font-size:.72rem; letter-spacing:.22em; text-transform:uppercase;
  padding:.12rem .55rem; border-radius:999px; border:1px solid currentColor;}
.rc-diff.easy{color:#8fd19a;} .rc-diff.medium{color:#f0c36a;} .rc-diff.hard{color:#e8806a;}
.rc .pip{border-color:var(--brass);} .rc .pip.on{background:var(--brass);}
.rc h3.rc-name{font-family:var(--f-label); font-weight:400; font-size:1.45rem; line-height:1.2; margin:.15rem 0 .35rem;
  color:var(--parchment); padding:0;}
.rc p.rc-tag{font-family:var(--f-body); font-style:italic; font-size:1.02rem; line-height:1.35; color:var(--muted); margin:0 0 .7rem;}
.rc-meta{display:flex; flex-wrap:wrap; gap:.3rem .9rem; font-family:var(--f-type); font-size:.74rem; color:var(--brass-hi);
  letter-spacing:.04em;}
.rc-meta span{display:inline-flex; align-items:center; gap:.35rem;}
.rc-meta .vi{width:1.1em; height:1.1em; color:var(--brass);}
.rc-badge{position:absolute; top:-1.45rem; right:-.5rem; font-family:var(--f-type); font-size:.7rem; letter-spacing:.2em;
  padding:.15rem .6rem; border:2px double currentColor; border-radius:3px; transform:rotate(3deg); background:#1b0f09;}
.rc-badge.done{color:#8fd19a;} .rc-badge.next{color:var(--amber);}
[class*="st-key-roomcard_"] .stButton{margin-top:.2rem;}
[class*="st-key-roomcard_"] .stButton > button{width:100%;}

/* ── the "Choose another room" controls ── */
[data-testid="stSidebar"] .st-key-rooms_zone [data-testid="stElementContainer"],
[data-testid="stSidebar"] .st-key-rooms_zone [data-testid="stPopover"],
[data-testid="stSidebar"] .st-key-rooms_zone [data-testid="stPopover"] > div,
[data-testid="stSidebar"] .st-key-rooms_zone [data-testid="stPopover"] > div > div{width:100%;}
.st-key-rooms_zone .stButton > button, .st-key-rooms_zone [data-testid="stPopover"] button{
  background:linear-gradient(180deg,#4a2b1c,#2a170e); color:var(--parchment); border-color:rgba(201,162,74,.45);
  box-shadow:0 3px 0 #120a07, 0 6px 14px rgba(0,0,0,.45);
}
.kit-room{font-family:var(--f-type); font-size:.72rem; letter-spacing:.16em; text-transform:uppercase; color:var(--brass-hi);
  margin-top:.4rem; line-height:1.4;}
.kit-room .d{color:var(--muted);}

/* end-of-game buttons: the "choose another room" button sits under the replay button */
.stApp .st-key-endrooms_zone{display:flex; flex-direction:column; align-items:center; width:100%; margin-top:.2rem;}
.stApp .st-key-endrooms_zone > div,
.stApp .st-key-endrooms_zone [data-testid="stElementContainer"],
.stApp .st-key-endrooms_zone .stButton{width:100%; display:flex; justify-content:center;}
.stApp .st-key-endrooms_zone .stButton > button{width:100%; max-width:340px; margin:0 auto;
  display:flex; justify-content:center; align-items:center;}
.stApp .st-key-endrooms_zone .stButton > button p{display:flex; align-items:center; justify-content:center; text-align:center; width:100%; margin:0;}
.stApp .st-key-endrooms_zone .stButton > button{
  background:linear-gradient(180deg,#3a2418,#24150d); color:var(--parchment); border:1px solid rgba(201,162,74,.55);}
/* on the defeat screen the same button floats above the dark, just under "Strike a new match" */
.stApp .st-key-lostrooms_zone{
  position:fixed; left:50%; bottom:max(10px, calc(13vh - 64px)); transform:translateX(-50%); width:min(300px, 80vw); z-index:110;
  display:flex; flex-direction:column; align-items:center;
}
.stApp:has(.lo-overlay.play) .st-key-lostrooms_zone{animation:lo-reveal 1.2s ease-out 8.4s both;}
.stApp .st-key-lostrooms_zone > div,
.stApp .st-key-lostrooms_zone [data-testid="stElementContainer"],
.stApp .st-key-lostrooms_zone .stButton{width:100%; display:flex; justify-content:center;}
.st-key-lostrooms_zone .stButton > button{
  background:linear-gradient(180deg,#3a2216,#1e110a); color:var(--brass-hi); border:1px solid var(--brass-lo);
  box-shadow:0 0 0 1px rgba(201,162,74,.15), 0 8px 20px rgba(0,0,0,.7);}
.st-key-lostrooms_zone .stButton > button:hover{color:#fff3d1;}
""" + "\n".join([
    _mask_icon('.st-key-rooms_zone [data-testid="stPopover"] button p', "compass"),
    _mask_icon('.st-key-endrooms_zone .stButton > button p', "compass", "1.2em"),
    _mask_icon('.st-key-lostrooms_zone .stButton > button p', "compass", "1.2em"),
    _mask_icon('[class*="st-key-roomcard_"] .stButton > button p', "key", "1.2em"),
]) + "\n</style>"


def inject_lobby_css() -> None:
    """Always emitted (lobby and game), so the page keeps the same number of elements on every run."""
    st.markdown(LOBBY_CSS, unsafe_allow_html=True)
