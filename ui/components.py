import html
import re

import streamlit as st

from ui.icons import icon

# Streamlit's own avatar slot only takes emoji/images, so it's hidden in CSS and
# the vintage SVG medallions below are drawn inside the bubbles instead.
GM_SEAL = icon("candle")
PLAYER_TOKEN = icon("magnifier")
TIER_NAMES = {1: "A Subtle Nudge", 2: "A Stronger Hint", 3: "The Full Answer"}


# ───────────────────────── helpers ─────────────────────────
def _html(s: str) -> None:
    """Render raw HTML. Strips indentation so Markdown never turns it into a code block."""
    cleaned = "\n".join(line.strip() for line in s.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def _rich(text: str) -> str:
    """Safe mini-markdown for LLM narration: escapes HTML, keeps **bold**, *italic*, paragraphs."""
    t = html.escape(text.strip())
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", t)
    paras = [p.replace("\n", "<br>") for p in re.split(r"\n\s*\n", t) if p.strip()]
    return "".join(f"<p>{p}</p>" for p in paras)


def _pips(n_on: int, total: int = 3) -> str:
    return '<span class="pips">' + "".join(
        f'<span class="pip{" on" if i < n_on else ""}"></span>' for i in range(total)
    ) + "</span>"


# ───────────────────────── header ─────────────────────────
SWASH_SVG = """
<svg class="ls-swash" viewBox="0 0 420 34" fill="none" aria-hidden="true">
<defs><linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#c9a24a" stop-opacity="0"/>
<stop offset=".5" stop-color="#f0d58a"/><stop offset="1" stop-color="#c9a24a" stop-opacity="0"/></linearGradient></defs>
<path d="M4 18 C 90 18, 120 4, 170 14 S 200 30, 210 17 S 240 4, 250 14 S 330 18, 416 18" stroke="url(#sg)" stroke-width="1.6"/>
<circle cx="210" cy="17" r="3.2" fill="#f0d58a"/>
<path d="M190 17 l4 -3 l4 3 l-4 3 Z M222 17 l4 -3 l4 3 l-4 3 Z" fill="#c9a24a"/>
</svg>
"""

def render_header(stages: list[str], stage: int, case_no: str = "No. 47-1927") -> None:
    tabs = []
    for i, name in enumerate(stages):
        if i < stage:
            cls, ic = "done", icon("check")
        elif i == stage:
            cls, ic = "current", icon("compass_star")
        else:
            cls, ic = "locked", icon("lock")
        tabs.append(
            f'<div class="ls-tab {cls}"><span class="n">{["I","II","III","IV","V","VI"][i]}</span>'
            f'{html.escape(name)}<span class="ic">{ic}</span></div>'
        )
    _html(f"""
    <div class="ls-header">
      <div class="ls-emblem" title="Sealed">{icon("keyhole")}</div>
      <div class="ls-kicker">Case {case_no} &nbsp;·&nbsp; An Escape Mystery</div>
      <h1 id="escape-room" class="ls-title">Escape Room</h1>
      {SWASH_SVG}
      <div class="ls-sub">The door has clicked shut behind you. Escape before the last candle burns out.</div>
    </div>
    <div class="ls-tabs">{''.join(tabs)}</div>
    """)


# ───────────────────────── chat feed ─────────────────────────
def render_message(msg: dict) -> None:
    """
    msg = {
      "role": "gm" | "player",
      "text": str,
      "turn": int | None,
      "unlocks": [{"kind": "item"|"clue", "label": str}],   # optional
      "hint_tier": 1|2|3 | None,                              # optional
    }
    """
    is_gm = msg["role"] == "gm"
    turn = msg.get("turn")
    turn_html = f'<span class="turn">TURN {turn:02d}</span>' if turn else ""

    with st.chat_message("assistant" if is_gm else "user"):
        if not is_gm:
            _html(f"""
            <div class="msg-player">
              <div class="p-text">
                <div class="msg-tag">You</div>
                <div class="msg-body">{html.escape(msg["text"])}</div>
              </div>
              <span class="p-token">{PLAYER_TOKEN}</span>
            </div>""")
            return

        tier = msg.get("hint_tier")
        if tier:
            body = (
                f'<div class="hint-card"><div class="tier">{icon("envelope")} {TIER_NAMES.get(tier, "Hint")} {_pips(tier)}</div>'
                f'<div class="msg-body">{_rich(msg["text"])}</div></div>'
            )
            tag = "The Game Master leans in…"
        else:
            body = f'<div class="msg-body">{_rich(msg["text"])}</div>'
            tag = "The Game Master"

        chips = ""
        if msg.get("unlocks"):
            chips = '<div class="unlocks">' + "".join(
                f'<span class="unlock {u["kind"]}">'
                f'{icon("key") + " Added to kit" if u["kind"] == "item" else icon("quill") + " Noted"}: {html.escape(u["label"])}</span>'
                for u in msg["unlocks"]
            ) + "</div>"

        _html(f"""
        <div class="msg-gm">
          <div class="msg-tag"><span class="seal">{GM_SEAL}</span><span class="who">{tag}</span>{turn_html}</div>
          {body}{chips}
          <div class="scroll-orn">❦</div>
        </div>""")


def render_end_banner(status: str, turns_left: int) -> None:
    if status == "won":
        _html(f"""
        <div class="banner victory">
          <div class="stamp">ESCAPED</div>
          <h2>The door swings open.</h2>
          <p>Cool night air rushes in. You slipped out with <b>{turns_left}</b> turn{"s" if turns_left != 1 else ""} to spare.</p>
        </div>""")
    elif status == "lost":
        _html("""
        <div class="banner defeat">
          <div class="stamp">LOCKED IN</div>
          <h2>The last candle gutters out.</h2>
          <p>Darkness settles over the study. The secrets keep themselves… for now.</p>
        </div>""")


SMOKE_SVG = """
<svg class="lo-smoke" viewBox="0 0 80 220" fill="none" aria-hidden="true">
<path class="w1" d="M40 218 C 30 185, 54 160, 40 128 S 24 72, 46 40 S 52 10, 36 0"/>
<path class="w2" d="M41 218 C 55 190, 32 158, 47 124 S 60 66, 38 30"/>
</svg>
"""


def render_lights_out(animate: bool = True) -> None:
    """Defeat sequence: flame flickers → snuffs out → smoke rises → room goes dark → message fades in.
    animate=False renders the final dark state instantly (used on later reruns)."""
    _html(f"""
    <div class="lo-overlay{' play' if animate else ''}" role="alert" aria-live="assertive">
      <div class="lo-dark"></div>
      <div class="lo-stage">
        <div class="lo-candle">
          <div class="lo-halo"></div>
          {SMOKE_SVG}
          <div class="lo-flame"></div>
          <div class="lo-wick"></div>
          <div class="lo-wax"></div>
          <div class="lo-dish"></div>
        </div>
        <div class="lo-msg">
          <div class="lo-stamp">LOCKED IN</div>
          <h2>The last candle gutters out.</h2>
          <p>Darkness swallows the study. Somewhere in the black, the lock keeps its secret.</p>
        </div>
      </div>
    </div>""")


_MOTE_SPECS = [
    (8, 3, 13, 0, 22, 0.45),
    (16, 4, 16, 2, -26, 0.38),
    (25, 2.5, 11, 4, 18, 0.50),
    (34, 3.5, 15, 1, -20, 0.35),
    (43, 4.5, 18, 5, 30, 0.42),
    (52, 3, 12, 3, -24, 0.48),
    (61, 2.5, 14, 6, 20, 0.40),
    (70, 4, 17, 2.5, -28, 0.36),
    (79, 3, 13, 4.5, 24, 0.46),
    (88, 3.5, 15, 1.5, -18, 0.42),
    (94, 2.5, 12, 3.5, 16, 0.38),
]


def render_ambient_layer(low_turns: bool, status: str) -> None:
    """Floating dust motes in candlelight, plus pulsing urgency vignette when turns are low."""
    if status == "lost":
        return
    motes = "".join(
        f'<span class="er-mote" style="--x:{x}%;--sz:{sz}px;--dur:{dur}s;--del:-{d}s;--drift:{dr}px;--op:{op}"></span>'
        for x, sz, dur, d, dr, op in _MOTE_SPECS
    )
    urgency = '<div class="er-urgency-vignette"></div>' if (low_turns and status == "playing") else ""
    _html(f'<div class="er-motes" aria-hidden="true">{motes}</div>{urgency}')


def render_situation_fx(event: str | None) -> None:
    """Trigger a non-blocking visual animation matching the current game event."""
    if not event:
        return
    if event == "puzzle_solved":
        _html(f"""
        <div class="sit-fx sit-solved" aria-hidden="true">
          <div class="sit-flash"></div>
          <div class="sit-toast">{icon("lock_open")}<span>Lock Unlatched!</span></div>
        </div>""")
    elif event == "wrong_attempt":
        _html(f"""
        <div class="sit-fx sit-wrong" aria-hidden="true">
          <div class="sit-flash"></div>
          <div class="sit-toast">{icon("lock")}<span>The Mechanism Holds Fast</span></div>
        </div>""")
    elif event == "hint":
        _html(f"""
        <div class="sit-fx sit-hint" aria-hidden="true">
          <div class="sit-flash"></div>
          <div class="sit-toast">{icon("candle")}<span>A Whisper in the Candlelight…</span></div>
        </div>""")
    elif event == "explore":
        _html("""
        <div class="sit-fx sit-explore" aria-hidden="true">
          <div class="sit-flash"></div>
        </div>""")


def render_victory_fx(animate: bool = True) -> None:
    """Moonlight & dawn beam streaming through the opened study door."""
    cls = "win-fx" if animate else "win-fx settled"
    _html(f'<div class="{cls}" aria-hidden="true"><div class="win-beam"></div></div>')


# ───────────────────────── sidebar ─────────────────────────
def render_sidebar(game: dict, stages: list[str], on_hint, on_restart, max_slots: int = 6) -> None:
    with st.sidebar:
        _html("""
        <div class="kit-head">
          <div class="s">Property of the Investigator</div>
          <div class="t">Investigator’s Kit</div>
        </div>""")

        # Turns remaining
        left, total = game["turns_left"], game["max_turns"]
        low = left <= max(3, total // 4)
        with st.container(key="turns_low" if low else "turns_ok"):
            _html(f'<div class="kit-label"><span><span class="turn-flame">{icon("candle")}</span> Candle (Turns)</span>'
                  f'<span class="v">{left} / {total}</span></div>')
            st.progress(max(0.0, min(1.0, left / total)))
            if low and game["status"] == "playing":
                _html('<div class="turn-warn">The wick is nearly spent — choose carefully!</div>')

        _html('<div class="kit-rule"></div>')

        # Locks opened
        cells = []
        for i, name in enumerate(stages):
            cls = "open" if i < game["stage"] else ("current" if i == game["stage"] else "")
            ic = icon("lock_open" if i < game["stage"] else "lock")
            cells.append(f'<div class="lock {cls}" title="{html.escape(name)}">{ic}<small>{html.escape(name.replace("The ", ""))}</small></div>')
        _html(f'<div class="kit-label"><span>{icon("lock")} Locks Opened</span><span class="v">{min(game["stage"], len(stages))} / {len(stages)}</span></div>'
              f'<div class="locks">{"".join(cells)}</div>')

        _html('<div class="kit-rule"></div>')

        # Inventory
        inv = game["inventory"]
        newest = game.get("new_item")
        slots = []
        for i in range(max(max_slots, len(inv))):
            if i < len(inv):
                it = inv[i]
                cls = "slot new" if it["name"] == newest else "slot"
                slots.append(f'<div class="{cls}" title="{html.escape(it.get("desc", ""))}">'
                             f'<div class="ic">{icon(it.get("icon", "gem"))}</div><div class="nm">{html.escape(it["name"])}</div></div>')
            else:
                slots.append('<div class="slot empty"><div class="ic">?</div></div>')
        _html(f'<div class="kit-label"><span>{icon("satchel")} Inventory</span><span class="v">{len(inv)} / {max_slots}</span></div>'
              f'<div class="inv">{"".join(slots)}</div>')

        _html('<div class="kit-rule"></div>')

        # Clues notebook
        clues = game["clues"]
        # (icons on expander headers and buttons are added via CSS masks, see styles.py)
        clues = game["clues"]
        total = game.get("clue_total")
        count = f"{len(clues)} / {total}" if total else f"{len(clues)}"
        with st.container(key="clues_box"):
            with st.expander(f"Clues Found  ({count})", expanded=bool(clues)):
                _html(render_clue_cards(clues, total))

        _html('<div class="kit-rule"></div>')

        # Utilities
        playing = game["status"] == "playing"
        tier_used = game["hint_tier"]
        next_tier = min(tier_used + 1, 3)
        with st.container(key="hint_zone"):
            st.button("Ask for a Hint", on_click=on_hint, disabled=not playing or tier_used >= 3, key="hint_btn", use_container_width=True)
        _html(f'<div class="hint-meta">Next: {TIER_NAMES[next_tier] if tier_used < 3 else "No hints left for this lock"} {_pips(tier_used)}</div>')

        st.write("")
        with st.container(key="guide"):
            with st.expander("Field Guide"):
                _html("""
                <div class="field-guide">
                Type what you'd do, in plain words:<br>
                <code>look around</code> <code>examine the desk</code><br>
                <code>take the bookmark</code> <code>use matchbox</code><br>
                <code>try code 1234</code><br><br>
                Every action burns one turn. Hints escalate from a nudge to the full answer.
                </div>""")

        st.write("")
        with st.container(key="audio_zone"):
            with st.expander("Atmosphere & Audio", expanded=False):
                music_on = st.session_state.get("audio_music", True)
                amb_on = st.session_state.get("audio_ambience", True)
                active = (music_on or amb_on) and game["status"] != "lost"
                label = "Moonlight Sonata · Hearth" if (music_on and amb_on) else ("Moonlight Sonata" if music_on else ("Study Hearth" if amb_on else "Muted"))
                _html(
                    f'<div class="audio-pill{" on" if active else ""}">'
                    f'<span>{label}</span>'
                    f'<span class="eq-bars"><span></span><span></span><span></span></span>'
                    f'</div>'
                )
                st.toggle("Background Music", value=True, key="audio_music")
                st.toggle("Fireplace Ambience", value=True, key="audio_ambience")
                st.toggle("Sound Effects", value=True, key="audio_sfx")
                st.slider("Volume", min_value=0.0, max_value=1.0, value=0.65, step=0.05, key="audio_volume")

        st.write("")
        with st.container(key="restart_zone"):
            with st.popover("Restart the Room", use_container_width=True):
                _html('<div class="field-guide">Relight every candle and lock the door again? All progress will be lost.</div>')
                st.button("Yes, start over", on_click=on_restart, key="restart_confirm", use_container_width=True)


CLUE_KINDS = {  # kind -> (stamp label, icon)
    "note": ("Note", "quill"),
    "inscription": ("Inscription", "candle"),
    "evidence": ("Evidence", "magnifier"),
    "code": ("Cipher", "lock"),
}
_TILTS = ["-0.8deg", "0.6deg", "-0.4deg", "0.9deg"]


def _circle_numbers(escaped: str) -> str:
    """Ring every number in red pencil, the way a detective marks a clue."""
    return re.sub(r"\b(\d+)\b", r'<span class="circled">\1</span>', escaped)


def render_clue_cards(clues: list, total: int | None = None) -> str:
    """Clues may be plain strings or dicts {title, text, kind, source, turn}. Newest gets a NEW seal."""
    cards = []
    for i, c in enumerate(clues, 1):
        c = c if isinstance(c, dict) else {"text": c}
        label, ic = CLUE_KINDS.get(c.get("kind", ""), ("Clue", "scroll"))
        title = f'<div class="clue-title">{html.escape(c["title"])}</div>' if c.get("title") else ""
        foot_bits = []
        if c.get("source"):
            foot_bits.append(f'<span>found at {html.escape(c["source"])}</span>')
        if c.get("turn"):
            foot_bits.append(f'<span>turn {int(c["turn"]):02d}</span>')
        foot = f'<div class="clue-foot">{"".join(foot_bits)}</div>' if foot_bits else ""
        is_new = i == len(clues)
        cards.append(
            f'<div class="clue{" new" if is_new else ""}" style="--tilt:{_TILTS[i % len(_TILTS)]}">'
            f'<span class="clip">{icon("paperclip")}</span>'
            f'{"<span class=new-seal>NEW</span>" if is_new else ""}'
            f'<div class="clue-head"><span>No. {i:02d}</span><span class="kind">{icon(ic)}{label}</span></div>'
            f'{title}<div class="clue-text">{_circle_numbers(html.escape(c["text"]))}</div>{foot}</div>'
        )
    missing = max(0, (total or 0) - len(clues))
    for _ in range(min(missing, 3)):
        cards.append(f'<div class="clue locked">{icon("lock")}<span>an unturned page…</span></div>')
    if not cards:
        cards.append(f'<div class="clue locked">{icon("magnifier")}<span>Nothing noted yet… look closer.</span></div>')
    head = ('<div class="case-sub"><span>Evidence, in order found</span>'
            f'<span>{len(clues)} filed</span></div>')
    return f'<div class="casefile">{head}{"".join(cards)}</div>'


def render_quick_actions(actions: list[str], on_pick) -> None:
    with st.container(key="quick_actions"):
        _html('<div class="qa-label">Try something…</div>')
        cols = st.columns(len(actions))
        for col, a in zip(cols, actions):
            col.button(a, key=f"qa_{a}", on_click=on_pick, args=(a,))
