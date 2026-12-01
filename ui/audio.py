"""Persistent online background music, study ambience, and situation-aware SFX.

Uses verified public-domain / Google Actions Sound Library URLs attached to
`window.parent.document` so music continues seamlessly across Streamlit reruns,
with a lightweight Web Audio API fallback for offline/autoplay-restricted cases.
"""

import json
import streamlit.components.v1 as components

# Verified online audio references (HTTPS, direct OGG streams)
BGM_URL = "https://upload.wikimedia.org/wikipedia/commons/e/eb/Beethoven_Moonlight_1st_movement.ogg"
AMBIENCE_URL = "https://actions.google.com/sounds/v1/ambiences/fire.ogg"

SFX_URLS = {
    "start": "https://actions.google.com/sounds/v1/doors/creaking_wooden_door.ogg",
    "explore": "https://actions.google.com/sounds/v1/doors/creaking_wooden_door.ogg",
    "puzzle_solved": "https://actions.google.com/sounds/v1/doors/deadbolt_lock.ogg",
    "wrong_attempt": "https://actions.google.com/sounds/v1/doors/locked_doorknob_jiggle.ogg",
    "hint": "https://actions.google.com/sounds/v1/alarms/mechanical_clock_ring.ogg",
    "low_turns": "https://actions.google.com/sounds/v1/alarms/winding_alarm_clock.ogg",
    "game_won": "https://actions.google.com/sounds/v1/doors/wood_door_open.ogg",
}


def render_audio_engine(
    *,
    music_on: bool,
    ambience_on: bool,
    sfx_on: bool,
    volume: float,
    event: str | None,
    event_nonce: int,
    low_turns: bool,
    status: str,
) -> None:
    """Mount/update persistent audio players in the parent document and fire one-shot SFX."""
    cfg = {
        "bgmUrl": BGM_URL,
        "ambUrl": AMBIENCE_URL,
        "sfxUrls": SFX_URLS,
        "musicOn": bool(music_on),
        "ambienceOn": bool(ambience_on),
        "sfxOn": bool(sfx_on),
        "volume": max(0.0, min(1.0, float(volume))),
        "event": event,
        "nonce": int(event_nonce),
        "lowTurns": bool(low_turns),
        "status": status,
    }
    cfg_json = json.dumps(cfg)

    html = f"""
    <script>
    (function() {{
      const cfg = {cfg_json};
      let hostWin = window;
      let hostDoc = document;
      try {{
        if (window.parent && window.parent.document) {{
          hostWin = window.parent;
          hostDoc = window.parent.document;
        }}
      }} catch (e) {{}}

      function ensureAudio(id, src, loop) {{
        let el = hostDoc.getElementById(id);
        if (!el) {{
          el = hostDoc.createElement("audio");
          el.id = id;
          el.preload = "auto";
          el.crossOrigin = "anonymous";
          el.style.display = "none";
          if (src) el.src = src;
          el.loop = !!loop;
          hostDoc.body.appendChild(el);
        }} else {{
          el.loop = !!loop;
          if (src && el.getAttribute("data-src") !== src) {{
            el.src = src;
            el.setAttribute("data-src", src);
          }}
        }}
        return el;
      }}

      const bgm = ensureAudio("er-bgm-audio", cfg.bgmUrl, true);
      const amb = ensureAudio("er-amb-audio", cfg.ambUrl, true);
      const sfx = ensureAudio("er-sfx-audio", "", false);

      // Situation-aware volume & mood
      let bgmTarget = cfg.volume * 0.42;
      let ambTarget = cfg.volume * 0.30;
      if (cfg.status === "lost") {{
        bgmTarget = cfg.volume * 0.10;
        ambTarget = 0.0;
      }} else if (cfg.lowTurns && cfg.status === "playing") {{
        bgmTarget = cfg.volume * 0.50;
        ambTarget = cfg.volume * 0.38;
      }}
      bgm.volume = Math.max(0, Math.min(1, bgmTarget));
      amb.volume = Math.max(0, Math.min(1, ambTarget));

      function syncContinuous() {{
        if (cfg.musicOn && cfg.status !== "lost") {{
          if (bgm.paused) bgm.play().catch(() => bindUnlock());
        }} else {{
          if (!bgm.paused) bgm.pause();
        }}

        if (cfg.ambienceOn && cfg.status !== "lost") {{
          if (amb.paused) amb.play().catch(() => bindUnlock());
        }} else {{
          if (!amb.paused) amb.pause();
        }}
      }}

      function bindUnlock() {{
        if (hostWin.__erAudioUnlockBound) return;
        hostWin.__erAudioUnlockBound = true;
        const unlock = () => {{
          hostWin.__erAudioUnlockBound = false;
          hostDoc.removeEventListener("pointerdown", unlock, true);
          hostDoc.removeEventListener("keydown", unlock, true);
          syncContinuous();
        }};
        hostDoc.addEventListener("pointerdown", unlock, {{ once: true, capture: true }});
        hostDoc.addEventListener("keydown", unlock, {{ once: true, capture: true }});
      }}

      // Web Audio API synthesizer for atmospheric accents & fallback
      function synthAccent(kind, vol) {{
        try {{
          const AudioCtx = hostWin.AudioContext || hostWin.webkitAudioContext;
          if (!AudioCtx) return;
          const ctx = hostWin.__erAudioCtx || (hostWin.__erAudioCtx = new AudioCtx());
          if (ctx.state === "suspended") ctx.resume().catch(() => {{}});
          const now = ctx.currentTime;
          const master = ctx.createGain();
          master.gain.value = Math.max(0.05, Math.min(0.6, vol * 0.5));
          master.connect(ctx.destination);

          if (kind === "puzzle_solved" || kind === "game_won") {{
            const notes = kind === "game_won" ? [261.63, 329.63, 392.0, 523.25] : [329.63, 440.0, 554.37];
            notes.forEach((freq, idx) => {{
              const osc = ctx.createOscillator();
              const g = ctx.createGain();
              osc.type = "triangle";
              osc.frequency.setValueAtTime(freq, now + idx * 0.11);
              g.gain.setValueAtTime(0.001, now + idx * 0.11);
              g.gain.exponentialRampToValueAtTime(0.28, now + idx * 0.11 + 0.03);
              g.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.11 + 0.85);
              osc.connect(g);
              g.connect(master);
              osc.start(now + idx * 0.11);
              osc.stop(now + idx * 0.11 + 0.9);
            }});
          }} else if (kind === "wrong_attempt") {{
            const osc = ctx.createOscillator();
            const g = ctx.createGain();
            osc.type = "sawtooth";
            osc.frequency.setValueAtTime(135, now);
            osc.frequency.linearRampToValueAtTime(92, now + 0.25);
            g.gain.setValueAtTime(0.22, now);
            g.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
            osc.connect(g);
            g.connect(master);
            osc.start(now);
            osc.stop(now + 0.35);
          }} else if (kind === "hint") {{
            const osc = ctx.createOscillator();
            const g = ctx.createGain();
            osc.type = "sine";
            osc.frequency.setValueAtTime(587.33, now);
            osc.frequency.exponentialRampToValueAtTime(880, now + 0.35);
            g.gain.setValueAtTime(0.18, now);
            g.gain.exponentialRampToValueAtTime(0.001, now + 0.65);
            osc.connect(g);
            g.connect(master);
            osc.start(now);
            osc.stop(now + 0.7);
          }} else if (kind === "game_lost") {{
            // Candle snuff breath (filtered noise) + deep ominous toll
            const bufSize = ctx.sampleRate * 0.6;
            const buf = ctx.createBuffer(1, bufSize, ctx.sampleRate);
            const data = buf.getChannelData(0);
            for (let i = 0; i < bufSize; i++) data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (ctx.sampleRate * 0.15));
            const noise = ctx.createBufferSource();
            noise.buffer = buf;
            const filter = ctx.createBiquadFilter();
            filter.type = "bandpass";
            filter.frequency.setValueAtTime(900, now);
            filter.frequency.exponentialRampToValueAtTime(220, now + 0.55);
            const ng = ctx.createGain();
            ng.gain.setValueAtTime(0.45, now);
            ng.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
            noise.connect(filter);
            filter.connect(ng);
            ng.connect(master);
            noise.start(now);

            const bell = ctx.createOscillator();
            const bg = ctx.createGain();
            bell.type = "sine";
            bell.frequency.setValueAtTime(110, now + 0.15);
            bg.gain.setValueAtTime(0.35, now + 0.15);
            bg.gain.exponentialRampToValueAtTime(0.001, now + 2.4);
            bell.connect(bg);
            bg.connect(master);
            bell.start(now + 0.15);
            bell.stop(now + 2.5);
          }}
        }} catch (e) {{}}
      }}

      syncContinuous();

      // One-shot situation SFX
      if (cfg.sfxOn && cfg.event && cfg.nonce > (hostWin.__erLastSfxNonce || 0)) {{
        hostWin.__erLastSfxNonce = cfg.nonce;
        const url = cfg.sfxUrls[cfg.event];
        if (cfg.event === "game_lost") {{
          synthAccent("game_lost", cfg.volume);
        }} else if (url) {{
          sfx.pause();
          sfx.src = url;
          sfx.currentTime = 0;
          sfx.volume = Math.max(0, Math.min(1, cfg.event === "explore" ? cfg.volume * 0.35 : cfg.volume * 0.75));
          sfx.play().catch(() => synthAccent(cfg.event, cfg.volume));
          if (cfg.event === "puzzle_solved" || cfg.event === "game_won") {{
            setTimeout(() => synthAccent(cfg.event, cfg.volume * 0.7), 180);
          }}
        }} else {{
          synthAccent(cfg.event, cfg.volume);
        }}
      }}
    }})();
    </script>
    """
    components.html(html, height=0, width=0)
