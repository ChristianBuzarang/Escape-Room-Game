"""
Fonts (Google Fonts):
  Pinyon Script       -> display title & calligraphic accents (cursive script)
  Milonga             -> labels, tags, clue titles (ornate vintage serif)
  Smythe              -> tabs & buttons (condensed Victorian display)
  Lancelot            -> Game Master narration & prose (calligraphic book serif)
  Special Elite       -> player input + case-file stamps (typewriter)
  Caveat              -> handwritten clue notebook

CSS hooks used:
  * .msg-gm / .msg-player markers inside chat bubbles, styled via :has()
  * st.container(key="...")  ->  .st-key-<key> classes (Streamlit >= 1.42)
"""

import base64
from pathlib import Path

import streamlit as st

from ui.icons import icon_mask_url

_BG_PATH = Path(__file__).resolve().parent.parent / "assets" / "study_bg.jpg"
_BG_URL = (
    f"url('data:image/jpeg;base64,{base64.b64encode(_BG_PATH.read_bytes()).decode('ascii')}')"
    if _BG_PATH.exists()
    else "none"
)

# Tiny inline SVG noise texture (works offline, no image files needed)
_NOISE = (
    "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'>"
    "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/>"
    "<feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .55 0'/></filter>"
    "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\")"
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@500;700&family=Cinzel:wght@600&family=Lancelot&family=Milonga&family=Pinyon+Script&family=Smythe&family=Special+Elite&display=swap');

:root{
  --ink:#0f0a07;
  --mahogany:#2b1810;
  --mahogany-2:#3a2216;
  --felt:#1b3226;
  --brass:#c9a24a;
  --brass-hi:#f0d58a;
  --brass-lo:#8a6a2a;
  --amber:#e8a948;
  --parchment:#ecdcb6;
  --parchment-2:#d6bf8e;
  --ink-brown:#3b2414;
  --wax:#9b2c1f;
  --wax-hi:#c4412f;
  --text:#efe3c8;
  --muted:#b9a67e;

  --f-display:'Pinyon Script', cursive;
  --f-label:'Milonga', Georgia, serif;
  --f-ui:'Smythe', Georgia, serif;
  --f-body:'Lancelot', Georgia, serif;
  --f-type:'Special Elite', 'Courier New', monospace;
  --f-hand:'Caveat', 'Segoe Print', cursive;
}

/* ───────────────────────── Room / background ───────────────────────── */
.stApp{
  background:
    radial-gradient(ellipse 60% 45% at 12% 0%, rgba(232,169,72,.22), transparent 70%),
    radial-gradient(ellipse 70% 60% at 100% 100%, rgba(27,50,38,.75), transparent 70%),
    radial-gradient(ellipse 120% 90% at 50% 40%, #24150d 0%, #140d09 60%, #0a0605 100%),
    repeating-linear-gradient(92deg, rgba(255,255,255,.012) 0 2px, transparent 2px 9px);
  color:var(--text);
}
/* blurred, sepia-toned study room photo blended behind the UI */
[data-testid="stAppViewContainer"]::before{
  content:""; position:fixed; inset:-8px; pointer-events:none; z-index:0;
  background-image:""" + _BG_URL + """;
  background-position:center; background-size:cover; background-repeat:no-repeat;
  filter:blur(2px) sepia(.35) brightness(.58) contrast(1.06) saturate(.82);
  transform:scale(1.02);
  opacity:.8;
}
/* grain */
.stApp::after{
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
  background-image:""" + _NOISE + """; opacity:.18; mix-blend-mode:overlay;
}
/* candlelight god-ray, slowly flickering (poster reference) */
.stApp::before{
  content:""; position:fixed; inset:-20% -10% auto auto; width:85vw; height:140vh;
  pointer-events:none; z-index:0;
  background:linear-gradient(115deg, transparent 35%, rgba(240,213,138,.07) 48%, rgba(240,213,138,.02) 58%, transparent 66%);
  animation:flicker 7s ease-in-out infinite;
}
@keyframes flicker{0%,100%{opacity:.85}40%{opacity:1}55%{opacity:.7}70%{opacity:.95}}

[data-testid="stHeader"]{background:transparent;}
[data-testid="stDecoration"], #MainMenu, footer{display:none !important;}
.block-container{padding-top:2.2rem; padding-bottom:7rem; max-width:860px; position:relative; z-index:1;}

html, body, .stApp, .stMarkdown, p, li{font-family:var(--f-body);}
.stMarkdown p{font-size:1.12rem; line-height:1.55;}

/* ───────────────────────── Header ───────────────────────── */
.ls-header{text-align:center; margin-bottom:.4rem; position:relative;}
.ls-kicker{
  font-family:var(--f-type); font-size:.78rem; letter-spacing:.28em; text-transform:uppercase;
  color:var(--muted); display:inline-flex; gap:.7rem; align-items:center;
}
.ls-kicker::before,.ls-kicker::after{content:""; width:38px; height:1px; background:linear-gradient(90deg,transparent,var(--brass));}
.ls-kicker::after{transform:scaleX(-1);}
.stApp .ls-header h1.ls-title{
  font-family:var(--f-display) !important; font-weight:400; font-size:clamp(3.2rem, 8.5vw, 5.4rem);
  line-height:1.15; padding:.05em .18em; margin:.25rem 0 0; letter-spacing:.01em;
  background:linear-gradient(180deg, #fff3d1 0%, var(--brass-hi) 45%, var(--brass) 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent;
  filter:drop-shadow(0 0 18px rgba(240,213,138,.28)) drop-shadow(0 2px 0 rgba(0,0,0,.6));
}
.ls-title .amp{font-style:italic; font-size:.7em;}
.ls-swash{display:block; margin:-.2rem auto 0; width:min(420px,80%); height:34px; overflow:visible;}
.ls-sub{font-family:var(--f-body); font-style:italic; font-size:1.2rem; color:var(--muted); margin:.1rem 0 1.2rem;}
.ls-emblem{
  position:absolute; right:0; top:0; width:54px; height:54px; border-radius:50%;
  display:grid; place-items:center;
  background:radial-gradient(circle at 35% 30%, var(--wax-hi), var(--wax) 55%, #5e1810 100%);
  box-shadow:0 4px 12px rgba(0,0,0,.6), inset 0 -3px 6px rgba(0,0,0,.35), inset 0 2px 3px rgba(255,255,255,.18);
  transform:rotate(-8deg);
}
.ls-emblem svg{width:26px; height:26px;}

/* Casebook stage tabs */
.ls-tabs{display:flex; gap:.35rem; justify-content:center; flex-wrap:wrap; margin:0 0 1.6rem;
  border-bottom:1px solid rgba(201,162,74,.35); padding:0 .5rem;}
.ls-tab{
  font-family:var(--f-ui); font-size:1.12rem; letter-spacing:.05em;
  padding:.45rem .95rem .35rem; border-radius:8px 8px 0 0; position:relative; top:1px;
  background:linear-gradient(180deg,#3a2418,#24150d); color:var(--muted);
  border:1px solid rgba(201,162,74,.25); border-bottom:none;
  display:flex; gap:.4rem; align-items:center;
}
.ls-tab .n{font-family:var(--f-type); font-size:.7rem; opacity:.7;}
.ls-tab.done{color:var(--brass-hi);}
.ls-tab.done .ic{color:var(--brass);}
.ls-tab.current{
  background:linear-gradient(180deg,var(--parchment),var(--parchment-2)); color:var(--ink-brown);
  border-color:var(--brass); box-shadow:0 -6px 18px rgba(232,169,72,.25);
}
.ls-tab.locked{opacity:.55;}

/* ───────────────────────── Chat bubbles ───────────────────────── */
[data-testid="stChatMessage"]{background:transparent; padding:0; gap:.8rem; margin-bottom:1.3rem; position:relative; z-index:1;}

/* Game Master — vintage scroll.
   The chat container holds the two wooden rods (::before / ::after) and the drop shadow;
   the inner .msg-gm is the parchment sheet with ragged, hand-torn sides. */
[data-testid="stChatMessage"]:has(.msg-gm){
  background:none; border:none; box-shadow:none; border-radius:0;
  padding:13px 0; margin:0 9% 1.6rem 16px;
  color:var(--ink-brown);
  filter:drop-shadow(0 16px 18px rgba(0,0,0,.55)) drop-shadow(0 2px 2px rgba(0,0,0,.35));
  animation:unroll .8s cubic-bezier(.3,.7,.3,1) both;
}
@keyframes unroll{
  from{clip-path:inset(0 -60px calc(100% - 30px) -60px);}
  to{clip-path:inset(-60px -60px -60px -60px);}
}
[data-testid="stChatMessage"]:has(.msg-gm) [data-testid^="stChatMessageAvatar"]{display:none !important;}

/* the rolled ends: paper cylinder + turned-wood knobs */
[data-testid="stChatMessage"]:has(.msg-gm)::before,
[data-testid="stChatMessage"]:has(.msg-gm)::after{
  content:""; position:absolute; left:-16px; right:-16px; height:26px; z-index:3; border-radius:13px;
  background:
    radial-gradient(circle at 35% 30%, #d39a55, #7a4a1e 45%, #3a210c 75%, #1f1206) left center / 28px 28px no-repeat,
    radial-gradient(circle at 35% 30%, #d39a55, #7a4a1e 45%, #3a210c 75%, #1f1206) right center / 28px 28px no-repeat,
    linear-gradient(90deg, transparent 26px, rgba(80,50,20,.55) 26px 27px, transparent 27px 31px, rgba(80,50,20,.35) 31px 32px, transparent 32px calc(100% - 32px),
      rgba(80,50,20,.35) calc(100% - 32px) calc(100% - 31px), transparent calc(100% - 31px) calc(100% - 27px), rgba(80,50,20,.55) calc(100% - 27px) calc(100% - 26px), transparent 0) center / 100% 100% no-repeat,
    linear-gradient(180deg, #6e4c22 0%, #c9aa6e 14%, #f5e6c0 38%, #fff6dc 46%, #e2c993 66%, #a8834a 86%, #5a3c18 100%) center / calc(100% - 22px) 22px no-repeat;
}
[data-testid="stChatMessage"]:has(.msg-gm)::before{top:0;}
[data-testid="stChatMessage"]:has(.msg-gm)::after{bottom:0;}

.msg-gm{
  position:relative;
  padding:1.6rem 2.3rem 1.3rem;
  background:
    radial-gradient(ellipse 120px 80px at 88% 22%, rgba(140,90,35,.18), transparent 70%),
    radial-gradient(ellipse 90px 60px at 12% 78%, rgba(120,70,25,.16), transparent 70%),
    radial-gradient(circle 26px at 78% 84%, transparent 70%, rgba(130,80,30,.22) 80%, transparent 92%),
    radial-gradient(ellipse at 30% 10%, rgba(255,250,228,.6), transparent 55%),
    repeating-linear-gradient(3deg, rgba(120,75,25,.05) 0 1px, transparent 1px 5px),
    repeating-linear-gradient(-88deg, rgba(120,75,25,.035) 0 1px, transparent 1px 7px),
    linear-gradient(180deg, #e8cf98 0%, #f2deb1 18%, #eed6a4 60%, #ddbf82 100%);
  box-shadow:
    inset 0 22px 18px -14px rgba(70,40,12,.55),
    inset 0 -22px 18px -14px rgba(70,40,12,.55),
    inset 0 0 70px rgba(120,70,20,.45),
    inset 0 0 6px rgba(90,50,15,.5);
  clip-path:polygon(
    0.6% 0, 0 6%, 0.9% 13%, 0.2% 21%, 1% 30%, 0.3% 39%, 0.8% 48%, 0 57%, 0.9% 66%, 0.3% 75%, 1% 84%, 0.2% 92%, 0.7% 100%,
    99.4% 100%, 100% 93%, 99.1% 85%, 99.8% 76%, 99% 67%, 99.7% 58%, 99.2% 49%, 100% 40%, 99.1% 31%, 99.7% 22%, 99% 13%, 99.8% 6%, 99.3% 0);
}
/* faint double rule framing the writing, like an old charter */
.msg-gm::before{
  content:""; position:absolute; inset:.85rem 1.2rem; pointer-events:none;
  border:1px solid rgba(122,79,34,.28); outline:1px solid rgba(122,79,34,.14); outline-offset:3px;
}
.msg-gm .msg-tag{justify-content:center; align-items:center; position:relative; margin-bottom:.55rem; gap:.6rem;}
.msg-gm .msg-tag .who{display:inline-flex; align-items:center; gap:.55rem; font-size:.95rem; letter-spacing:.12em;}
.msg-gm .msg-tag .who::before, .msg-gm .msg-tag .who::after{content:""; width:34px; height:1px; background:linear-gradient(90deg, transparent, #7a4f22);}
.msg-gm .msg-tag .who::after{transform:scaleX(-1);}
.msg-gm .msg-tag .turn{position:absolute; right:0; top:50%; transform:translateY(-50%);}
.msg-gm .seal{
  position:absolute; left:-.4rem; top:50%; transform:translateY(-50%) rotate(-12deg);
  width:2.1rem; height:2.1rem; border-radius:50%; display:grid; place-items:center; font-size:.95rem;
  background:radial-gradient(circle at 35% 30%, var(--wax-hi), var(--wax) 55%, #5e1810);
  box-shadow:0 2px 4px rgba(0,0,0,.4), inset 0 -2px 4px rgba(0,0,0,.35), inset 0 0 0 3px rgba(94,24,16,.55);
}
.scroll-orn{text-align:center; color:#9a6b35; font-size:1.1rem; line-height:1; margin-top:.5rem; opacity:.8;}
/* Player — typed slip on dark leather, pinned right */
[data-testid="stChatMessage"]:has(.msg-player){
  flex-direction:row-reverse;
  background:linear-gradient(160deg, #3b2418, #24150d);
  border:1px dashed rgba(201,162,74,.55);
  padding:.95rem 1.15rem !important;
  border-radius:14px 4px 14px 14px;
  margin-left:16%;
  box-shadow:0 8px 22px rgba(0,0,0,.5);
  animation:rise .35s ease-out both;
}
[data-testid="stChatMessage"]:has(.msg-player) [data-testid="stChatMessageContent"],
[data-testid="stChatMessage"]:has(.msg-player) [data-testid="stVerticalBlock"],
[data-testid="stChatMessage"]:has(.msg-player) [data-testid="stElementContainer"],
[data-testid="stChatMessage"]:has(.msg-player) [data-testid="stMarkdown"],
[data-testid="stChatMessage"]:has(.msg-player) [data-testid="stMarkdownContainer"]{
  padding:0 !important; margin:0 !important; gap:0 !important;
}
[data-testid="stChatMessage"]:has(.msg-player)::before{ /* red pin from the corkboard reference */
  content:""; position:absolute; top:-6px; left:18px; width:13px; height:13px; border-radius:50%;
  background:radial-gradient(circle at 35% 30%, #ff8a73, var(--wax-hi) 45%, #6e1a10);
  box-shadow:0 2px 4px rgba(0,0,0,.6);
}
@keyframes rise{from{opacity:0; transform:translateY(8px)}to{opacity:1; transform:none}}

/* avatars as wax seals / brass tokens */
[data-testid="stChatMessage"] [data-testid^="stChatMessageAvatar"]{
  width:2.4rem; height:2.4rem; border-radius:50%; display:grid; place-items:center; font-size:1.15rem;
}
[data-testid="stChatMessage"]:has(.msg-gm) [data-testid^="stChatMessageAvatar"]{
  background:radial-gradient(circle at 35% 30%, var(--wax-hi), var(--wax) 55%, #5e1810);
  box-shadow:0 3px 8px rgba(0,0,0,.45), inset 0 -2px 5px rgba(0,0,0,.35);
}
[data-testid="stChatMessage"]:has(.msg-player) [data-testid^="stChatMessageAvatar"]{
  background:radial-gradient(circle at 35% 30%, var(--brass-hi), var(--brass) 50%, var(--brass-lo));
  box-shadow:0 3px 8px rgba(0,0,0,.5);
}

.msg-tag{font-family:var(--f-label); font-size:.82rem; letter-spacing:.08em; margin-bottom:.25rem; display:flex; justify-content:space-between; gap:1rem;}
.msg-gm .msg-tag{color:#7a4f22;}
.msg-gm .msg-tag .turn{font-family:var(--f-type); font-size:.72rem; color:#8d6b45;}
.msg-gm .msg-body, .msg-gm .msg-body p{font-family:var(--f-body); font-size:1.17rem; line-height:1.55; color:var(--ink-brown); margin:0 0 .5rem;}
.msg-gm .msg-body p:last-child{margin-bottom:0;}
.msg-gm .msg-body strong{color:#5a1f12;}
.msg-gm .msg-body p:first-child::first-letter{
  font-family:var(--f-display); font-size:2.6em; float:left; line-height:.85; padding:0 .18em 0 .02em; margin-top:-.1em; color:var(--wax);
}
.msg-player .msg-tag{color:var(--brass); justify-content:flex-end; line-height:1.15; margin-bottom:.2rem;}
.msg-player .msg-body{font-family:var(--f-type); font-size:1.02rem; line-height:1.35; color:var(--parchment); text-align:right; letter-spacing:.02em; padding-bottom:.1rem;}
.msg-player .msg-body::before{content:"› "; color:var(--amber);}

/* unlock chips inside GM messages */
.unlocks{display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.7rem; padding-top:.6rem; border-top:1px dashed rgba(90,50,20,.35);}
.unlock{
  font-family:var(--f-label); font-size:.85rem; color:var(--parchment);
  background:linear-gradient(180deg,#4a2d1b,#2f1b10); border:1px solid var(--brass-lo);
  padding:.2rem .65rem; border-radius:999px; box-shadow:0 2px 5px rgba(0,0,0,.25);
}
.unlock.clue{background:linear-gradient(180deg,#24402f,#16281e);}

/* hint envelope */
.hint-card{
  margin-top:.2rem; padding:.75rem .9rem .8rem; border-radius:6px;
  background:repeating-linear-gradient(-45deg, rgba(155,44,31,.08) 0 10px, transparent 10px 20px), #f3e6c6;
  border:1px solid #b99a5e; position:relative;
}
.hint-card .tier{display:flex; align-items:center; gap:.5rem; font-family:var(--f-label); color:var(--wax); font-size:.9rem; margin-bottom:.25rem;}
.pips{display:inline-flex; gap:4px;}
.pip{width:9px; height:9px; border-radius:50%; border:1px solid var(--wax); background:transparent;}
.pip.on{background:var(--wax);}

/* ───────────────────────── End-state banners ───────────────────────── */
.banner{position:relative; text-align:center; padding:1.8rem 1.4rem 1.6rem; margin:.4rem 0 1.8rem; border-radius:6px; overflow:hidden; animation:rise .6s ease-out both;}
.banner h2{font-family:var(--f-display); font-weight:400; font-size:3rem; margin:.2rem 0 .3rem; line-height:1.15;}
.banner p{font-family:var(--f-body); font-style:italic; font-size:1.2rem; margin:0;}
.banner .stamp{
  display:inline-block; font-family:var(--f-type); font-size:1.5rem; letter-spacing:.3em;
  padding:.3rem .9rem .25rem 1.2rem; border:3px double currentColor; border-radius:4px;
  transform:rotate(-7deg); opacity:.88; margin-bottom:.6rem; animation:stamp .5s cubic-bezier(.2,1.6,.4,1) .15s both;
}
@keyframes stamp{from{transform:rotate(-7deg) scale(2.2); opacity:0}to{transform:rotate(-7deg) scale(1); opacity:.88}}
.banner.victory{
  background:radial-gradient(ellipse at 50% 0%, rgba(255,240,190,.7), transparent 60%), linear-gradient(180deg,var(--parchment),var(--parchment-2));
  color:var(--ink-brown); box-shadow:0 0 0 1px var(--brass), 0 0 40px rgba(232,169,72,.35), 0 16px 40px rgba(0,0,0,.55);
}
.banner.victory .stamp{color:#2f6b45;}
.banner.victory h2{color:#4a2a12;}
.banner.defeat{
  background:radial-gradient(ellipse at 50% 120%, rgba(155,44,31,.35), transparent 65%), linear-gradient(180deg,#1d120c,#0e0806);
  color:var(--muted); box-shadow:0 0 0 1px rgba(155,44,31,.6), 0 16px 40px rgba(0,0,0,.7);
}
.banner.defeat .stamp{color:var(--wax-hi);}
.banner.defeat h2{color:var(--parchment);}

/* ───────────────────────── Lights out (defeat) ─────────────────────────
   Base styles = the final dark state. Keyframes only run under .play,
   so reruns and reduced-motion users get the settled scene instantly. */
.lo-overlay{position:fixed; inset:0; z-index:100; pointer-events:none;}
.lo-dark{position:absolute; inset:0;
  background:radial-gradient(ellipse 50% 40% at 50% 42%, rgba(18,9,5,.9), rgba(3,2,1,.975) 70%);}
.lo-stage{position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:1.4rem; padding:0 16px 16vh;}

.lo-candle{position:relative; width:140px; height:230px;}
.lo-dish{position:absolute; bottom:0; left:50%; width:110px; height:20px; margin-left:-55px; border-radius:50%;
  background:radial-gradient(ellipse at 50% 30%, #f0d58a, #9c7630 55%, #3e2b0d); box-shadow:0 6px 14px rgba(0,0,0,.6);
  filter:brightness(.16);}
.lo-wax{position:absolute; bottom:12px; left:50%; width:44px; height:96px; margin-left:-22px;
  border-radius:10px 14px 4px 4px / 8px 12px 4px 4px;
  background:linear-gradient(90deg, #cdb88f, #f7ecd2 35%, #fff7e4 50%, #e5d3ad 75%, #b09a6c);
  filter:brightness(.16);}
.lo-wax::before{content:""; position:absolute; top:4px; left:6px; width:9px; height:30px; border-radius:0 0 6px 6px;
  background:linear-gradient(90deg,#efe0bd,#fff7e4);}
.lo-wick{position:absolute; bottom:106px; left:50%; width:3px; height:14px; margin-left:-1.5px; border-radius:2px;
  background:linear-gradient(180deg,#1a0f08,#3a2414);}
.lo-wick::after{content:""; position:absolute; top:-2px; left:-1px; width:5px; height:5px; border-radius:50%;
  background:#ff7a2a; box-shadow:0 0 6px 2px rgba(255,110,40,.8); opacity:0;} /* ember on the wick */
.lo-flame{position:absolute; bottom:116px; left:calc(50% - 12px); width:24px; height:50px; transform-origin:50% 90%;
  border-radius:50% 50% 50% 50% / 62% 62% 38% 38%;
  background:radial-gradient(ellipse at 50% 78%, #ffffff 0 12%, #fff1b8 24%, #ffbf47 48%, rgba(255,110,20,.55) 66%, transparent 74%);
  box-shadow:0 0 30px 10px rgba(255,170,60,.45);
  opacity:0; transform:scale(0);}
.lo-halo{position:absolute; left:50%; bottom:60px; width:520px; height:520px; margin-left:-260px; border-radius:50%;
  background:radial-gradient(circle, rgba(255,190,90,.35), rgba(232,169,72,.12) 35%, transparent 65%);
  opacity:0;}
.lo-smoke{position:absolute; left:50%; bottom:118px; width:80px; height:220px; margin-left:-40px; opacity:0; overflow:visible;}
.lo-smoke path{stroke:rgba(205,195,175,.55); stroke-width:3; stroke-linecap:round; stroke-dasharray:420; stroke-dashoffset:0; filter:blur(2.5px);}
.lo-smoke .w2{stroke:rgba(205,195,175,.3); stroke-width:5;}

.lo-msg{text-align:center; max-width:min(760px, 92vw); color:var(--muted);}
.lo-stamp{display:inline-block; font-family:var(--f-type); font-size:1.3rem; letter-spacing:.32em; color:var(--wax-hi);
  padding:.25rem .8rem .2rem 1.1rem; border:3px double currentColor; border-radius:4px; transform:rotate(-6deg); opacity:.8;}
.lo-msg h2{font-family:var(--f-display); font-weight:400; font-size:clamp(1.7rem,6vw,3.4rem); line-height:1.15; white-space:nowrap; margin:.9rem 0 .4rem;
  color:#e9d9b8; text-shadow:0 0 18px rgba(255,140,60,.35), 0 0 2px rgba(255,180,100,.4);}
.lo-msg p{font-family:var(--f-body); font-style:italic; font-size:1.2rem; margin:0; color:#a8936c;}

/* relight button floats above the dark */
.stApp .st-key-relight_zone{
  position:fixed; left:50%; bottom:13vh; transform:translateX(-50%); width:min(300px, 80vw); z-index:110;
  display:flex; flex-direction:column; align-items:center;
}
.stApp .st-key-relight_zone > div,
.stApp .st-key-relight_zone [data-testid="stElementContainer"],
.stApp .st-key-relight_zone .stButton{width:100%; display:flex; justify-content:center;}
.st-key-relight_zone .stButton > button{
  background:linear-gradient(180deg,#3a2216,#1e110a); color:var(--brass-hi); border:1px solid var(--brass-lo);
  box-shadow:0 0 0 1px rgba(201,162,74,.15), 0 0 24px rgba(232,169,72,.18), 0 8px 20px rgba(0,0,0,.7);}
.st-key-relight_zone .stButton > button:hover{color:#fff3d1; box-shadow:0 0 0 1px var(--brass), 0 0 34px rgba(255,170,70,.45), 0 8px 20px rgba(0,0,0,.7);}

/* the rest of the room goes dark too */
.stApp:has(.lo-overlay) [data-testid="stMainBlockContainer"],
.stApp:has(.lo-overlay) [data-testid="stMain"] .block-container{z-index:auto;}
.stApp:has(.lo-overlay) [data-testid="stBottom"]{z-index:0; pointer-events:none;}
.stApp:has(.lo-overlay) [data-testid="stSidebar"],
.stApp:has(.lo-overlay) [data-testid="stBottom"],
.stApp:has(.lo-overlay) [data-testid="stHeader"]{filter:brightness(.22) saturate(.5);}
.stApp:has(.lo-overlay)::before{opacity:0; animation:none;}

/* ── the sequence ── */
.lo-overlay.play .lo-dark{animation:lo-dark 2.9s ease-in both;}
.lo-overlay.play .lo-flame{animation:lo-flame 2.5s ease-in both;}
.lo-overlay.play .lo-halo{animation:lo-halo 2.5s ease-in both;}
.lo-overlay.play .lo-wax, .lo-overlay.play .lo-dish{animation:lo-lit 2.6s ease-in both;}
.lo-overlay.play .lo-wick::after{animation:lo-ember 2.4s ease-out 2.3s both;}
.lo-overlay.play .lo-smoke{animation:lo-smoke 3.2s ease-out 2.25s both;}
.lo-overlay.play .lo-smoke path{animation:lo-draw 3.2s ease-out 2.25s both;}
.lo-overlay.play .lo-msg{animation:lo-reveal 1.8s ease-out 3.6s both;}
.st-key-relight_zone{animation:lo-reveal 1.2s ease-out 4.6s both;}
.stApp:has(.lo-overlay.play) [data-testid="stSidebar"],
.stApp:has(.lo-overlay.play) [data-testid="stBottom"],
.stApp:has(.lo-overlay.play) [data-testid="stHeader"]{animation:lo-dim 2.9s ease-in both;}

@keyframes lo-flame{
  0%  {opacity:1; transform:scale(1) skewX(0)}
  10% {transform:scale(1.15,1.25) skewX(-6deg)}
  18% {transform:scale(.85,.8) skewX(5deg)}
  26% {opacity:.6; transform:scale(1.1,1.3) skewX(-3deg)}
  32% {opacity:1; transform:scale(.7,.6) skewX(7deg)}
  44% {transform:scale(1,1.15) skewX(-8deg)}
  55% {opacity:.8; transform:scale(.55,.5) skewX(4deg)}
  64% {opacity:1; transform:scale(.8,.9) skewX(-4deg)}
  78% {opacity:.7; transform:scale(.35,.45)}
  88% {opacity:.5; transform:scale(.18,.5)}
  100%{opacity:0; transform:scale(0,.2)}
}
@keyframes lo-halo{
  0%{opacity:1} 10%{opacity:1.2} 18%{opacity:.7} 26%{opacity:1} 32%{opacity:.5} 44%{opacity:.9}
  55%{opacity:.4} 64%{opacity:.6} 78%{opacity:.25} 100%{opacity:0}
}
@keyframes lo-lit{0%,60%{filter:brightness(1)} 78%{filter:brightness(.55)} 100%{filter:brightness(.16)}}
@keyframes lo-dark{
  0%{opacity:0} 14%{opacity:.35} 16%{opacity:.08} 28%{opacity:.5} 31%{opacity:.2}
  46%{opacity:.62} 52%{opacity:.4} 68%{opacity:.78} 86%{opacity:.95} 100%{opacity:1}
}
@keyframes lo-dim{
  0%{filter:brightness(1)} 14%{filter:brightness(.6)} 16%{filter:brightness(.92)} 28%{filter:brightness(.5)} 31%{filter:brightness(.8)}
  46%{filter:brightness(.42)} 52%{filter:brightness(.6)} 68%{filter:brightness(.32)} 100%{filter:brightness(.22) saturate(.5)}
}
@keyframes lo-ember{0%{opacity:1} 60%{opacity:.6} 100%{opacity:0}}
@keyframes lo-smoke{0%{opacity:0; transform:translateY(0)} 12%{opacity:1} 70%{opacity:.6} 100%{opacity:0; transform:translateY(-60px) scaleX(1.4)}}
@keyframes lo-draw{from{stroke-dashoffset:420} to{stroke-dashoffset:0}}
@keyframes lo-reveal{from{opacity:0; filter:blur(6px)} to{opacity:1; filter:blur(0)}}

/* ───────────────────────── Quick actions & buttons ───────────────────────── */
.stButton > button, [data-testid="stPopover"] button{
  width:100%; font-family:var(--f-ui); font-size:1.15rem; letter-spacing:.05em;
  color:var(--ink-brown); border:1px solid var(--brass-lo); border-radius:6px;
  background:linear-gradient(180deg, var(--brass-hi), var(--brass) 55%, var(--brass-lo));
  box-shadow:0 3px 0 #4a3412, 0 6px 14px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.45);
  transition:transform .12s, box-shadow .12s, filter .12s;
}
.stButton > button p, [data-testid="stPopover"] button p{font-family:var(--f-ui); font-size:1.15rem;}
.stButton > button:hover, [data-testid="stPopover"] button:hover{filter:brightness(1.08); color:var(--ink); border-color:var(--brass-hi);}
.stButton > button:active{transform:translateY(2px); box-shadow:0 1px 0 #4a3412, 0 3px 8px rgba(0,0,0,.45);}
.stButton > button:disabled{filter:grayscale(.7) brightness(.6); cursor:not-allowed;}

/* quick action tokens above the input */
.st-key-quick_actions .stButton > button{
  background:linear-gradient(180deg,#3a2418,#24150d); color:var(--parchment);
  border:1px solid rgba(201,162,74,.45); border-radius:999px; box-shadow:0 3px 10px rgba(0,0,0,.4);
  font-family:var(--f-type); font-size:.85rem; padding:.25rem .5rem; min-height:0;
}
.st-key-quick_actions .stButton > button p{font-family:var(--f-type); font-size:.85rem;}
.st-key-quick_actions .stButton > button:hover{border-color:var(--brass-hi); color:var(--brass-hi);}
.qa-label{font-family:var(--f-label); color:var(--muted); font-size:.85rem; letter-spacing:.06em; margin-bottom:.45rem;}

/* ───────────────────────── Chat input ───────────────────────── */
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"]{background:linear-gradient(180deg, transparent, rgba(10,6,5,.92) 40%);}
[data-testid="stChatInput"]{
  background:linear-gradient(180deg,#2c1a11,#1a0f0a) !important;
  border:1px solid var(--brass) !important; border-radius:10px !important;
  box-shadow:0 0 0 3px rgba(201,162,74,.12), 0 10px 26px rgba(0,0,0,.6), inset 0 1px 0 rgba(255,255,255,.05);
}
[data-testid="stChatInput"] > div{background:transparent !important; border:none !important;}
[data-testid="stChatInput"] textarea{
  font-family:var(--f-type) !important; font-size:1.02rem !important; color:var(--parchment) !important; caret-color:var(--amber);
}
[data-testid="stChatInput"] textarea::placeholder{color:#8f7a55 !important; font-style:normal;}
[data-testid="stChatInput"] button{background:var(--brass) !important; border-radius:6px !important;}
[data-testid="stChatInput"] button svg{color:var(--ink) !important; fill:var(--ink) !important;}

/* ───────────────────────── Sidebar: Investigator's Kit ───────────────────────── */
[data-testid="stSidebar"]{
  background:
    radial-gradient(ellipse at 50% -10%, rgba(232,169,72,.18), transparent 55%),
    linear-gradient(180deg, #2e1b11, #1a0f0a 70%, #120a07);
  border-right:1px solid rgba(201,162,74,.35);
  box-shadow:inset -10px 0 30px rgba(0,0,0,.45);
}
[data-testid="stSidebar"]::after{content:""; position:absolute; inset:0; pointer-events:none; background-image:""" + _NOISE + """; opacity:.14; mix-blend-mode:overlay;}
[data-testid="stSidebar"] .block-container, [data-testid="stSidebarContent"]{position:relative; z-index:1;}

.kit-head{text-align:center; margin:-.6rem 0 1rem;}
.kit-head .t{font-family:'Cinzel', Georgia, serif; font-weight:600; font-size:1.48rem; letter-spacing:.06em; color:var(--brass-hi); line-height:1.15; text-shadow:0 0 14px rgba(240,213,138,.25);}
.kit-head .s{font-family:var(--f-type); font-size:.7rem; letter-spacing:.25em; color:var(--muted); text-transform:uppercase;}
.kit-rule{height:12px; margin:.9rem 0; background:
  radial-gradient(circle, var(--brass) 2.5px, transparent 3px) center/12px 12px no-repeat,
  linear-gradient(90deg, transparent, var(--brass-lo) 20%, var(--brass-lo) 80%, transparent) center/100% 1px no-repeat;}
.kit-label{font-family:var(--f-label); font-size:1.02rem; color:var(--parchment); letter-spacing:.05em; display:flex; justify-content:space-between; align-items:baseline; margin-bottom:.35rem;}
.kit-label .v{font-family:var(--f-type); font-size:.85rem; color:var(--brass-hi);}

/* Turns meter */
.st-key-turns_ok [data-testid="stProgress"] [role="progressbar"] > div,
.st-key-turns_low [data-testid="stProgress"] [role="progressbar"] > div{
  background:rgba(0,0,0,.45) !important; height:12px !important; border-radius:999px !important;
  box-shadow:inset 0 1px 3px rgba(0,0,0,.8), 0 0 0 1px rgba(201,162,74,.35);
}
.st-key-turns_ok [data-testid="stProgress"] [role="progressbar"] > div > div{
  background:linear-gradient(90deg, #8a5a1c, var(--amber), #fff0b8) !important; border-radius:999px !important;
  box-shadow:0 0 12px rgba(232,169,72,.6);
}
.st-key-turns_low [data-testid="stProgress"] [role="progressbar"] > div > div{
  background:linear-gradient(90deg, #5e1810, var(--wax-hi), #ff8a5c) !important; border-radius:999px !important;
  animation:gutter 1.1s ease-in-out infinite;
}
@keyframes gutter{0%,100%{box-shadow:0 0 6px rgba(196,65,47,.5)}50%{box-shadow:0 0 16px rgba(255,120,80,.95)}}
.turn-warn{font-family:var(--f-body); font-style:italic; font-size:1.08rem; line-height:1.3; color:#ff9a7a; margin-top:.15rem;}
.turn-flame{display:inline-block; animation:flame 1.6s ease-in-out infinite; transform-origin:50% 90%;}
@keyframes flame{0%,100%{transform:rotate(-3deg) scaleY(1)}50%{transform:rotate(3deg) scaleY(1.08)}}

/* lock progression pips */
.locks{display:grid; grid-template-columns:repeat(4,1fr); gap:.4rem;}
.lock{text-align:center; padding:.45rem .2rem .35rem; border-radius:6px; border:1px solid rgba(201,162,74,.25);
  background:rgba(0,0,0,.25); font-size:1.05rem; color:var(--muted);}
.lock small{display:block; font-family:var(--f-label); font-size:.68rem; margin-top:.1rem; letter-spacing:.03em; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.lock.open{border-color:var(--brass); color:var(--brass-hi); background:linear-gradient(180deg,rgba(201,162,74,.18),rgba(0,0,0,.2));}
.lock.current{border-color:var(--amber); box-shadow:0 0 12px rgba(232,169,72,.35); color:var(--parchment);}

/* inventory slots (bestiary-style silhouettes) */
.inv{display:grid; grid-template-columns:repeat(3,1fr); gap:.5rem;}
.slot{aspect-ratio:1; border-radius:8px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:.3rem;
  background:linear-gradient(180deg,var(--parchment),var(--parchment-2)); color:var(--ink-brown);
  box-shadow:0 4px 10px rgba(0,0,0,.5), inset 0 0 14px rgba(120,75,25,.35); border:1px solid var(--brass-lo); cursor:help;}
.slot .ic{font-size:1.6rem; line-height:1; filter:drop-shadow(0 2px 1px rgba(0,0,0,.25));}
.slot .nm{font-family:var(--f-label); font-size:.72rem; line-height:1.05; margin-top:.3rem;}
.slot.empty{background:rgba(0,0,0,.28); border:1px dashed rgba(201,162,74,.3); box-shadow:inset 0 0 12px rgba(0,0,0,.5); cursor:default;}
.slot.empty .ic{font-family:var(--f-display); color:rgba(201,162,74,.28); font-size:1.7rem;}
.slot.new{animation:glow 1.8s ease-in-out 3;}
@keyframes glow{50%{box-shadow:0 0 0 2px var(--brass-hi), 0 0 18px rgba(240,213,138,.8)}}

/* clues notebook expander */
[data-testid="stSidebar"] [data-testid="stExpander"] details{
  background:linear-gradient(180deg,var(--parchment),var(--parchment-2)); border:1px solid var(--brass-lo); border-radius:6px;
  box-shadow:0 6px 16px rgba(0,0,0,.5);
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary{color:var(--ink-brown);}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p{font-family:var(--f-label); font-size:1.02rem; color:var(--ink-brown);}
[data-testid="stSidebar"] [data-testid="stExpander"] summary svg{color:var(--wax); fill:var(--wax);}
.notebook{
  background:
    linear-gradient(90deg, transparent 22px, rgba(155,44,31,.45) 22px, rgba(155,44,31,.45) 23px, transparent 23px),
    repeating-linear-gradient(180deg, transparent 0 27px, rgba(70,90,130,.28) 27px 28px);
  padding:2px 2px 4px 32px; margin:-.4rem -.2rem 0;
}
.notebook .entry{font-family:var(--f-hand); font-size:1.28rem; line-height:28px; color:#2a2a4a;}
.notebook .entry .no{font-family:var(--f-type); font-size:.7rem; color:var(--wax); margin-right:.3rem;}
.notebook .empty{font-family:var(--f-hand); font-size:1.2rem; line-height:28px; color:#8a7350;}

.hint-meta{font-family:var(--f-label); font-size:.82rem; color:var(--muted); text-align:left; margin:.35rem 0 0; display:flex; justify-content:flex-start; gap:.45rem; align-items:center;}
.hint-meta .pip{border-color:var(--brass);}
.hint-meta .pip.on{background:var(--brass);}

[data-testid="stSidebar"] .st-key-hint_zone [data-testid="stElementContainer"],
[data-testid="stSidebar"] .st-key-hint_zone .stButton,
[data-testid="stSidebar"] .st-key-restart_zone [data-testid="stElementContainer"],
[data-testid="stSidebar"] .st-key-restart_zone [data-testid="stPopover"],
[data-testid="stSidebar"] .st-key-restart_zone [data-testid="stPopover"] > div,
[data-testid="stSidebar"] .st-key-restart_zone [data-testid="stPopover"] > div > div{width:100%;}

.st-key-restart_zone .stButton > button, .st-key-restart_zone [data-testid="stPopover"] button{
  background:linear-gradient(180deg,#4a2b1c,#2a170e); color:var(--parchment); border-color:rgba(201,162,74,.45);
  box-shadow:0 3px 0 #120a07, 0 6px 14px rgba(0,0,0,.45);
}
.field-guide{font-family:var(--f-body); font-size:1rem; color:var(--muted); line-height:1.5; padding-bottom:.85rem;}
.field-guide code{font-family:var(--f-type); background:rgba(201,162,74,.12); color:var(--brass-hi); padding:0 .3rem; border-radius:3px;}
[data-testid="stSidebar"] .st-key-guide [data-testid="stExpander"] details{background:rgba(0,0,0,.25); border-color:rgba(201,162,74,.25); box-shadow:none;}
[data-testid="stSidebar"] .st-key-guide [data-testid="stExpander"] summary p{color:var(--muted);}

/* scrollbars */
::-webkit-scrollbar{width:10px;}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,var(--brass-lo),#4a3412); border-radius:999px; border:2px solid #140d09;}
::-webkit-scrollbar-track{background:#140d09;}

@media (max-width:640px){
  [data-testid="stChatMessage"]:has(.msg-gm){margin-right:16px;}
  .msg-gm{padding:1.5rem 1.4rem 1.2rem;}
  .msg-gm .msg-tag .turn{display:none;}
  [data-testid="stChatMessage"]:has(.msg-player){margin-left:8%;}
  .ls-emblem{display:none;}
}
@media (prefers-reduced-motion:reduce){
  *, *::before, *::after{animation:none !important; transition:none !important;}
}
</style>
"""


def _mask_icon(selector: str, name: str, size: str = "1.15em") -> str:
    """Prepend a vintage SVG icon (via CSS mask, so it takes the text colour) to a label."""
    url = icon_mask_url(name)
    return (
        f"{selector}::before{{content:''; display:inline-block; width:{size}; height:{size}; margin-right:.5em;"
        f"vertical-align:-.22em; background-color:currentColor;"
        f"-webkit-mask:{url} center/contain no-repeat; mask:{url} center/contain no-repeat;}}"
    )


ICON_CSS = "<style>" + """
/* ── vintage SVG icon system ── */
.vi{width:1em; height:1em; display:inline-block; vertical-align:-.15em; flex:none; overflow:visible;}

/* Streamlit's emoji avatar slot is replaced by medallions drawn inside the bubbles */
[data-testid="stChatMessage"] [data-testid^="stChatMessageAvatar"]{display:none !important;}

/* player: typed slip + brass medallion with an engraved magnifier */
[data-testid="stChatMessage"]:has(.msg-player){flex-direction:row;}
.msg-player{display:flex; align-items:center; justify-content:flex-end; gap:.85rem;}
.msg-player .p-text{min-width:0;}
.p-token, .msg-gm .seal{
  flex:none; display:grid; place-items:center; border-radius:50%;
}
.p-token{
  width:2.5rem; height:2.5rem; color:#3b2414;
  background:radial-gradient(circle at 35% 30%, #fff0bf, var(--brass-hi) 25%, var(--brass) 60%, var(--brass-lo));
  box-shadow:0 3px 8px rgba(0,0,0,.55), inset 0 0 0 2px rgba(74,52,18,.55), inset 0 0 0 4px rgba(255,240,190,.35), inset 0 -3px 5px rgba(0,0,0,.3);
}
.p-token .vi{width:1.45rem; height:1.45rem;}

/* GM wax seal with an engraved candle pressed into it */
.msg-gm .seal{color:#f6d9b0; font-size:inherit;}
.msg-gm .seal .vi{width:1.5rem; height:1.5rem; filter:drop-shadow(0 1px 0 rgba(0,0,0,.45));}

/* header */
.ls-emblem{color:#f6d9b0;}
.ls-emblem .vi{width:34px; height:34px; filter:drop-shadow(0 1px 0 rgba(0,0,0,.5));}
.ls-tab .ic{display:inline-flex;}
.ls-tab .ic .vi{width:1.05em; height:1.05em;}
.ls-tab.locked .ic{color:var(--muted);}
.ls-tab.current .ic{color:var(--wax);}

/* inside the scroll */
.hint-card .tier .vi{width:1.25em; height:1.25em;}
.unlock{display:inline-flex; align-items:center; gap:.35rem;}
.unlock .vi{width:1.05em; height:1.05em; color:var(--brass-hi);}

/* sidebar */
.kit-label > span:first-child{display:inline-flex; align-items:center; gap:.45rem;}
.kit-label .vi{width:1.15em; height:1.15em; color:var(--brass);}
.turn-flame{display:inline-flex;}
.turn-flame .vi{color:var(--amber); width:1.25em; height:1.25em;}
.st-key-turns_low .turn-flame .vi{color:var(--wax-hi);}
.lock{display:flex; flex-direction:column; align-items:center;}
.lock .vi{width:1.45rem; height:1.45rem;}
.slot .ic .vi{width:2.5rem; height:2.5rem; color:var(--ink-brown); stroke-width:1.4;
  filter:drop-shadow(0 1px 0 rgba(255,248,225,.7));}  /* debossed into the parchment */
.slot.new .ic .vi{color:#6b2a14;}
""" + "\n".join([
    _mask_icon('.st-key-hint_zone .stButton > button p', "envelope", "1.3em"),
    _mask_icon('.st-key-restart_zone [data-testid="stPopover"] button p', "hourglass"),
    _mask_icon('.st-key-relight_zone .stButton > button p', "match", "1.3em"),
    _mask_icon('.st-key-replay_zone .stButton > button p', "key", "1.3em"),
    _mask_icon('.st-key-clues_box [data-testid="stExpander"] summary p', "scroll", "1.25em"),
    _mask_icon('.st-key-guide [data-testid="stExpander"] summary p', "compass", "1.15em"),
]) + """
.st-key-clues_box [data-testid="stExpander"] summary p::before{color:var(--wax);}

/* ── Clues Found: leather evidence folder with paper-clipped cards ── */
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] details{
  background:
    linear-gradient(135deg, var(--brass) 0 10px, transparent 10px) top left / 22px 22px no-repeat,
    linear-gradient(225deg, var(--brass) 0 10px, transparent 10px) top right / 22px 22px no-repeat,
    linear-gradient(45deg, var(--brass) 0 10px, transparent 10px) bottom left / 22px 22px no-repeat,
    linear-gradient(315deg, var(--brass) 0 10px, transparent 10px) bottom right / 22px 22px no-repeat,
    repeating-linear-gradient(115deg, rgba(255,255,255,.015) 0 2px, transparent 2px 6px),
    linear-gradient(160deg, #3d2417, #24140c 60%, #1b0f09);
  border:1px solid var(--brass-lo); border-radius:6px;
  box-shadow:0 8px 20px rgba(0,0,0,.6), inset 0 0 0 4px rgba(0,0,0,.25), inset 0 0 0 5px rgba(201,162,74,.22);
}
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] summary{padding-top:.7rem; padding-bottom:.7rem;}
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] summary p{color:var(--parchment); letter-spacing:.04em;}
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] summary p::before{color:var(--brass-hi);}
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] summary svg{color:var(--brass); fill:var(--brass);}
[data-testid="stSidebar"] .st-key-clues_box [data-testid="stExpander"] summary:hover p{color:var(--brass-hi);}

.casefile{padding:0 .1rem 1.1rem;}
.case-sub{display:flex; justify-content:space-between; font-family:var(--f-type); font-size:.62rem; letter-spacing:.16em;
  text-transform:uppercase; color:var(--muted); border-bottom:1px dashed rgba(201,162,74,.3); padding-bottom:.4rem; margin:-.3rem 0 .2rem;}

.clue{
  position:relative; margin:1.05rem .15rem 0; padding:.7rem .8rem .5rem;
  color:var(--ink-brown); border-radius:2px; transform:rotate(var(--tilt, 0deg));
  background:
    radial-gradient(ellipse 60px 40px at 85% 85%, rgba(140,90,35,.16), transparent 70%),
    repeating-linear-gradient(3deg, rgba(120,75,25,.05) 0 1px, transparent 1px 5px),
    linear-gradient(180deg, #f2e2b8, #e6cf9d);
  box-shadow:0 5px 12px rgba(0,0,0,.5), inset 0 0 22px rgba(120,75,25,.28);
  transition:transform .2s ease;
}
.clue:hover{transform:rotate(0deg) scale(1.02);}
.clue .clip{position:absolute; top:-13px; left:12px; color:#cfc6b4; transform:rotate(-8deg);
  filter:drop-shadow(0 1px 1px rgba(0,0,0,.55));}
.clue .clip .vi{width:20px; height:36px; stroke-width:2;}
.clue-head{display:flex; align-items:center; gap:.4rem; padding-left:20px;
  font-family:var(--f-type); font-size:.64rem; letter-spacing:.14em; text-transform:uppercase; color:#7a5530;}
.clue-head .kind{margin-left:auto; display:inline-flex; align-items:center; gap:.25rem; color:var(--wax);
  border:1.5px solid currentColor; border-radius:2px; padding:.1rem .35rem .05rem; transform:rotate(-3deg); opacity:.85;}
.clue-head .kind .vi{width:1.15em; height:1.15em;}
.clue-title{font-family:var(--f-label); font-size:1.02rem; color:var(--ink-brown); margin:.35rem 0 .05rem; letter-spacing:.02em;}
.clue-text{font-family:var(--f-hand); font-size:1.28rem; line-height:1.18; color:#26264a;}
.circled{display:inline-block; padding:0 .2em; margin:0 .05em; line-height:1.05; color:var(--wax);
  border:1.6px solid rgba(155,44,31,.8); border-radius:52% 46% 55% 44% / 58% 50% 48% 52%; transform:rotate(-5deg);}
.clue-foot{display:flex; justify-content:space-between; gap:.5rem; margin-top:.45rem; padding-top:.3rem;
  border-top:1px dashed rgba(90,50,20,.35); font-family:var(--f-label); font-size:.74rem; color:#8a6a45;}
.clue .new-seal{
  position:absolute; top:-9px; right:-7px; width:30px; height:30px; border-radius:50%; display:grid; place-items:center;
  font-family:var(--f-type); font-size:.52rem; letter-spacing:.06em; color:#f6d9b0; transform:rotate(14deg);
  background:radial-gradient(circle at 35% 30%, var(--wax-hi), var(--wax) 55%, #5e1810);
  box-shadow:0 2px 5px rgba(0,0,0,.5), inset 0 0 0 2px rgba(94,24,16,.55);}
.clue.new{animation:clue-in .6s cubic-bezier(.2,1.3,.4,1) both, clue-glow 1.8s ease-in-out .6s 2;}
@keyframes clue-in{from{opacity:0; transform:translateY(-10px) rotate(-6deg)}to{opacity:1; transform:rotate(var(--tilt,0deg))}}
@keyframes clue-glow{50%{box-shadow:0 5px 12px rgba(0,0,0,.5), 0 0 0 2px rgba(240,213,138,.8), 0 0 18px rgba(240,213,138,.55), inset 0 0 22px rgba(120,75,25,.28)}}
.clue.new .clue-head{padding-right:18px;}
.clue.locked{transform:none; display:flex; align-items:center; gap:.5rem; justify-content:center; padding:.6rem;
  background:rgba(0,0,0,.25); border:1px dashed rgba(201,162,74,.3); box-shadow:inset 0 0 12px rgba(0,0,0,.45);
  font-family:var(--f-hand); font-size:1.15rem; color:rgba(185,166,126,.65);}
.clue.locked .vi{width:1.1rem; height:1.1rem; color:rgba(201,162,74,.45);}
.clue.locked:hover{transform:none;}

/* ───────────────────────── Ambient dust motes & urgency mode ───────────────────────── */
.er-motes{position:fixed; inset:0; pointer-events:none; z-index:0; overflow:hidden;}
.er-mote{
  position:absolute; bottom:-12px; width:var(--sz, 4px); height:var(--sz, 4px); border-radius:50%;
  left:var(--x, 50%);
  background:radial-gradient(circle, rgba(255,236,179,.9), rgba(232,169,72,.35) 60%, transparent 100%);
  box-shadow:0 0 8px rgba(240,213,138,.45);
  opacity:0;
  animation:er-float var(--dur, 14s) linear var(--del, 0s) infinite;
}
@keyframes er-float{
  0%  {transform:translate3d(0, 0, 0) scale(.7); opacity:0;}
  15% {opacity:var(--op, .45);}
  50% {transform:translate3d(var(--drift, 28px), -48vh, 0) scale(1.05); opacity:var(--op, .5);}
  85% {opacity:var(--op, .3);}
  100%{transform:translate3d(calc(var(--drift, 28px) * -0.6), -105vh, 0) scale(.6); opacity:0;}
}

/* Low-turn urgency: guttering candle vignette & rising embers */
.er-urgency-vignette{
  position:fixed; inset:0; pointer-events:none; z-index:2;
  background:radial-gradient(ellipse at 50% 50%, transparent 52%, rgba(155,44,31,.28) 88%, rgba(94,24,16,.52) 100%);
  animation:er-heartbeat 2.1s ease-in-out infinite;
}
@keyframes er-heartbeat{
  0%,100%{opacity:.45;}
  35%{opacity:.88;}
  60%{opacity:.55;}
}
.stApp:has(.er-urgency-vignette)::before{
  animation:flicker 2.2s ease-in-out infinite;
  background:linear-gradient(115deg, transparent 35%, rgba(255,130,60,.11) 48%, rgba(255,95,40,.04) 58%, transparent 66%);
}
.stApp:has(.er-urgency-vignette) .er-mote{
  background:radial-gradient(circle, #ffd599, #ff7a2a 55%, transparent 100%);
  box-shadow:0 0 10px rgba(255,110,40,.75);
  animation-duration:calc(var(--dur, 14s) * 0.55);
}

/* ───────────────────────── Situation-specific animations ───────────────────────── */
.sit-fx{position:fixed; inset:0; pointer-events:none; z-index:90; overflow:hidden;}

/* Puzzle solved: golden radial burst + unlatching brass badge */
.sit-fx.sit-solved .sit-flash{
  position:absolute; inset:0;
  background:radial-gradient(circle at 50% 24%, rgba(255,232,160,.36), rgba(232,169,72,.12) 42%, transparent 72%);
  animation:sit-flash 1.9s ease-out forwards;
}
.sit-toast{
  position:absolute; top:4.5rem; left:50%; transform:translateX(-50%);
  display:inline-flex; align-items:center; gap:.65rem;
  padding:.55rem 1.2rem; border-radius:999px;
  font-family:var(--f-label); font-size:1.02rem; letter-spacing:.08em;
  box-shadow:0 10px 28px rgba(0,0,0,.65);
  animation:sit-toast 2.6s cubic-bezier(.2,.9,.3,1) forwards;
}
.sit-fx.sit-solved .sit-toast{
  color:var(--ink-brown);
  background:linear-gradient(180deg, #fff3cf, var(--brass-hi) 45%, var(--brass));
  border:1px solid #fff3d1;
  box-shadow:0 0 28px rgba(240,213,138,.65), 0 10px 26px rgba(0,0,0,.6);
}
.sit-fx.sit-solved .sit-toast .vi{width:1.25rem; height:1.25rem; color:#5a2f0c; animation:sit-pop .65s ease-out;}

/* Wrong attempt: crimson edge flash + lock rattle + screen tremor */
.sit-fx.sit-wrong .sit-flash{
  position:absolute; inset:0;
  background:radial-gradient(ellipse at 50% 50%, transparent 45%, rgba(196,65,47,.32) 85%, rgba(120,20,12,.55) 100%);
  animation:sit-flash 1.1s ease-out forwards;
}
.sit-fx.sit-wrong .sit-toast{
  color:#ffded4;
  background:linear-gradient(180deg, #6e1e14, #3d100a);
  border:1px solid rgba(255,138,115,.55);
  animation:sit-toast-shake 2.1s ease-out forwards;
}
.stApp:has(.sit-fx.sit-wrong) [data-testid="stMain"] .block-container{
  animation:er-shake .48s cubic-bezier(.36,.07,.19,.97) both;
}

/* Hint: mystic lantern mist shimmer */
.sit-fx.sit-hint .sit-flash{
  position:absolute; inset:0;
  background:radial-gradient(circle at 50% 30%, rgba(240,213,138,.22), rgba(75,95,140,.14) 48%, transparent 75%);
  animation:sit-flash 2.2s ease-out forwards;
}
.sit-fx.sit-hint .sit-toast{
  color:var(--brass-hi);
  background:linear-gradient(180deg, #2a2136, #181322);
  border:1px solid rgba(201,162,74,.65);
}

/* Explore: subtle candlelight sweep */
.sit-fx.sit-explore .sit-flash{
  position:absolute; inset:0;
  background:linear-gradient(110deg, transparent 25%, rgba(240,213,138,.09) 48%, transparent 72%);
  animation:er-sweep 1.4s ease-out forwards;
}

/* Victory: moonlight & dawn streaming through the opened door */
.win-fx{position:fixed; inset:0; pointer-events:none; z-index:85; overflow:hidden;}
.win-fx .win-beam{
  position:absolute; inset:-10% 15%;
  background:linear-gradient(180deg, rgba(215,235,255,.32) 0%, rgba(255,240,195,.22) 45%, transparent 90%);
  filter:blur(12px);
  animation:win-beam 3.6s ease-out forwards;
}
.win-fx.settled .win-beam{opacity:.22; animation:none;}

@keyframes sit-flash{
  0%{opacity:0;}
  20%{opacity:1;}
  100%{opacity:0;}
}
@keyframes er-sweep{
  0%{opacity:0; transform:translateX(-25%);}
  35%{opacity:1;}
  100%{opacity:0; transform:translateX(25%);}
}
@keyframes sit-toast{
  0%{opacity:0; transform:translate(-50%, -14px) scale(.92);}
  15%{opacity:1; transform:translate(-50%, 0) scale(1);}
  78%{opacity:1; transform:translate(-50%, 0) scale(1);}
  100%{opacity:0; transform:translate(-50%, -8px) scale(.97);}
}
@keyframes sit-toast-shake{
  0%{opacity:0; transform:translate(-50%, -10px);}
  12%{opacity:1; transform:translate(calc(-50% - 7px), 0);}
  22%{transform:translate(calc(-50% + 7px), 0);}
  32%{transform:translate(calc(-50% - 5px), 0);}
  42%{transform:translate(calc(-50% + 4px), 0);}
  52%{transform:translate(-50%, 0);}
  80%{opacity:1; transform:translate(-50%, 0);}
  100%{opacity:0; transform:translate(-50%, -8px);}
}
@keyframes sit-pop{
  0%{transform:scale(.5) rotate(-18deg);}
  60%{transform:scale(1.25) rotate(8deg);}
  100%{transform:scale(1) rotate(0);}
}
@keyframes er-shake{
  10%, 90%{transform:translate3d(-2px, 0, 0);}
  20%, 80%{transform:translate3d(4px, 0, 0);}
  30%, 50%, 70%{transform:translate3d(-5px, 0, 0);}
  40%, 60%{transform:translate3d(5px, 0, 0);}
}
@keyframes win-beam{
  0%{opacity:0; transform:scaleX(.2);}
  25%{opacity:1; transform:scaleX(1.05);}
  100%{opacity:.22; transform:scaleX(1);}
}

/* ───────────────────────── Audio status pill in sidebar ───────────────────────── */
.audio-pill{
  display:flex; align-items:center; justify-content:space-between; gap:.5rem;
  padding:.42rem .65rem; margin-bottom:.45rem; border-radius:6px;
  background:rgba(0,0,0,.28); border:1px solid rgba(201,162,74,.28);
  font-family:var(--f-type); font-size:.7rem; letter-spacing:.06em; color:var(--muted);
}
.audio-pill.on{color:var(--brass-hi); border-color:rgba(201,162,74,.5);}
.eq-bars{display:inline-flex; align-items:flex-end; gap:2px; height:12px;}
.eq-bars span{width:2.5px; background:var(--brass); border-radius:2px; height:4px;}
.audio-pill.on .eq-bars span{animation:eq .9s ease-in-out infinite alternate;}
.audio-pill.on .eq-bars span:nth-child(2){animation-delay:.25s;}
.audio-pill.on .eq-bars span:nth-child(3){animation-delay:.5s;}
@keyframes eq{from{height:3px;}to{height:12px;}}
</style>"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(ICON_CSS, unsafe_allow_html=True)
