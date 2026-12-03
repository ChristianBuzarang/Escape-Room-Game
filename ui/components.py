import html
import random
import re

import streamlit as st

from ui.icons import icon
from ui.themes import LIGHT_NOUN, ROOM_NOUN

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

def render_header(stages: list[str], stage: int, case_no: str = "No. 47-1927", just_solved: bool = False,
                  room_name: str = "", difficulty: str = "", theme: str = "study") -> None:
    """room_name / difficulty replace the case number in the small line above the title."""
    tabs = []
    for i, name in enumerate(stages):
        if i < stage:
            cls, ic = "done", icon("check")
            if just_solved and i == stage - 1:
                cls += " just-done"  # check mark pops + tab flashes
        elif i == stage:
            cls, ic = "current", icon("compass_star")
        else:
            cls, ic = "locked", icon("lock")
        tabs.append(
            f'<div class="ls-tab {cls}"><span class="n">{["I","II","III","IV","V","VI"][i]}</span>'
            f'{html.escape(name)}<span class="ic">{ic}</span></div>'
        )
    kicker = (f"{html.escape(room_name)} &nbsp;·&nbsp; {html.escape(difficulty)}" if room_name
              else f"Case {case_no} &nbsp;·&nbsp; An Escape Mystery")
    light = LIGHT_NOUN.get(theme, "candle")
    _html(f"""
    <div class="ls-header">
      <div class="ls-emblem" title="Sealed">{icon("keyhole")}</div>
      <div class="ls-kicker">{kicker}</div>
      <h1 id="escape-room" class="ls-title">Escape Room</h1>
      {SWASH_SVG}
      <div class="ls-sub">The door has clicked shut behind you. Escape before the last {light} burns out.</div>
    </div>
    <div class="ls-tabs">{''.join(tabs)}</div>
    """)


# ───────────────────────── chat feed ─────────────────────────
def render_message(msg: dict, fresh: dict | None = None) -> None:
    """
    msg = {
      "role": "gm" | "player",
      "text": str,
      "turn": int | None,
      "unlocks": [{"kind": "item"|"clue", "label": str}],   # optional
      "hint_tier": 1|2|3 | None,                              # optional
    }
    fresh = the effects plan (ui/effects.py) when this is the newest Game Master message.
            It switches on the typewriter text and the per-event animations.
    """
    is_gm = msg["role"] == "gm"
    turn = msg.get("turn")
    turn_html = f'<span class="turn">TURN {turn:02d}</span>' if turn else ""

    # typewriter + animation hooks (only for the newest message, so old ones never replay)
    tw_id = fresh["id"] if fresh and fresh.get("tw") else None
    body_attrs = f' tw" data-tw="{tw_id}' if tw_id else ""
    event = (fresh or {}).get("event")
    extra_cls = " wrong" if event == "wrong_attempt" else (" solved" if event in ("puzzle_solved", "game_won") else "")
    end_ms = int((fresh or {}).get("endMs", 0)) if fresh else 0
    fx_style = f' style="--d:{end_ms}ms"' if fresh else ""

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
                f'<div class="msg-body{body_attrs}">{_rich(msg["text"])}</div></div>'
            )
            tag = "The Game Master leans in…"
        else:
            body = f'<div class="msg-body{body_attrs}">{_rich(msg["text"])}</div>'
            tag = "The Game Master"

        chips = ""
        if msg.get("unlocks"):
            chip_delay = f' style="--d:{end_ms + 250}ms"' if fresh else ""
            chips = f'<div class="unlocks"{chip_delay}>' + "".join(
                f'<span class="unlock {"note" if u["kind"] == "clue" else u["kind"]}" style="--i:{n}">'
                f'{icon("key") + " Added to kit" if u["kind"] == "item" else icon("quill") + " Noted"}: {html.escape(u["label"])}</span>'
                for n, u in enumerate(msg["unlocks"])
            ) + "</div>"

        _html(f"""
        <div class="msg-gm{extra_cls}"{fx_style}>
          <div class="msg-tag"><span class="seal">{GM_SEAL}</span><span class="who">{tag}</span>{turn_html}</div>
          {body}{chips}
          <div class="scroll-orn">❦</div>
        </div>""")


def _sparks(n: int = 24) -> str:
    """Gold confetti that falls once when the player escapes."""
    rng = random.Random(11)
    colors = ["#f0d58a", "#c9a24a", "#fff3d1", "#e8a948"]
    return "".join(
        f'<i class="spark" style="--x:{rng.randint(4, 96)}%;--sd:{rng.uniform(0, 1.4):.2f}s;'
        f'--sr:{rng.randint(-40, 40)}deg;--sc:{rng.choice(colors)}"></i>'
        for _ in range(n)
    )


def _stars(n: int) -> str:
    return "".join(f'<span class="st{"" if i < n else " off"}" style="--i:{i}">★</span>' for i in range(3))


def _clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def render_end_banner(status: str, turns_left: int, delay_ms: int = 0, stats: dict | None = None,
                      theme: str = "study") -> None:
    """delay_ms holds the banner back until the typewriter has finished the last message.
    stats = {"turns_used", "max_turns", "hints", "seconds", "stars"} for the win screen (optional)."""
    place = ROOM_NOUN.get(theme, "study")
    light = LIGHT_NOUN.get(theme, "candle")
    if status == "won":
        stats_html = ""
        if stats:
            cells = [
                (f'{stats["turns_used"]}/{stats["max_turns"]}', "Turns used"),
                (str(stats["hints"]), "Hints used"),
                (_clock(stats["seconds"]), "Time"),
            ]
            stats_html = (
                '<div class="stats">'
                + "".join(f'<div class="stat" style="--i:{i}"><b>{v}</b><small>{k}</small></div>' for i, (v, k) in enumerate(cells))
                + f'</div><div class="stars" aria-label="{stats["stars"]} out of 3 stars">{_stars(stats["stars"])}</div>'
                + f'<div class="rank">{["", "Lucky Escapee", "Sharp Investigator", "Master Detective"][stats["stars"]]}</div>'
            )
        # On the winning turn the banner AND the "Enter the study again" button are held back (class "hold")
        # until the browser has finished typing the Game Master's last letter; escape_fx.js then releases them.
        # (A fixed CSS delay started too early, because the typing only starts once the sound script loads.)
        held = bool(delay_ms)
        hold = ("<style>"
                ".stApp .st-key-replay_zone{animation:lo-reveal .8s ease-out .7s both;}"
                ".stApp .st-key-endrooms_zone{animation:lo-reveal .8s ease-out .9s both;}"
                ".stApp:has(.banner.hold) .st-key-replay_zone,"
                ".stApp:has(.banner.hold) .st-key-endrooms_zone,"
                ".banner.hold, .banner.hold *, .banner.hold *::before, .banner.hold *::after"
                "{animation-play-state:paused !important;}"
                "</style>" if held else "")
        _html(f"""
        {hold}
        <div class="banner victory{' hold' if held else ''}">
          {_sparks()}
          <div class="stamp">ESCAPED</div>
          <h2>The door swings open.</h2>
          <p>Cool night air rushes in. You slipped out with <b>{turns_left}</b> turn{"s" if turns_left != 1 else ""} to spare.</p>
          {stats_html}
        </div>""")
    elif status == "lost":
        _html(f"""
        <div class="banner defeat">
          <div class="stamp">LOCKED IN</div>
          <h2>The last {light} gutters out.</h2>
          <p>Darkness settles over the {place}. The secrets keep themselves… for now.</p>
        </div>""")


SMOKE_SVG = """
<svg class="lo-smoke" viewBox="0 0 80 220" fill="none" aria-hidden="true">
<path class="w1" d="M40 218 C 30 185, 54 160, 40 128 S 24 72, 46 40 S 52 10, 36 0"/>
<path class="w2" d="M41 218 C 55 190, 32 158, 47 124 S 60 66, 38 30"/>
</svg>
"""


def render_lights_out(animate: bool = True, theme: str = "study") -> None:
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
          <h2>The last {LIGHT_NOUN.get(theme, "candle")} gutters out.</h2>
          <p>Darkness swallows the {ROOM_NOUN.get(theme, "study")}. Somewhere in the black, the lock keeps its secret.</p>
        </div>
      </div>
    </div>""")


# ───────────────────────── sidebar ─────────────────────────
def _sync_theme() -> None:
    """Remember the chosen theme in the URL (?theme=dark) so a browser refresh keeps it."""
    st.query_params["theme"] = "dark" if st.session_state.get("dark_mode") else "light"


def render_sidebar(game: dict, stages: list[str], on_hint, on_restart, on_rooms=None, max_slots: int = 6,
                   busy: bool = False) -> None:
    """busy=True while the Game Master is writing a reply: the hint button is locked until it finishes."""
    with st.sidebar:
        room_line = (f'<div class="kit-room">{html.escape(game["room_name"])}'
                     f' <span class="d">· {html.escape(game["difficulty"])}</span></div>'
                     if game.get("room_name") else "")
        _html(f"""
        <div class="kit-head">
          <div class="s">Property of the Investigator</div>
          <div class="t">Investigator’s Kit</div>
          {room_line}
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
            if cls == "open" and i == game["stage"] - 1 and game.get("just_solved"):
                cls += " just-opened"  # shackle wiggles when a lock has just been opened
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
            st.button("Ask for a Hint", on_click=on_hint, disabled=busy or not playing or tier_used >= 3, key="hint_btn", use_container_width=True)
        _html(f'<div class="hint-meta">Next: {TIER_NAMES[next_tier] if tier_used < 3 else "No hints left for this lock"} {_pips(tier_used)}</div>')
        cost = game.get("hint_cost", 0)
        if cost and playing:
            _html(f'<div class="hint-meta">Each hint burns {cost} extra turn{"s" if cost != 1 else ""} in this room.</div>')

        st.write("")
        with st.container(key="game_guide"):
            with st.expander("Field Guide"):
                _html("""
                <div class="field-guide">
                Type what you'd do, in plain words:<br>
                <code>look around</code> <code>examine the desk</code><br>
                <code>take the bookmark</code> <code>use matchbox</code><br>
                <code>try code 1234</code><br><br>
                Every action burns one turn. Hints escalate from a nudge to the full answer.<br><br>
                The Game Master types out each reply. Click the text to skip the typing.
                Soft music plays while you explore. The speaker button (top right) turns the sound on or off, and the sliders under it set the volume.
                </div>""")

        _html('<div class="kit-rule"></div>')

        with st.container(key="restart_zone"):
            with st.popover("Restart the Room", use_container_width=True):
                _html('<div class="field-guide">Relight every candle and lock the door again? All progress will be lost.</div>')
                st.button("Yes, start over", on_click=on_restart, key="restart_confirm", use_container_width=True)

        if on_rooms:
            with st.container(key="rooms_zone"):
                with st.popover("Choose Another Room", use_container_width=True):
                    _html('<div class="field-guide">Leave this room and pick a different one? Your progress in this room will be lost.</div>')
                    st.button("Yes, show me the rooms", on_click=on_rooms, key="rooms_confirm", use_container_width=True)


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


def render_quick_actions(actions: list[str], on_pick, disabled: bool = False) -> None:
    with st.container(key="quick_actions"):
        _html('<div class="qa-label">Try something…</div>')
        cols = st.columns(len(actions))
        # keyed by position, not text: two suggestions with the same wording would otherwise collide
        for i, (col, a) in enumerate(zip(cols, actions)):
            col.button(a, key=f"qa_{i}", on_click=on_pick, args=(a,), disabled=disabled)


# ───────────────────────── "the Game Master is thinking" dialog ─────────────────────────
LOADER_TIPS = [
    "Numbers written in a note are rarely there by accident.",
    "Stuck? Ask for a hint. The first one is only a gentle nudge.",
    "Read every label twice. Detectives miss what they skim.",
    "Items you pick up can be used later: try \"use\" plus the item's name.",
    "Every action burns one turn of the candle, so think before you type.",
    "Plain words work best: \"examine the desk\", \"try code 1234\".",
    "Order matters. Lightest to heaviest, oldest to newest, left to right.",
    "Some locks take letters, others take numbers. Check which before you guess.",
    "Click the Game Master's typing to skip straight to the end.",
    "A wrong guess is still a clue: it tells you what the answer is not.",
]


def loader_html(title: str, tip: str) -> str:
    """A modal card that covers the page while the Game Master writes (or a room is being set up):
    a swaying magnifying glass, the title, and one detective tip. Clicks can't reach the page under it."""
    return (
        '<div class="esc-loader" role="alertdialog" aria-modal="true" aria-live="polite" aria-busy="true">'
        '<div class="esc-loader-card">'
        '<div class="esc-loader-stage" aria-hidden="true">'
        '<span class="esc-loader-mark m1">?</span><span class="esc-loader-mark m2">✦</span>'
        f'<div class="esc-loader-glass">{icon("magnifier")}</div>'
        '<div class="esc-loader-shadow"></div>'
        '</div>'
        f'<div class="esc-loader-title">{html.escape(title)}<span class="esc-loader-dots">...</span></div>'
        f'<div class="esc-loader-tip">{html.escape(tip)}</div>'
        '</div></div>'
    )


def render_loader(slot, title: str = "The Game Master is thinking") -> None:
    """Draw the loading dialog into a st.empty() slot (call slot.empty() when the work is done)."""
    slot.markdown(loader_html(title, random.choice(LOADER_TIPS)), unsafe_allow_html=True)
