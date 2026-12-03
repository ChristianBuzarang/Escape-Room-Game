/*
 * Escape Room – background music + sound effects + typewriter engine.
 *
 * This file is injected into the PARENT Streamlit page by ui/effects.py, so it keeps
 * working while Streamlit re-runs the Python script.
 *   MUSIC   one looping track for the whole site: static/escape_bgm.mp3 (swap in any mp3 you like).
 *   EFFECTS the room sounds (doors, drawers, locks ...) are synthesised live with the Web Audio API.
 *   TYPING  while the Game Master's message is typed out, a soft key-tap plays for as long as letters
 *           are appearing (S.key), and stops the moment the last letter lands.
 *
 * Public surface (window.__esc):
 *   run(plan)   - play one turn's sounds and typewriter the fresh Game Master message
 *   destroy()   - remove listeners/UI (used when this file changes during development)
 */
(function () {
  'use strict';

  var W = window, D = document;
  var ESC = { v: '__V__' };
  W.__esc = ESC;

  var LS_KEY = 'escape-room-sound';
  var muted = false;
  try { muted = W.localStorage.getItem(LS_KEY) === 'off'; } catch (e) {}
  var LS_SFX = 'escape-room-vol-sfx', LS_AMB = 'escape-room-vol-amb';
  function readVol(key, dflt) {
    try { var v = parseFloat(W.localStorage.getItem(key)); if (v >= 0 && v <= 1) return v; } catch (e) {}
    return dflt;
  }
  var sfxVol = readVol(LS_SFX, 1), ambVol = readVol(LS_AMB, 1);
  var LS_MUS = 'escape-room-vol-mus';
  var musVol = readVol(LS_MUS, 1);
  var reduceMotion = !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches);

  /* ───────────────────────── audio core ───────────────────────── */
  var ctx = null, master = null, ambBus = null, comp = null, outBus = null, noiseBuf = null;

  function unlock() {
    // Must be called from inside a user gesture (key press / click) to satisfy autoplay rules.
    startMusic();
    try {
      if (!ctx) {
        var AC = W.AudioContext || W.webkitAudioContext;
        if (!AC) return;
        ctx = new AC();
        comp = ctx.createDynamicsCompressor();
        comp.threshold.value = -14; comp.ratio.value = 4;
        master = ctx.createGain();
        master.gain.value = 0.9 * sfxVol;          // Effects volume
        master.connect(comp); comp.connect(ctx.destination);
        ambBus = ctx.createGain();                  // Ambience volume (room sound, tension, heartbeat)
        ambBus.gain.value = ambVol;
        ambBus.connect(comp);
        noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
        var d = noiseBuf.getChannelData(0);
        for (var i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      }
      if (ctx.state === 'suspended') {
        var p = ctx.resume();
        if (p && p.then) p.then(ambStart);
      } else {
        ambStart();
      }
    } catch (e) {}
  }

  function live() { return !muted && ctx && ctx.state === 'running'; }
  function rnd(a, b) { return a + Math.random() * (b - a); }

  function envelope(g, t, a, peak, d) {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(peak, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + a + d);
  }

  // filtered noise burst: o = {type, f, f2, q, g, a, d}
  function noise(t, o) {
    var a = o.a || 0.002, d = o.d || 0.05;
    var src = ctx.createBufferSource();
    src.buffer = noiseBuf; src.loop = true;
    var f = ctx.createBiquadFilter();
    f.type = o.type || 'bandpass';
    f.frequency.setValueAtTime(o.f || 1000, t);
    if (o.f2) f.frequency.exponentialRampToValueAtTime(o.f2, t + a + d);
    f.Q.value = o.q || 1;
    var g = ctx.createGain();
    envelope(g, t, a, o.g || 0.2, d);
    src.connect(f); f.connect(g); g.connect(outBus || master);
    src.start(t, Math.random() * 0.5);
    src.stop(t + a + d + 0.05);
  }

  // oscillator blip: o = {w, f, f2, g, a, d, lp}
  function tone(t, o) {
    var a = o.a || 0.002, d = o.d || 0.1;
    var os = ctx.createOscillator();
    os.type = o.w || 'sine';
    os.frequency.setValueAtTime(o.f, t);
    if (o.f2) os.frequency.exponentialRampToValueAtTime(o.f2, t + a + d);
    var g = ctx.createGain();
    envelope(g, t, a, o.g || 0.2, d);
    if (o.lp) {
      var lp = ctx.createBiquadFilter();
      lp.type = 'lowpass'; lp.frequency.value = o.lp;
      os.connect(lp); lp.connect(g);
    } else {
      os.connect(g);
    }
    g.connect(outBus || master);
    os.start(t);
    os.stop(t + a + d + 0.05);
  }

  /* ───────────────────────── the sounds ───────────────────────── */
  var S = {};

  S.bell = function (t, v) {
    v = v || 1;
    tone(t, { f: 2093, g: 0.07 * v, d: 1.1 });
    tone(t, { f: 3136, g: 0.04 * v, d: 0.8 });
    tone(t, { f: 4186, g: 0.02 * v, d: 0.5 });
  };

  S.unroll = function (t) {         // the Game Master's scroll rolls out onto the desk
    noise(t, { type: 'bandpass', f: 700, f2: 2400, q: 0.8, g: 0.16, a: 0.08, d: 0.5 });
    for (var i = 0; i < 6; i++) {
      noise(t + 0.05 + i * 0.08, { type: 'highpass', f: rnd(3000, 5000), q: 0.7, g: rnd(0.04, 0.08), d: 0.05 });
    }
    tone(t + 0.55, { f: 140, f2: 90, g: 0.16, d: 0.08 });            // wooden rod settles
    noise(t + 0.55, { type: 'lowpass', f: 500, g: 0.10, d: 0.08 });
  };
  S.pop = function (t) {            // a chip ("Added to kit", "Noted") pops in
    tone(t, { f: 700, f2: 1500, g: 0.07, d: 0.07 });
    tone(t + 0.05, { f: 1760, g: 0.04, d: 0.25 });
  };
  S.ding = function (t) { S.bell(t, 0.7); };

  // --- dial: decelerating ratchet clicks, then it settles (about 800 ms) ---
  S.dial = function (t) {
    [0, 0.06, 0.125, 0.197, 0.28, 0.375, 0.485, 0.61].forEach(function (x) {
      var tt = t + x;
      noise(tt, { type: 'bandpass', f: rnd(3600, 4400), q: 7, g: 0.30, d: 0.012 });
      tone(tt, { w: 'square', f: rnd(1500, 1900), g: 0.035, d: 0.01 });
      tone(tt, { f: rnd(260, 300), f2: 140, g: 0.09, d: 0.03 });
    });
    noise(t + 0.72, { type: 'bandpass', f: 1800, q: 3, g: 0.35, d: 0.03 });
    tone(t + 0.72, { f: 110, f2: 55, g: 0.30, d: 0.10 });
  };

  // --- opening a book: leather creak, cover thump, pages flutter ---
  S.book = function (t) {
    noise(t, { type: 'bandpass', f: 420, f2: 900, q: 0.8, g: 0.09, a: 0.18, d: 0.4 });
    tone(t + 0.5, { f: 75, f2: 42, g: 0.32, d: 0.16 });
    noise(t + 0.5, { type: 'lowpass', f: 380, g: 0.20, d: 0.12 });
    for (var i = 0; i < 7; i++) {
      noise(t + 0.62 + i * (0.04 + rnd(0, 0.02)), { type: 'highpass', f: rnd(2500, 4500), q: 0.7, g: rnd(0.07, 0.13), d: 0.05 });
    }
  };
  S.page = function (t) {
    noise(t, { type: 'bandpass', f: 1600, f2: 5200, q: 0.9, g: 0.12, a: 0.02, d: 0.16 });
    for (var i = 0; i < 3; i++) noise(t + 0.12 + i * 0.04, { type: 'highpass', f: rnd(3000, 5000), g: 0.07, d: 0.04 });
  };
  S.paper = function (t) {
    for (var i = 0; i < 4; i++) {
      noise(t + i * 0.07, { type: 'bandpass', f: rnd(3000, 5500), q: 0.8, g: rnd(0.05, 0.10), a: 0.01, d: rnd(0.05, 0.10) });
    }
  };
  S.rustle = function (t) {         // quiet room movement for plain "look around"
    noise(t, { type: 'bandpass', f: 1200, f2: 2600, q: 0.7, g: 0.05, a: 0.08, d: 0.25 });
    tone(t + 0.1, { f: 70, f2: 60, g: 0.04, a: 0.05, d: 0.2 });
  };

  // --- furniture & mechanisms ---
  S.drawer = function (t) {
    noise(t, { type: 'lowpass', f: 260, f2: 1000, q: 0.9, g: 0.20, a: 0.05, d: 0.5 });
    tone(t + 0.55, { f: 120, f2: 70, g: 0.25, d: 0.08 });
    noise(t + 0.55, { type: 'bandpass', f: 800, q: 1, g: 0.2, d: 0.05 });
  };
  S.frame = function (t) {          // painting swinging on its hinge
    noise(t, { type: 'bandpass', f: 700, f2: 1400, q: 1.2, g: 0.12, a: 0.05, d: 0.35 });
    tone(t, { w: 'triangle', f: 520, f2: 380, g: 0.03, a: 0.05, d: 0.3, lp: 900 });
    tone(t + 0.35, { f: 90, f2: 55, g: 0.2, d: 0.1 });
  };
  S.clock = function (t) {
    noise(t, { type: 'bandpass', f: 2200, q: 4, g: 0.25, d: 0.015 });
    tone(t, { f: 1400, f2: 1000, g: 0.08, d: 0.03 });
    noise(t + 0.45, { type: 'bandpass', f: 1500, q: 4, g: 0.22, d: 0.015 });
    tone(t + 0.45, { f: 1000, f2: 700, g: 0.08, d: 0.03 });
  };
  S.latch = function (t) {
    noise(t, { type: 'bandpass', f: 3000, q: 5, g: 0.35, d: 0.015 });
    tone(t, { w: 'square', f: 1300, g: 0.04, d: 0.015 });
    noise(t + 0.1, { type: 'bandpass', f: 1900, q: 5, g: 0.30, d: 0.02 });
    tone(t + 0.1, { w: 'square', f: 800, g: 0.04, d: 0.02 });
  };
  S.clunk = function (t) {
    tone(t, { f: 70, f2: 34, g: 0.5, d: 0.4 });
    noise(t, { type: 'lowpass', f: 260, g: 0.35, d: 0.3 });
    noise(t, { type: 'bandpass', f: 1500, q: 2, g: 0.18, d: 0.03 });
  };
  S.unlock = function (t) { S.latch(t); S.clunk(t + 0.22); };
  S.rattle = function (t) {         // wrong code: locked mechanism shakes, then a dull thud
    for (var i = 0; i < 5; i++) {
      var tt = t + rnd(0, 0.25);
      tone(tt, { w: 'triangle', f: rnd(900, 1700), f2: 600, g: 0.10, d: 0.06 });
      noise(tt, { type: 'bandpass', f: 4200, q: 6, g: 0.12, d: 0.02 });
    }
    tone(t + 0.3, { f: 95, f2: 55, g: 0.28, d: 0.12 });
    noise(t + 0.3, { type: 'lowpass', f: 300, g: 0.2, d: 0.1 });
  };
  S.slam = function (t) {           // intro: door slams, lock clicks
    tone(t, { f: 70, f2: 32, g: 0.55, d: 0.3 });
    noise(t, { type: 'lowpass', f: 400, g: 0.40, d: 0.25 });
    S.latch(t + 0.45);
  };
  S.creak = function (t) {          // heavy door opening
    noise(t, { type: 'bandpass', f: 600, f2: 1200, q: 0.9, g: 0.07, a: 0.2, d: 0.9 });
  };

  // --- rewards, hints, UI ---
  S.keys = function (t) {           // brass key jingle
    for (var i = 0; i < 5; i++) {
      tone(t + i * 0.045, { f: rnd(2200, 4200), g: 0.06, d: 0.35 });
      noise(t + i * 0.045, { type: 'bandpass', f: 6000, q: 3, g: 0.05, d: 0.03 });
    }
  };
  S.chime = function (t) {
    [880, 1318.5, 1760].forEach(function (f, i) { tone(t + i * 0.12, { f: f, g: 0.07, d: 1.1 }); });
  };
  S.stamp = function (t) {
    tone(t, { f: 100, f2: 50, g: 0.40, d: 0.14 });
    noise(t, { type: 'bandpass', f: 1200, q: 1, g: 0.25, d: 0.05 });
  };
  S.win = function (t) {
    [523.25, 659.25, 783.99, 1046.5].forEach(function (f, i) {
      tone(t + i * 0.13, { f: f, g: 0.09, d: 1.4 });
      tone(t + i * 0.13, { w: 'triangle', f: f * 2, g: 0.025, d: 1.0 });
    });
    tone(t, { f: 261.6, g: 0.05, a: 0.1, d: 2.0 });
  };
  S.snuff = function (t) {          // candle snuffed out + the dark settling in
    noise(t, { type: 'lowpass', f: 3000, f2: 300, q: 0.7, g: 0.40, a: 0.02, d: 0.55 });
    noise(t, { type: 'highpass', f: 5000, g: 0.05, a: 0.05, d: 0.4 });
    tone(t + 0.2, { f: 55, g: 0.12, a: 0.8, d: 3.5 });
    tone(t + 0.2, { f: 82.4, g: 0.06, a: 1.0, d: 3.5 });
  };
  S.click = function (t) {
    tone(t, { f: 900, f2: 600, g: 0.06, d: 0.03 });
    noise(t, { type: 'bandpass', f: 3500, q: 1.5, g: 0.10, d: 0.01 });
  };
  S.key = function (t) {            // one typewriter key-tap: a crisp click plus a small wooden tock, a little different each time
    noise(t, { type: 'bandpass', f: rnd(1800, 2800), q: 0.9, g: rnd(0.26, 0.36), a: 0.001, d: 0.018 });
    tone(t, { w: 'triangle', f: rnd(900, 1300), f2: 380, g: 0.09, a: 0.001, d: 0.022 });
    tone(t, { f: rnd(150, 190), f2: 80, g: 0.13, a: 0.001, d: 0.035 });
  };
  S.keySpace = function (t) {       // the space bar: a deeper thock
    noise(t, { type: 'lowpass', f: 900, q: 0.8, g: 0.3, a: 0.001, d: 0.04 });
    tone(t, { f: 120, f2: 65, g: 0.18, a: 0.001, d: 0.06 });
  };
  S.lamp = function (t) {           // the Dark Mode switch: a heavy two-stage toggle
    S.click(t);
    tone(t + 0.04, { f: 200, f2: 120, g: 0.10, d: 0.06 });
    noise(t + 0.04, { type: 'lowpass', f: 400, g: 0.10, d: 0.05 });
  };
  S.match = function (t) {          // "Strike a new match": scratch, then the flare
    noise(t, { type: 'bandpass', f: 3500, f2: 6500, q: 1.2, g: 0.22, a: 0.01, d: 0.22 });
    noise(t + 0.2, { type: 'lowpass', f: 2500, f2: 900, q: 0.6, g: 0.25, a: 0.03, d: 0.5 });
    noise(t + 0.2, { type: 'highpass', f: 4500, g: 0.06, a: 0.05, d: 0.4 });
  };

  // --- the room itself ---
  S.crackle = function (t) {        // tiny candle / hearth pops (also the background ambience)
    var n = 2 + Math.floor(Math.random() * 4);
    for (var i = 0; i < n; i++) {
      noise(t + i * rnd(0.01, 0.05), { type: 'highpass', f: rnd(2500, 6000), q: 0.7, g: rnd(0.03, 0.07), d: rnd(0.006, 0.02) });
    }
    if (Math.random() < 0.3) noise(t, { type: 'bandpass', f: rnd(900, 1800), q: 1.2, g: 0.06, d: 0.03 });
  };
  S.flare = function (t) {          // a candle gutters up when you look at the fire or the candles
    noise(t, { type: 'lowpass', f: 900, f2: 2600, q: 0.6, g: 0.16, a: 0.12, d: 0.5 });
    S.crackle(t + 0.1); S.crackle(t + 0.3); S.crackle(t + 0.55);
  };
  S.wind = function (t) {           // a draught through the window
    noise(t, { type: 'bandpass', f: 500, f2: 900, q: 0.8, g: 0.09, a: 0.5, d: 1.1 });
    tone(t, { f: 310, f2: 380, g: 0.015, a: 0.6, d: 1.0 });
  };
  S.floor = function (t) {          // a floorboard creaks under your feet
    noise(t, { type: 'bandpass', f: 300, f2: 180, q: 1.2, g: 0.08, a: 0.03, d: 0.3 });
    tone(t + 0.42, { f: 80, f2: 55, g: 0.12, d: 0.08 });
  };

  // --- the captain's cabin (theme "ship") ---
  S.hull = function (t) {           // the ship's timbers groan
    noise(t, { type: 'bandpass', f: 260, f2: 170, q: 1.3, g: 0.05, a: 0.2, d: 0.9 });
  };
  S.buoy = function (t) {           // a bell buoy, far away in the fog
    tone(t, { f: 392, g: 0.025, d: 1.8 }); tone(t, { f: 588, g: 0.014, d: 1.2 });
    tone(t + 1.1, { f: 370, g: 0.016, d: 1.6 }); tone(t + 1.1, { f: 555, g: 0.009, d: 1.0 });
  };
  S.foghorn = function (t) {        // a distant foghorn
  };
  S.rope = function (t) {           // rope dragged and tightened
    noise(t, { type: 'bandpass', f: 700, f2: 1300, q: 3, g: 0.13, a: 0.03, d: 0.28 });
    noise(t + 0.12, { type: 'bandpass', f: 500, f2: 900, q: 2.5, g: 0.09, a: 0.02, d: 0.2 });
  };
  S.chest = function (t) {          // sea chest: hinges groan, the lid settles with a thump
    noise(t, { type: 'bandpass', f: 500, f2: 900, q: 2, g: 0.08, a: 0.04, d: 0.45 });
    tone(t + 0.55, { f: 96, f2: 50, g: 0.26, d: 0.12 });
    noise(t + 0.55, { type: 'lowpass', f: 420, q: 0.7, g: 0.22, d: 0.08 });
  };
  S.lantern = function (t) {        // the lantern swings on its chain
    for (var i = 0; i < 4; i++) noise(t + i * 0.09, { type: 'highpass', f: rnd(3500, 5500), q: 1, g: 0.09, d: 0.025 });
    tone(t + 0.1, { f: 1760, g: 0.012, d: 0.25 });
  };
  S.porthole = function (t) {       // a knuckle on glass, water slapping the hull
    tone(t, { f: 1850, f2: 1700, g: 0.07, d: 0.06 }); tone(t + 0.14, { f: 1750, f2: 1650, g: 0.05, d: 0.05 });
    noise(t + 0.25, { type: 'lowpass', f: 380, f2: 950, q: 0.6, g: 0.13, a: 0.4, d: 0.9 });
  };
  S.panel = function (t) {          // a hidden panel slides open in the wall
    noise(t, { type: 'bandpass', f: 400, f2: 950, q: 1.5, g: 0.12, a: 0.06, d: 0.5 });
    S.clunk(t + 0.55);
  };
  S.heart = function (t) {          // one heartbeat: lub-dub (used by the tension sound)
    tone(t, { f: 72, f2: 40, g: 0.55, a: 0.01, d: 0.13 });
    noise(t, { type: 'lowpass', f: 150, q: 0.7, g: 0.14, a: 0.01, d: 0.1 });
    tone(t + 0.19, { f: 64, f2: 38, g: 0.34, a: 0.01, d: 0.11 });
  };

  /* ───────────────────────── background music: one looping track for the whole site ───────────────────────── */
  // Where the music file lives, tried in order until one loads:
  //  1. "app/static/..." RELATIVE to the page. On Streamlit Community Cloud the app is served under a prefix
  //     (/~/+/), so only the relative form reaches the file there. On localhost it resolves to /app/static/...
  //  2. "/app/static/..." from the site root (plain servers with no prefix).
  //  3. a CDN copy of the same file from the public GitHub repo, in case static serving is switched off.
  var MUSIC_URLS = [
    'app/static/escape_bgm.mp3',
    '/app/static/escape_bgm.mp3',
    'https://cdn.jsdelivr.net/gh/ChristianBuzarang/escape-room-game@main/static/escape_bgm.mp3'
  ];
  var musIdx = 0;
  var MUS_BASE = 0.40;        // loudness when the Music slider is at 100%
  var musMood = 1;            // 1 = normal; sinks when the candle goes out
  var music = new Audio();
  music.loop = true; music.preload = 'auto'; music.volume = 0; music.src = MUSIC_URLS[0];
  music.addEventListener('error', function () {
    if (W.console) W.console.warn('[escape-room] Could not load music from ' + (music.currentSrc || MUSIC_URLS[musIdx]));
    if (musIdx + 1 < MUSIC_URLS.length) {          // try the next place
      musIdx++;
      try { music.src = MUSIC_URLS[musIdx]; music.load(); } catch (e) {}
      try { startMusic(); } catch (e) {}
      return;
    }
    musErr = true; try { paintBtn(); } catch (e) {}
    if (W.console) W.console.warn('[escape-room] No music source worked. Is static/escape_bgm.mp3 in the project, and is ' +
      'enableStaticServing = true in .streamlit/config.toml? (restart Streamlit after changing the config)');
  });
  var musFade = null, musErr = false;
  function musTarget() { return muted ? 0 : Math.max(0, Math.min(1, MUS_BASE * musVol * musMood)); }
  function musFadeTo(secs, then) {
    if (musFade) { W.clearInterval(musFade); musFade = null; }
    var from = music.volume, to = musTarget(), steps = Math.max(1, Math.round((secs || 1) * 30)), i = 0;
    musFade = W.setInterval(function () {
      i++;
      music.volume = Math.max(0, Math.min(1, from + (to - from) * (i / steps)));
      if (i >= steps) { W.clearInterval(musFade); musFade = null; if (then) then(); }
    }, 33);
  }
  function startMusic() {
    if (muted || D.hidden || !music.paused) return;
    var p;
    try { p = music.play(); } catch (e) { return; }
    // Browsers block audio until the first key press / click; we simply try again on the next gesture.
    if (p && p.then) p.then(function () { musFadeTo(2.5); }, function () {});
    else musFadeTo(2.5);
  }
  function stopMusic(secs) { musFadeTo(secs || 0.5, function () { try { music.pause(); } catch (e) {} }); }
  function musMoodSet(mood, secs) { musMood = mood; if (!music.paused) musFadeTo(secs || 2); }
  function onVisibility() { if (D.hidden) { try { music.pause(); } catch (e) {} } else { startMusic(); } }
  D.addEventListener('visibilitychange', onVisibility);

  /* ───────────────────────── ambience: the room's background sound (per theme) ───────────────────────── */
  // theme "study": warm room tone + candle/hearth crackle.  theme "ship": sea swell + hull creaks,
  // a distant bell buoy and the odd foghorn.  All of it goes through the Ambience volume.
  var theme = 'study';
  var ambWant = true, ambNodes = null, ambTimer = null;

  function onBus(bus, fn) { outBus = bus; try { fn(); } finally { outBus = null; } }

  function ambStart() {
    if (!ambWant || !live() || ambNodes) return;
    try {
      var ship = theme === 'ship';
      var base = ship ? 0.045 : 0.010;
      var src = ctx.createBufferSource();
      src.buffer = noiseBuf; src.loop = true;
      var lp = ctx.createBiquadFilter();
      lp.type = 'lowpass'; lp.frequency.value = ship ? 420 : 240;   // very low: just a room tone
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, ctx.currentTime);
      g.gain.linearRampToValueAtTime(base, ctx.currentTime + 2.5);
      src.connect(lp); lp.connect(g); g.connect(ambBus);
      src.start();
      var lfo = null;
      if (ship) {                                                   // the swell: the sea slowly breathes in and out
        lfo = ctx.createOscillator();
        lfo.frequency.value = 0.11;
        var depth = ctx.createGain(); depth.gain.value = base * 0.8;
        lfo.connect(depth); depth.connect(g.gain); lfo.start();
      }
      ambNodes = { src: src, gain: g, lfo: lfo };
      // (the random background pops, creaks, buoy bells and foghorns were removed: only the quiet room tone stays)
    } catch (e) {}
  }
  function ambStop(fade) {
    if (ambTimer) { W.clearTimeout(ambTimer); ambTimer = null; }
    if (!ambNodes) return;
    var n = ambNodes; ambNodes = null;
    try {
      var t = ctx.currentTime, f = fade || 0.4;
      n.gain.gain.cancelScheduledValues(t);
      n.gain.gain.setValueAtTime(n.gain.gain.value, t);
      n.gain.gain.linearRampToValueAtTime(0.0001, t + f);
      n.src.stop(t + f + 0.05);
      if (n.lfo) n.lfo.stop(t + f + 0.05);
    } catch (e) {}
  }
  function setTheme(t) {
    if (!t || t === theme) return;
    theme = t;
    if (ambNodes) { ambStop(0.8); ambStart(); }
  }

  /* ───────────────────────── tension: a drone that tightens, then a heartbeat ───────────────────────── */
  // When the candle is low (same rule as the sidebar: 3 turns or a quarter of them) a low drone fades in and
  // gets tighter with every turn. In the last 3 turns a heartbeat joins it and speeds up.
  var tenNodes = null, tenTimer = null, tenLeft = 0, tenMax = 0;

  function tenLow() { return Math.max(3, Math.floor((tenMax || 20) / 4)); }
  function tenLevel() { var low = tenLow(); return Math.max(0, Math.min(1, 1 - (tenLeft - 1) / low)); }   // 0 (just began) .. 1 (last turn)

  function tenApply() {
    if (!tenNodes) return;
    var t = ctx.currentTime, lv = tenLevel();
    tenNodes.gain.gain.setTargetAtTime(0.03 + 0.07 * lv, t, 0.8);
    tenNodes.o1.frequency.setTargetAtTime(52 + 10 * lv, t, 1.0);
    tenNodes.o2.frequency.setTargetAtTime(55.2 + 11 * lv, t, 1.0);
    tenNodes.lp.frequency.setTargetAtTime(150 + 160 * lv, t, 1.0);
  }
  function tenStart() {
    if (tenNodes || !live()) return;
    try {
      var o1 = ctx.createOscillator(), o2 = ctx.createOscillator();
      o1.type = 'sine'; o2.type = 'sawtooth';
      o1.frequency.value = 52; o2.frequency.value = 55.2;       // a slow beating between the two
      var lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 150;
      var g = ctx.createGain(); g.gain.setValueAtTime(0.0001, ctx.currentTime);
      o1.connect(lp); o2.connect(lp); lp.connect(g); g.connect(ambBus);
      o1.start(); o2.start();
      tenNodes = { o1: o1, o2: o2, lp: lp, gain: g };
      tenApply();
      (function beat() {
        if (!tenNodes) return;
        if (live() && tenLeft <= 3) onBus(ambBus, function () { S.heart(ctx.currentTime + 0.01); });
        // 1.15 s between beats with 3 turns left, 0.62 s on the last turn
        tenTimer = W.setTimeout(beat, 1150 - 530 * Math.max(0, Math.min(1, (3 - tenLeft) / 2)));
      })();
    } catch (e) {}
  }
  function tenStop(fade) {
    if (tenTimer) { W.clearTimeout(tenTimer); tenTimer = null; }
    if (!tenNodes) return;
    var n = tenNodes; tenNodes = null;
    try {
      var t = ctx.currentTime, f = fade || 1;
      n.gain.gain.cancelScheduledValues(t);
      n.gain.gain.setValueAtTime(n.gain.gain.value, t);
      n.gain.gain.linearRampToValueAtTime(0.0001, t + f);
      n.o1.stop(t + f + 0.05); n.o2.stop(t + f + 0.05);
    } catch (e) {}
  }
  function tensionSet(left, max) {
    tenLeft = left; tenMax = max || tenMax;
    if (muted || !ctx) { return; }
    if (left > 0 && left <= tenLow()) { tenStart(); tenApply(); } else { tenStop(1.5); }
  }

  var DEFAULT_GAP = 0.01;
  function play(name, delayMs) {
    if (!live() || !S[name]) return;
    try { S[name](ctx.currentTime + DEFAULT_GAP + Math.max(0, delayMs || 0) / 1000); } catch (e) {}
  }

  /* ───────────────────────── "the Game Master is writing…" ───────────────────────── */
  var scribTimer = null, scribStop = null;
  function startScribble() { /* silent: only the music plays while the Game Master writes */ }
  function stopScribble() {
    if (scribTimer) { W.clearInterval(scribTimer); scribTimer = null; }
    if (scribStop) { W.clearTimeout(scribStop); scribStop = null; }
  }

  /* ───────────────────────── end screen: wait for the last letter ───────────────────────── */
  // ui/components.py renders the ESCAPED banner and the "Enter the study again" button in a held state
  // (class "hold"). They stay hidden until the Game Master's last letter has been typed, then this releases them.
  var endFailsafe = 0;
  function releaseEnd() {
    if (endFailsafe) { W.clearTimeout(endFailsafe); endFailsafe = 0; }
    var held = D.querySelectorAll('.banner.hold');
    for (var i = 0; i < held.length; i++) held[i].classList.remove('hold');
  }

  /* ───────────────────────── typewriter reveal ───────────────────────── */
  var active = null;

  function finishAll() { if (active) active.finish(); }

  function reveal(el, plan, t0) {
    var walker = D.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var parts = [], total = 0, n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue.trim()) continue;
      var chars = Array.from(n.nodeValue);
      parts.push({ node: n, chars: chars, shown: -1 });
      total += chars.length;
    }
    if (!total) { el.setAttribute('data-twgo', '1'); return; }

    // time at which each character appears; punctuation adds a small pause
    var ms = Math.max(600, plan.twMs || Math.min(5200, total * 22));
    var weights = [], wsum = 0;
    parts.forEach(function (p) {
      p.chars.forEach(function (c) {
        var w = 1;
        if (/[,;:]/.test(c)) w += 3;
        else if (/[.!?\u2026]/.test(c)) w += 8;
        weights.push(w); wsum += w;
      });
    });
    var cum = [], acc = 0;
    for (var i = 0; i < weights.length; i++) { cum.push(acc / wsum * ms); acc += weights[i]; }

    el.style.minHeight = el.offsetHeight + 'px';   // keep the scroll from jumping while it grows
    parts.forEach(function (p) { p.node.nodeValue = ''; p.shown = 0; });
    el.setAttribute('data-twgo', '1');

    var caret = D.createElement('span');
    caret.className = 'tw-caret';
    parts[0].node.parentNode.insertBefore(caret, parts[0].node.nextSibling);

    var flat = [];
    parts.forEach(function (p) { flat = flat.concat(p.chars); });
    var idx = 0, lastTick = 0, raf = 0, failsafe = 0, done = false;
    var startAt = t0 + (plan.twStart || 0);

    function paint(upto) {
      var off = 0, cur = parts[0];
      for (var k = 0; k < parts.length; k++) {
        var p = parts[k];
        var c = Math.max(0, Math.min(p.chars.length, upto - off));
        if (c !== p.shown) { p.node.nodeValue = p.chars.slice(0, c).join(''); p.shown = c; }
        if (c > 0) cur = p;
        off += p.chars.length;
      }
      if (caret.previousSibling !== cur.node) cur.node.parentNode.insertBefore(caret, cur.node.nextSibling);
    }

    function finish() {
      if (done) return;
      done = true;
      W.cancelAnimationFrame(raf); W.clearTimeout(failsafe);
      parts.forEach(function (p) { p.node.nodeValue = p.chars.join(''); });
      if (caret.parentNode) caret.parentNode.removeChild(caret);
      el.style.minHeight = '';
      el.setAttribute('data-twdone', '1');
      el.removeEventListener('click', finish);
      if (active && active.finish === finish) active = null;
      releaseEnd();   // the banner / replay button may appear now
    }

    function frame() {
      if (done) return;
      var elapsed = W.performance.now() - startAt;
      var target = idx;
      while (target < total && cum[target] <= elapsed) target++;
      if (target !== idx) {
        // one key-tap for every letter that just appeared (a deeper thock for spaces), so the sound matches the typing
        var fresh = Math.min(target - idx, 4);
        for (var q = 0; q < fresh; q++) {
          play(/\s/.test(flat[idx + q]) ? 'keySpace' : 'key', q * 9);
        }
        paint(target);
        idx = target;
      }
      if (idx >= total) { finish(); return; }
      raf = W.requestAnimationFrame(frame);
    }

    active = { finish: finish };
    el.addEventListener('click', finish);
    failsafe = W.setTimeout(finish, Math.max(0, startAt - W.performance.now()) + ms + 4000);
    raf = W.requestAnimationFrame(frame);
  }

  function startTypewriter(plan) {
    var t0 = W.performance.now(), tries = 0;
    (function find() {
      var el = D.querySelector('.msg-body[data-tw="' + plan.id + '"]');
      if (!el) { if (++tries < 80) W.setTimeout(find, 50); return; }
      if (el.getAttribute('data-twdone') || el.getAttribute('data-twgo')) return;
      // The very first message: browsers keep the page silent until the first click / key press. Typing it out
      // before that would be mute and out of step, so wait for that first gesture, then type with sound.
      if (plan.event === 'intro' && !muted && !live()) {
        waitForGesture(el, plan);
        return;
      }
      reveal(el, plan, t0);
    })();
  }

  var beginHint = null;
  function hideBeginHint() { if (beginHint && beginHint.parentNode) beginHint.parentNode.removeChild(beginHint); beginHint = null; }
  function waitForGesture(el, plan) {
    el.setAttribute('data-twwait', '1');            // keeps the text hidden (the CSS failsafe would show it all after 4 s)
    beginHint = D.createElement('div');
    beginHint.id = 'esc-begin';
    beginHint.textContent = 'Click anywhere or press any key to begin';
    D.body.appendChild(beginHint);
    var started = false;
    function go() {
      if (started) return;
      started = true;
      D.removeEventListener('pointerdown', onFirst, true);
      D.removeEventListener('keydown', onFirst, true);
      D.removeEventListener('touchstart', onFirst, true);
      hideBeginHint();
      el.removeAttribute('data-twwait');
      if (el.getAttribute('data-twdone') || el.getAttribute('data-twgo')) return;
      (plan.before || []).forEach(function (s) { play(s[0], s[1]); });   // the door slam the page could not play earlier
      reveal(el, plan, W.performance.now());
    }
    function onFirst() {
      unlock();                                      // inside the gesture: creates / resumes the audio
      if (ctx && ctx.state !== 'running' && ctx.resume) {
        var p = ctx.resume();
        W.setTimeout(go, 350);                       // never wait long: just don't start the first letters in silence
        if (p && p.then) p.then(go);
      } else {
        go();
      }
    }
    D.addEventListener('pointerdown', onFirst, true);
    D.addEventListener('keydown', onFirst, true);
    D.addEventListener('touchstart', onFirst, true);
    waitCancel = function () {
      D.removeEventListener('pointerdown', onFirst, true);
      D.removeEventListener('keydown', onFirst, true);
      D.removeEventListener('touchstart', onFirst, true);
      hideBeginHint();
    };
  }
  var waitCancel = null;

  /* ───────────────────────── animations driven by the turn ───────────────────────── */
  function later(ms, fn) { W.setTimeout(function () { try { fn(); } catch (e) {} }, Math.max(0, ms)); }

  // wrong code: the chat box shakes and flashes red
  function fxShakeInput() {
    var el = D.querySelector('[data-testid="stChatInput"]');
    if (!el) return;
    el.classList.remove('esc-shake'); void el.offsetWidth;
    el.classList.add('esc-shake');
    W.setTimeout(function () { el.classList.remove('esc-shake'); }, 750);
  }

  // a lock opened: a golden light sweeps across the room and the progress tabs slide in
  function fxSweep() {
    var s = D.createElement('div');
    s.className = 'esc-sweep';
    D.body.appendChild(s);
    W.setTimeout(function () { if (s.parentNode) s.parentNode.removeChild(s); }, 1400);
    var tabs = D.querySelector('.ls-tabs');
    if (tabs) {
      tabs.classList.remove('esc-pan'); void tabs.offsetWidth;
      tabs.classList.add('esc-pan');
      W.setTimeout(function () { tabs.classList.remove('esc-pan'); }, 1100);
    }
  }

  // new item: a copy of the "Added to kit" chip flies into its slot in the sidebar inventory
  function fxFlyItem(plan) {
    var el = D.querySelector('.msg-body[data-tw="' + plan.id + '"]');
    var box = el && el.closest ? el.closest('.msg-gm') : null;
    var chip = box ? box.querySelector('.unlock.item') : null;
    var slot = D.querySelector('.inv .slot.new');
    if (!chip || !slot) return;
    var a = chip.getBoundingClientRect(), b = slot.getBoundingClientRect();
    if (!a.width || !b.width || b.right < 0 || b.left > W.innerWidth) return;   // sidebar closed or off-screen
    var fly = chip.cloneNode(true);
    fly.className = 'esc-fly';
    fly.style.cssText = 'left:' + a.left + 'px;top:' + a.top + 'px;';
    D.body.appendChild(fly);
    slot.style.opacity = '0.25';
    var dx = (b.left + b.width / 2) - (a.left + a.width / 2), dy = (b.top + b.height / 2) - (a.top + a.height / 2);
    var done = function () {
      if (fly.parentNode) fly.parentNode.removeChild(fly);
      slot.style.opacity = '';
      slot.classList.add('esc-land');
      W.setTimeout(function () { slot.classList.remove('esc-land'); }, 1300);
      play('ding');
    };
    if (!fly.animate) { done(); return; }
    var anim = fly.animate([
      { transform: 'translate(0,0) scale(1) rotate(0deg)', opacity: 1 },
      { transform: 'translate(' + dx * 0.45 + 'px,' + (dy * 0.45 - 70) + 'px) scale(1.15) rotate(-6deg)', opacity: 1, offset: 0.45 },
      { transform: 'translate(' + dx + 'px,' + dy + 'px) scale(0.25) rotate(8deg)', opacity: 0.35 }
    ], { duration: 950, easing: 'cubic-bezier(.45,.05,.4,1)', fill: 'forwards' });
    anim.onfinish = done;
    anim.oncancel = done;
  }

  function runAnimations(plan) {
    if (reduceMotion) return;
    var endMs = (plan.twStart || 0) + (plan.twMs || 0);
    if (plan.event === 'wrong_attempt') later((plan.twStart || 0) - 350, fxShakeInput);
    if (plan.event === 'puzzle_solved' || plan.event === 'game_won') later((plan.twStart || 0) - 250, fxSweep);
    if (plan.item) later(endMs + 650, function () { fxFlyItem(plan); });
  }

  /* ───────────────────────── one turn ───────────────────────── */
  var seen = {}, tenActive = false;
  ESC.run = function (plan) {
    syncChatAnchor();
    finishAll();
    stopScribble();
    if (waitCancel) { waitCancel(); waitCancel = null; }
    if (!plan || !plan.id || seen[plan.id]) return;
    seen[plan.id] = 1;

    if (plan.event === 'leave') {                  // back at the room picker: room sounds stop, the music comes back up
      musMoodSet(1, 2);
      tenActive = false; tenStop(1);
      ambWant = false; ambStop(1);
      return;
    }

    if (plan.theme) setTheme(plan.theme);
    if (plan.event === 'intro') musMoodSet(1, 2.5);              // new game: the music comes back up
    else if (plan.event === 'game_lost') musMoodSet(0.3, 3);    // the candle goes out: the music sinks
    if (plan.event === 'intro') { ambWant = true; ambStart(); }
    else if (plan.event === 'game_lost') { W.setTimeout(function () { ambWant = false; ambStop(1.2); }, 1800); }
    else if (plan.event === 'game_won') { W.setTimeout(function () { ambWant = false; ambStop(3); }, (plan.twStart || 0) + (plan.twMs || 0) + 2500); }

    // tension: drone + heartbeat while the candle is low; silenced when the game ends or restarts
    if (plan.event === 'game_won' || plan.event === 'game_lost') { tenActive = false; tenStop(2); }
    else if (plan.event === 'intro') { tenActive = true; tenStop(1); tenLeft = plan.left || 0; tenMax = plan.max || 0; }
    else if (typeof plan.left === 'number') { tenActive = true; tensionSet(plan.left, plan.max); }
    runAnimations(plan);
    // (the old scroll-unrolling scratch sound was removed: only real key-taps play while the message types)

    (plan.before || []).forEach(function (s) { play(s[0], s[1]); });
    var afterBase = (plan.twStart || 0) + (plan.twMs || 0);
    (plan.after || []).forEach(function (s) { play(s[0], afterBase + s[1]); });

    if (plan.event === 'game_won') {
      // safety net: even if the typewriter never starts, the end screen still shows up
      endFailsafe = W.setTimeout(releaseEnd, (plan.twStart || 0) + (plan.twMs || 0) + 6000);
      if (!plan.tw || reduceMotion) releaseEnd();
    }
    if (plan.tw && !reduceMotion) startTypewriter(plan);
    else if (plan.tw) {
      // reduced motion: no typing animation – just reveal the text
      var el = D.querySelector('.msg-body[data-tw="' + plan.id + '"]');
      if (el) el.setAttribute('data-twgo', '1');
    }
  };

  /* ───────────────────────── global listeners ───────────────────────── */
  function onKey(e) {
    startMusic();   // any key press counts as the "first gesture" browsers need before audio may start
    var ta = e.target;
    if (!ta || ta.tagName !== 'TEXTAREA' || !ta.closest || !ta.closest('[data-testid="stChatInput"]')) return;
    unlock();
    // the player's own typing: a key-tap for every letter, number, space and backspace
    var k = e.key;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === ' ') play('keySpace');
    else if (k === 'Backspace' || k === 'Delete' || (k && k.length === 1)) play('key');
  }

  function onPointer() { unlock(); }

  var lastUi = 0;
  function onClick(e) {
    unlock();
    var tg = e.target && e.target.closest ? e.target : null;
    if (tg && tg.closest('.st-key-theme_zone')) {          // Dark Mode switch (label + input both fire a click)
      var now = W.performance.now();
      if (now - lastUi > 120) play('lamp');
      lastUi = now;
      return;
    }
    if (tg && tg.closest('summary')) { play('page'); return; }   // opening / closing Clues, Field Guide
    var b = tg ? tg.closest('button') : null;
    if (!b || b.id === 'esc-sound-toggle' || b.id === 'esc-help-btn' || b.closest('#esc-tour-card')) return;  // they play their own sounds
    if (b.closest('[data-testid="stChatInput"]')) {
      var ta = b.closest('[data-testid="stChatInput"]').querySelector('textarea');
      return;
    }
    if (b.closest('.st-key-quick_actions')) { play('click'); startScribble(); return; }
    if (b.closest('.st-key-hint_zone')) { play('paper'); startScribble(); return; }
    if (b.closest('.st-key-relight_zone')) { play('match'); return; }
    if (b.closest('.st-key-replay_zone')) { play('keys'); return; }
    if (b.closest('.st-key-restart_confirm')) { play('stamp'); return; }
    if (b.closest('.st-key-restart_zone') || b.closest('[data-testid="stPopover"]')) { play('page'); return; }
    play('click');
  }

  startMusic();   // starts at once if the browser allows it; otherwise the first key press / click starts it
  D.addEventListener('keydown', onKey, true);
  D.addEventListener('pointerdown', onPointer, true);
  D.addEventListener('touchstart', onPointer, true);
  D.addEventListener('click', onClick, true);

  /* ───────────────────────── mute button + its CSS ───────────────────────── */
  var ICON_ON = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5H4z" fill="currentColor" fill-opacity=".25"/><path d="M15.5 9a4.2 4.2 0 0 1 0 6"/><path d="M18 6.5a8 8 0 0 1 0 11"/></svg>';
  var ICON_OFF = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5H4z" fill="currentColor" fill-opacity=".25"/><path d="M16 9.5l5 5M21 9.5l-5 5"/></svg>';
  var ICON_MOON = '<svg viewBox="0 0 32 32" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M24.5 20.2A11 11 0 0 1 11.8 7.5a11 11 0 1 0 12.7 12.7z"/><path d="M23.5 5v4.4M21.3 7.2h4.4" stroke-width="1.4"/></svg>';
  var ICON_SUN = '<svg viewBox="0 0 32 32" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="16" cy="16" r="5.5"/><path d="M16 3.5v3M16 25.5v3M3.5 16h3M25.5 16h3M7.2 7.2l2.1 2.1M22.7 22.7l2.1 2.1M24.8 7.2l-2.1 2.1M9.3 22.7l-2.1 2.1"/></svg>';

  var CSS = '' +
    '.msg-body[data-tw][data-twwait]{opacity:0 !important;animation:none !important;}' +
    '#esc-begin{position:fixed;left:50%;bottom:8.5rem;transform:translateX(-50%);z-index:1001;padding:.55rem 1.1rem;border-radius:999px;' +
    'background:rgba(30,20,12,.88);color:#f0d58a;border:1px solid rgba(201,162,74,.7);font:italic 1rem Georgia,serif;letter-spacing:.02em;' +
    'box-shadow:0 6px 20px rgba(0,0,0,.45);pointer-events:none;animation:esc-begin-pulse 1.8s ease-in-out infinite;}' +
    '@keyframes esc-begin-pulse{0%,100%{opacity:.75}50%{opacity:1}}' +
    '#esc-sound-toggle{position:fixed;top:3.6rem;right:1.1rem;z-index:1001;width:40px;height:40px;border-radius:50%;' +
    'display:grid;place-items:center;cursor:pointer;color:#2a160a;border:1px solid #7a5a1c;' +
    'background:radial-gradient(circle at 35% 30%,#fff0bf,#e6c870 30%,#c9a24a 62%,#7a5a1c);' +
    'box-shadow:0 3px 10px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.5);transition:transform .15s,filter .15s;padding:0;}' +
    '#esc-sound-toggle:hover{transform:scale(1.08) rotate(-4deg);filter:brightness(1.1);}' +
    '#esc-sound-toggle:active{transform:scale(.94);}' +
    '#esc-sound-toggle.off{filter:grayscale(.85) brightness(.7);}' +
    '#esc-sound-toggle.err{box-shadow:0 0 0 3px #c0392b,0 3px 10px rgba(0,0,0,.55);}' +
    '#esc-theme-toggle{position:fixed;top:calc(3.6rem + 50px);right:1.22rem;z-index:1001;width:36px;height:36px;border-radius:50%;' +
    'display:grid;place-items:center;cursor:pointer;color:#e6c870;border:1px solid #7a5a1c;background:#2b1810;padding:0;' +
    'box-shadow:0 2px 8px rgba(0,0,0,.5);transition:transform .15s,filter .15s;}' +
    '#esc-theme-toggle:hover{transform:scale(1.1);filter:brightness(1.18);border-color:#f0d58a;}' +
    '#esc-theme-toggle:active{transform:scale(.94);}' +
    '#esc-vol{position:fixed;top:3.6rem;right:4.1rem;z-index:1001;width:210px;padding:.7rem .9rem .8rem;border-radius:10px;' +
    'background:#2b1810;color:#efe3c8;border:1px solid #7a5a1c;box-shadow:0 8px 24px rgba(0,0,0,.6);font:13px/1.3 Georgia,serif;' +
    'opacity:0;transform:translateY(-6px);pointer-events:none;transition:opacity .18s,transform .18s;}' +
    '#esc-vol.open{opacity:1;transform:none;pointer-events:auto;}' +
    '#esc-vol label{display:flex;justify-content:space-between;letter-spacing:.06em;font-size:11px;text-transform:uppercase;margin:.35rem 0 .1rem;color:#d9c48a;}' +
    '#esc-vol input[type=range]{width:100%;accent-color:#c9a24a;cursor:pointer;margin:0;}' +
    '[data-testid="stChatInput"].esc-shake{animation:esc-shake .6s ease-in-out;}' +
    '@keyframes esc-shake{0%,100%{transform:none;box-shadow:0 0 0 rgba(176,48,32,0)}14%{transform:translateX(-9px)}30%{transform:translateX(8px)}' +
    '46%{transform:translateX(-6px)}62%{transform:translateX(5px)}78%{transform:translateX(-2px)}' +
    '20%,60%{box-shadow:0 0 0 2px rgba(190,60,40,.9),0 0 26px rgba(190,60,40,.55)}}' +
    '.esc-sweep{position:fixed;inset:0;z-index:998;pointer-events:none;' +
    'background:linear-gradient(100deg,transparent 30%,rgba(255,226,150,.0) 38%,rgba(255,226,150,.38) 50%,rgba(255,226,150,.0) 62%,transparent 70%);' +
    'transform:translateX(-100%);animation:esc-sweep 1.2s ease-in-out forwards;}' +
    '@keyframes esc-sweep{to{transform:translateX(100%)}}' +
    '.ls-tabs.esc-pan{animation:esc-pan 1s cubic-bezier(.2,.8,.2,1);}' +
    '@keyframes esc-pan{0%{transform:translateX(26px);opacity:.35}100%{transform:none;opacity:1}}' +
    '.esc-fly{position:fixed;z-index:1002;pointer-events:none;margin:0;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.55),0 0 18px rgba(240,213,138,.7);}' +
    '.slot.esc-land{animation:esc-land 1.2s ease-out;}' +
    '@keyframes esc-land{0%{transform:scale(.85)}30%{transform:scale(1.14);box-shadow:0 0 0 3px #f0d58a,0 0 28px rgba(240,213,138,.95)}100%{transform:none}}' +
    '@media (prefers-reduced-motion:reduce){.esc-sweep,.esc-fly{display:none}[data-testid="stChatInput"].esc-shake,.ls-tabs.esc-pan,.slot.esc-land{animation:none}}';

  var styleEl = D.createElement('style');
  styleEl.id = 'esc-fx-style';
  styleEl.textContent = CSS;
  D.head.appendChild(styleEl);

  var old = D.getElementById('esc-sound-toggle');
  if (old) old.parentNode.removeChild(old);
  var btn = D.createElement('button');
  btn.id = 'esc-sound-toggle';
  btn.type = 'button';
  function paintBtn() {
    btn.innerHTML = muted ? ICON_OFF : ICON_ON;
    btn.className = (muted ? 'off' : '') + (musErr ? ' err' : '');
    var label = muted ? 'Sound off \u2013 click to turn on' : 'Sound on \u2013 click to mute';
    if (musErr) label = 'Music file could not be loaded \u2013 check that static/escape_bgm.mp3 is deployed and enableStaticServing is on';
    btn.title = label; btn.setAttribute('aria-label', label);
  }
  paintBtn();
  btn.addEventListener('click', function () {
    muted = !muted;
    try { W.localStorage.setItem(LS_KEY, muted ? 'off' : 'on'); } catch (e) {}
    if (muted) { stopScribble(); ambStop(0.3); tenStop(0.3); stopMusic(0.4); }
    paintBtn();
    syncSliders();
    unlock();
    if (!muted) { if (!music.paused) musFadeTo(1.5); play('chime'); ambStart(); if (tenActive && tenLeft) tensionSet(tenLeft, tenMax); }
  });
  D.body.appendChild(btn);

  function syncChatAnchor() {
    var ci = D.querySelector('[data-testid="stChatInput"]');
    if (!ci) return;
    var r = ci.getBoundingClientRect();
    if (r.width > 0) {
      D.documentElement.style.setProperty('--esc-chat-left', Math.round(r.left) + 'px');
      D.documentElement.style.setProperty('--esc-chat-top-from-bottom', Math.round(W.innerHeight - r.top) + 'px');
    }
  }
  syncChatAnchor();
  W.addEventListener('resize', syncChatAnchor);
  D.addEventListener('transitionend', syncChatAnchor, true);
  var chatRO = null;
  if (W.ResizeObserver) {
    chatRO = new W.ResizeObserver(syncChatAnchor);
    ['[data-testid="stMain"]', '[data-testid="stChatInput"]'].forEach(function (sel) {
      var el = D.querySelector(sel);
      if (el) chatRO.observe(el);
    });
  }

  var oldTheme = D.getElementById('esc-theme-toggle');
  if (oldTheme && oldTheme.parentNode) oldTheme.parentNode.removeChild(oldTheme);
  var themeBtn = D.createElement('button');
  themeBtn.id = 'esc-theme-toggle';
  themeBtn.type = 'button';
  function isDark() { return W.getComputedStyle(D.documentElement).getPropertyValue('--esc-dark').trim() === '1'; }
  function paintThemeBtn() {
    var dark = isDark();
    themeBtn.innerHTML = dark ? ICON_SUN : ICON_MOON;
    var label = dark ? 'Switch to light parchment' : 'Switch to dark mode';
    themeBtn.title = label; themeBtn.setAttribute('aria-label', label);
  }
  paintThemeBtn();
  themeBtn.addEventListener('click', function () {
    unlock();
    play('lamp');
    var real = D.querySelector('.st-key-theme_zone button');
    if (real) real.click();
    themeBtn.innerHTML = isDark() ? ICON_MOON : ICON_SUN;
    W.setTimeout(paintThemeBtn, 250);
    W.setTimeout(paintThemeBtn, 700);
  });
  D.body.appendChild(themeBtn);

  // volume panel: Music / Effects / Ambience sliders, remembered between visits (shown on hover over sound button)
  ['esc-vol-toggle', 'esc-vol'].forEach(function (id) { var o = D.getElementById(id); if (o && o.parentNode) o.parentNode.removeChild(o); });
  var panel = D.createElement('div');
  panel.id = 'esc-vol';
  panel.innerHTML = '<label>Music <span id="esc-vol-mus-v"></span></label><input id="esc-vol-mus" type="range" min="0" max="100" aria-label="Music volume">' +
                    '<label>Effects <span id="esc-vol-sfx-v"></span></label><input id="esc-vol-sfx" type="range" min="0" max="100" aria-label="Effects volume">' +
                    '<label>Ambience <span id="esc-vol-amb-v"></span></label><input id="esc-vol-amb" type="range" min="0" max="100" aria-label="Ambience volume">';
  function saveVol(key, v) { try { W.localStorage.setItem(key, String(v)); } catch (e) {} }
  var sliderBindings = [];
  function syncSliders() {
    sliderBindings.forEach(function (b) {
      var val = muted ? 0 : Math.round(b.get() * 100);
      b.inp.value = val;
      b.out.textContent = val + '%';
    });
  }
  function bindSlider(id, get, set) {
    var inp = panel.querySelector('#' + id), out = panel.querySelector('#' + id + '-v');
    sliderBindings.push({ inp: inp, out: out, get: get });
    inp.addEventListener('input', function () { out.textContent = inp.value + '%'; set(inp.value / 100); });
    return inp;
  }
  bindSlider('esc-vol-mus', function () { return musVol; }, function (v) {
    musVol = v; saveVol(LS_MUS, v);
    if (!music.paused) musFadeTo(0.2);
  });
  var sfxInp = bindSlider('esc-vol-sfx', function () { return sfxVol; }, function (v) {
    sfxVol = v; saveVol(LS_SFX, v);
    if (master) master.gain.setTargetAtTime(0.9 * v, ctx.currentTime, 0.03);
  });
  sfxInp.addEventListener('change', function () { unlock(); play('click'); });
  bindSlider('esc-vol-amb', function () { return ambVol; }, function (v) {
    ambVol = v; saveVol(LS_AMB, v);
    if (ambBus) ambBus.gain.setTargetAtTime(v, ctx.currentTime, 0.03);
  });
  syncSliders();
  var panelTimer = 0;
  function openPanel(on) { W.clearTimeout(panelTimer); panel.classList.toggle('open', on); }
  [btn, panel].forEach(function (el) {
    el.addEventListener('mouseenter', function () { openPanel(true); });
    el.addEventListener('mouseleave', function () { panelTimer = W.setTimeout(function () { openPanel(false); }, 700); });
  });
  D.body.appendChild(panel);

  /* ───────────────────────── walkthrough ("How it works") + the ? button under the moon ─────────────────────────
   * Shown by itself once per browser (remembered in localStorage); the ? button replays it any time.
   * Each step can point at a part of the page: a spotlight ring dims everything else and the card sits
   * beside it. Steps whose target is not on this screen (e.g. the chat box in the room picker) are shown
   * centred instead, so one tour works on both screens. Pure DOM: opening or paging it never reruns Streamlit. */
  var LS_TOUR = 'escape-room-tour';
  var TOUR = [
    { title: 'Welcome, Investigator',
      body: 'Every room is a locked puzzle chain. Solve each lock, in order, to escape before your candle burns out.' },
    { target: '[class*="st-key-roomcard_"]', title: 'Pick a room',
      body: '<b>Easy</b> rooms give you the most turns and free hints. <b>Hard</b> rooms give you the fewest, and every hint burns an extra turn.' },
    { target: '[data-testid="stChatInput"]', title: 'Say what you would do',
      body: 'Type it in plain words: <i>look around</i>, <i>examine the desk</i>, <i>try code 1234</i>. Every action burns one turn.' },
    { target: '.st-key-hint_zone', title: 'Stuck?',
      body: 'Ask the Game Master for a hint. Hints go from a gentle nudge to the full answer.' },
    { target: '#esc-sound-toggle', title: 'Sound',
      body: 'Music and room sounds. Hover for the volume sliders, click to mute.' },
    { target: '#esc-theme-toggle', title: 'Light or dark',
      body: 'Switch between candlelit parchment and dark leather.' },
    { target: '#esc-help-btn', title: 'Need this again?',
      body: 'Escape a room, then come back here to pick another. Click <b>?</b> any time to replay this walkthrough.' }
  ];
  var ICON_HELP = '<svg viewBox="0 0 32 32" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11.6 11.8a4.6 4.6 0 0 1 8.9 1.4c0 3-4.5 3.6-4.5 6.6"/><circle cx="16" cy="24.2" r=".9" fill="currentColor"/></svg>';

  var TOUR_CSS = '' +
    '#esc-help-btn{position:fixed;top:calc(3.6rem + 96px);right:1.22rem;z-index:1001;width:36px;height:36px;border-radius:50%;' +
    'display:grid;place-items:center;cursor:pointer;color:#e6c870;border:1px solid #7a5a1c;background:#2b1810;padding:0;' +
    'box-shadow:0 2px 8px rgba(0,0,0,.5);transition:transform .15s,filter .15s;}' +
    '#esc-help-btn:hover{transform:scale(1.1);filter:brightness(1.18);border-color:#f0d58a;}' +
    '#esc-help-btn:active{transform:scale(.94);}' +
    '#esc-tour-shade{position:fixed;inset:0;z-index:1000040;background:transparent;}' +
    '#esc-tour-shade.solo{background:rgba(12,7,4,.72);}' +
    '#esc-tour-spot{position:fixed;z-index:1000041;pointer-events:none;border-radius:12px;border:2px solid #f0d58a;' +
    'box-shadow:0 0 0 200vmax rgba(12,7,4,.72),0 0 22px rgba(240,213,138,.55);transition:left .25s,top .25s,width .25s,height .25s;}' +
    '#esc-tour-card{position:fixed;z-index:1000042;width:min(340px,calc(100vw - 24px));box-sizing:border-box;padding:1.15rem 1.2rem 1rem;' +
    'border-radius:14px;background:linear-gradient(180deg,#2f1c12,#1a0f09);border:1px solid rgba(201,162,74,.6);color:#ecdcb6;' +
    'box-shadow:0 0 0 1px rgba(0,0,0,.6),0 22px 50px rgba(0,0,0,.7),inset 0 1px 0 rgba(240,213,138,.12);' +
    'font-family:var(--f-body,Georgia,serif);transition:left .25s,top .25s;}' +
    '#esc-tour-card .k{font-family:var(--f-type,"Courier New",monospace);font-size:.7rem;letter-spacing:.24em;text-transform:uppercase;color:#b9a67e;}' +
    '#esc-tour-card h3{font-family:var(--f-label,Georgia,serif);font-weight:400;font-size:1.45rem;line-height:1.2;margin:.25rem 0 .45rem;color:#f0d58a;padding:0;}' +
    '#esc-tour-card p{font-size:1.08rem;line-height:1.45;margin:0 0 .95rem;color:#ecdcb6;}' +
    '#esc-tour-card p b{color:#f0d58a;}' +
    '#esc-tour-card .row{display:flex;align-items:center;justify-content:space-between;gap:.6rem;}' +
    '#esc-tour-card .dots{display:flex;gap:5px;}' +
    '#esc-tour-card .dots i{width:7px;height:7px;border-radius:50%;border:1px solid #c9a24a;display:block;}' +
    '#esc-tour-card .dots i.on{background:#c9a24a;}' +
    '#esc-tour-card button{font:inherit;font-size:.95rem;cursor:pointer;border-radius:8px;padding:.35rem .85rem;margin:0;}' +
    '#esc-tour-card .skip{background:none;border:none;color:#b9a67e;text-decoration:underline;padding:.35rem .2rem;}' +
    '#esc-tour-card .back{background:transparent;color:#ecdcb6;border:1px solid rgba(201,162,74,.45);}' +
    '#esc-tour-card .next{background:linear-gradient(180deg,#e6c870,#c9a24a);color:#2a160a;border:1px solid #7a5a1c;font-weight:600;}' +
    '#esc-tour-card button:focus-visible{outline:2px solid #f0d58a;outline-offset:2px;}' +
    '@media (prefers-reduced-motion:reduce){#esc-tour-spot,#esc-tour-card{transition:none}}';
  var tourStyle = D.createElement('style');
  tourStyle.id = 'esc-tour-style';
  tourStyle.textContent = TOUR_CSS;
  D.head.appendChild(tourStyle);

  ['esc-help-btn', 'esc-tour-shade', 'esc-tour-spot', 'esc-tour-card'].forEach(function (id) {
    var o = D.getElementById(id); if (o && o.parentNode) o.parentNode.removeChild(o);
  });
  var helpBtn = D.createElement('button');
  helpBtn.id = 'esc-help-btn';
  helpBtn.type = 'button';
  helpBtn.innerHTML = ICON_HELP;
  helpBtn.title = 'How it works';
  helpBtn.setAttribute('aria-label', 'How it works: replay the walkthrough');
  helpBtn.addEventListener('click', function () { unlock(); play('page'); openTour(); });
  D.body.appendChild(helpBtn);

  var tourShade = null, tourSpot = null, tourCard = null, tourStep = 0, tourTimer = 0, tourBack = null;
  function tourTarget(step) {
    if (!step.target) return null;
    var el = D.querySelector(step.target);
    if (!el) return null;
    var r = el.getBoundingClientRect();
    return (r.width > 0 && r.height > 0) ? el : null;
  }
  function placeTour() {
    if (!tourCard) return;
    var el = tourTarget(TOUR[tourStep]);
    var vw = W.innerWidth, vh = W.innerHeight, cw = tourCard.offsetWidth, ch = tourCard.offsetHeight, gap = 14;
    if (!el) {
      tourSpot.style.display = 'none';
      tourShade.className = 'solo';
      tourCard.style.left = Math.round((vw - cw) / 2) + 'px';
      tourCard.style.top = Math.round((vh - ch) / 2) + 'px';
      return;
    }
    var r = el.getBoundingClientRect(), pad = 6;
    tourShade.className = '';
    tourSpot.style.display = 'block';
    tourSpot.style.left = Math.round(r.left - pad) + 'px';
    tourSpot.style.top = Math.round(r.top - pad) + 'px';
    tourSpot.style.width = Math.round(r.width + pad * 2) + 'px';
    tourSpot.style.height = Math.round(r.height + pad * 2) + 'px';
    var top;
    if (r.bottom + pad + gap + ch <= vh - 8) top = r.bottom + pad + gap;          // below the target
    else if (r.top - pad - gap - ch >= 8) top = r.top - pad - gap - ch;           // above it
    else top = Math.max(8, Math.min(vh - ch - 8, r.top + r.height / 2 - ch / 2)); // beside it
    var left = r.left + r.width / 2 - cw / 2;
    if (r.width < 80 && r.left > vw / 2 && top > r.top - ch && top < r.bottom) left = r.left - pad - gap - cw;
    tourCard.style.left = Math.round(Math.max(12, Math.min(vw - cw - 12, left))) + 'px';
    tourCard.style.top = Math.round(top) + 'px';
  }
  function showStep(i) {
    tourStep = Math.max(0, Math.min(TOUR.length - 1, i));
    var s = TOUR[tourStep], last = tourStep === TOUR.length - 1, dots = '';
    for (var k = 0; k < TOUR.length; k++) dots += '<i class="' + (k === tourStep ? 'on' : '') + '"></i>';
    tourCard.innerHTML =
      '<div class="k">How it works · ' + (tourStep + 1) + ' of ' + TOUR.length + '</div>' +
      '<h3 id="esc-tour-title">' + s.title + '</h3><p>' + s.body + '</p>' +
      '<div class="row"><button type="button" class="skip">' + (last ? '' : 'Skip') + '</button>' +
      '<div class="dots" aria-hidden="true">' + dots + '</div><div>' +
      (tourStep > 0 ? '<button type="button" class="back">Back</button> ' : '') +
      '<button type="button" class="next">' + (last ? 'Start exploring' : 'Next') + '</button></div></div>';
    var skip = tourCard.querySelector('.skip');
    if (last) skip.style.visibility = 'hidden';
    skip.addEventListener('click', function () { closeTour(); });
    var back = tourCard.querySelector('.back');
    if (back) back.addEventListener('click', function () { play('page'); showStep(tourStep - 1); });
    tourCard.querySelector('.next').addEventListener('click', function () {
      if (last) { closeTour(); return; }
      play('page'); showStep(tourStep + 1);
    });
    var el = tourTarget(s);
    if (el) {
      var r = el.getBoundingClientRect();
      if (r.top < 0 || r.bottom > W.innerHeight) el.scrollIntoView({ block: 'center' });
    }
    placeTour();
    W.requestAnimationFrame(placeTour);
    tourCard.querySelector('.next').focus({ preventScroll: true });
  }
  function onTourKey(e) {
    if (!tourCard) return;
    if (e.key === 'Escape') { e.preventDefault(); closeTour(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); if (tourStep < TOUR.length - 1) showStep(tourStep + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); if (tourStep > 0) showStep(tourStep - 1); }
    else if (e.key === 'Tab') {   // keep keyboard focus inside the dialog
      var f = tourCard.querySelectorAll('button:not([style*="hidden"])');
      if (!f.length) return;
      var first = f[0], lastEl = f[f.length - 1];
      if (e.shiftKey && D.activeElement === first) { e.preventDefault(); lastEl.focus(); }
      else if (!e.shiftKey && D.activeElement === lastEl) { e.preventDefault(); first.focus(); }
    }
  }
  function openTour() {
    if (tourCard) { showStep(0); return; }
    tourBack = D.activeElement;
    tourShade = D.createElement('div'); tourShade.id = 'esc-tour-shade';
    tourSpot = D.createElement('div'); tourSpot.id = 'esc-tour-spot';
    tourCard = D.createElement('div'); tourCard.id = 'esc-tour-card';
    tourCard.setAttribute('role', 'dialog');
    tourCard.setAttribute('aria-modal', 'true');
    tourCard.setAttribute('aria-labelledby', 'esc-tour-title');
    D.body.appendChild(tourShade); D.body.appendChild(tourSpot); D.body.appendChild(tourCard);
    D.addEventListener('keydown', onTourKey, true);
    W.addEventListener('resize', placeTour);
    W.addEventListener('scroll', placeTour, true);
    showStep(0);
  }
  function closeTour(keepUnseen) {
    if (keepUnseen !== true) { try { W.localStorage.setItem(LS_TOUR, 'done'); } catch (e) {} }
    D.removeEventListener('keydown', onTourKey, true);
    W.removeEventListener('resize', placeTour);
    W.removeEventListener('scroll', placeTour, true);
    [tourShade, tourSpot, tourCard].forEach(function (el) { if (el && el.parentNode) el.parentNode.removeChild(el); });
    tourShade = tourSpot = tourCard = null;
    if (tourBack && tourBack.focus) { try { tourBack.focus({ preventScroll: true }); } catch (e) {} }
  }
  ESC.tour = openTour;

  // first visit: open by itself once the page has drawn (and not over the "thinking" dialog)
  var tourSeen = false;
  try { tourSeen = W.localStorage.getItem(LS_TOUR) === 'done'; } catch (e) { tourSeen = true; }
  function autoTour(tries) {
    if (tourCard) return;
    var ready = D.querySelector('.ls-header, [data-testid="stChatInput"]') && !D.querySelector('.esc-loader');
    if (ready) openTour();
    else if (tries > 0) tourTimer = W.setTimeout(function () { autoTour(tries - 1); }, 500);
  }
  if (!tourSeen) tourTimer = W.setTimeout(function () { autoTour(20); }, 700);

  ESC.destroy = function () {
    W.clearTimeout(tourTimer);
    if (tourCard) closeTour(true);
    if (helpBtn.parentNode) helpBtn.parentNode.removeChild(helpBtn);
    if (tourStyle.parentNode) tourStyle.parentNode.removeChild(tourStyle);
    stopScribble(); finishAll(); ambStop(0.1); tenStop(0.1); if (waitCancel) waitCancel();
    if (musFade) { W.clearInterval(musFade); musFade = null; }
    try { music.pause(); music.removeAttribute('src'); music.load(); } catch (e) {}
    D.removeEventListener('visibilitychange', onVisibility);
    D.removeEventListener('keydown', onKey, true);
    D.removeEventListener('pointerdown', onPointer, true);
    D.removeEventListener('touchstart', onPointer, true);
    D.removeEventListener('click', onClick, true);
    W.removeEventListener('resize', syncChatAnchor);
    D.removeEventListener('transitionend', syncChatAnchor, true);
    if (chatRO) chatRO.disconnect();
    if (btn.parentNode) btn.parentNode.removeChild(btn);
    if (themeBtn.parentNode) themeBtn.parentNode.removeChild(themeBtn);
    if (panel.parentNode) panel.parentNode.removeChild(panel);
    if (styleEl.parentNode) styleEl.parentNode.removeChild(styleEl);
  };
})();
