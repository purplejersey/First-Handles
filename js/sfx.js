// Sound effects for the shot game, made with Web Audio (no audio files): swish, rim, backboard,
// floor bounce, release whoosh, airball, meter tick / perfect ding, make sting, round fanfare.
// They follow the music switch (isMusicOn), like the drill's countdown beeps. Swappable: a real
// recording can replace any one of these later by name (Jon offered sound files, Dec 3).
//
//   const sfx = createSfx(); sfx.prepare()   // on the first tap (browsers start audio on a gesture)
//   sfx.play("rim", 0.8)                      // name, strength 0..1
//   sfx.destroy()

import { isMusicOn } from "./progress.js";

export function createSfx() {
  let ctx = null, master = null, noise = null;

  function ok() { return ctx && isMusicOn() && !document.hidden; }
  function noiseBuffer() {
    if (noise) return noise;
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return noise;
  }
  // a burst of filtered noise: type/freq of the filter, optional sweep to freq2
  function hiss({ at = 0, dur = 0.2, vol = 0.3, type = "bandpass", freq = 2000, freq2 = null, q = 1, attack = 0.005 }) {
    const t = ctx.currentTime + at, src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = noiseBuffer(); src.loop = true;
    f.type = type; f.Q.value = q; f.frequency.setValueAtTime(freq, t);
    if (freq2) f.frequency.exponentialRampToValueAtTime(freq2, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    src.connect(f); f.connect(g); g.connect(master);
    src.start(t, Math.random() * 0.5); src.stop(t + dur + 0.05);
  }
  // a tone with a fast attack and an exponential decay; optional pitch glide to f2
  function tone({ at = 0, f, f2 = null, dur = 0.2, vol = 0.2, type = "sine", attack = 0.004 }) {
    const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    o.connect(g); g.connect(master); o.start(t); o.stop(t + dur + 0.05);
  }

  const SOUNDS = {
    // the ball through the net: a quick rush of noise falling in pitch, then a soft flutter of cord
    swish(k = 1) {
      hiss({ dur: 0.32, vol: 0.32 * k, freq: 4200, freq2: 1300, q: 0.8, attack: 0.02 });
      hiss({ at: 0.05, dur: 0.22, vol: 0.12 * k, type: "highpass", freq: 6000, q: 0.5, attack: 0.03 });
    },
    // steel rim: inharmonic partials ringing short, a click on top; harder hits sound brighter
    rim(k = 1) {
      const base = 430 + 120 * Math.random();
      [[1, 0.22, 0.32], [2.76, 0.12, 0.2], [5.4, 0.07, 0.12], [8.93, 0.04, 0.08]].forEach(([m, v, d]) =>
        tone({ f: base * m, dur: d * (0.6 + 0.6 * k), vol: v * (0.5 + 0.5 * k), type: m === 1 ? "triangle" : "sine", attack: 0.002 }));
      hiss({ dur: 0.05, vol: 0.25 * k, type: "highpass", freq: 3000, q: 0.7, attack: 0.001 });
    },
    // backboard: a wooden thump with a short glassy ring
    board(k = 1) {
      tone({ f: 150, f2: 90, dur: 0.18, vol: 0.4 * k, type: "sine", attack: 0.002 });
      hiss({ dur: 0.09, vol: 0.22 * k, freq: 900, q: 1.2, attack: 0.001 });
      tone({ f: 1850, dur: 0.12, vol: 0.05 * k, type: "sine" });
    },
    // basketball on the court: a deep short thud, quieter each bounce
    floor(k = 1) {
      tone({ f: 105, f2: 62, dur: 0.12, vol: 0.5 * k, type: "sine", attack: 0.002 });
      hiss({ dur: 0.05, vol: 0.12 * k, type: "lowpass", freq: 700, q: 0.7, attack: 0.001 });
    },
    release() { hiss({ dur: 0.18, vol: 0.08, freq: 900, freq2: 2400, q: 0.9, attack: 0.04 }); },
    airball() { tone({ f: 220, f2: 110, dur: 0.45, vol: 0.18, type: "triangle", attack: 0.02 }); tone({ at: 0.18, f: 165, f2: 82, dur: 0.45, vol: 0.14, type: "triangle", attack: 0.02 }); },
    tick() { tone({ f: 1320, dur: 0.05, vol: 0.06, type: "square", attack: 0.002 }); },
    perfect() { tone({ f: 1568, dur: 0.18, vol: 0.12, type: "sine" }); tone({ f: 2349, dur: 0.22, vol: 0.06, type: "sine" }); },
    // a make: two rising notes (a swish adds a third)
    make(k = 1) {
      tone({ f: 659, dur: 0.16, vol: 0.14, type: "triangle" });
      tone({ at: 0.09, f: 988, dur: 0.22, vol: 0.14, type: "triangle" });
      if (k > 0.9) tone({ at: 0.18, f: 1319, dur: 0.3, vol: 0.12, type: "triangle" });
    },
    miss() { tone({ f: 330, f2: 247, dur: 0.22, vol: 0.08, type: "triangle", attack: 0.01 }); },
    fanfare(stars = 1) {
      const notes = [523, 659, 784, 1047].slice(0, 2 + Math.min(2, stars));
      notes.forEach((f, i) => tone({ at: i * 0.12, f, dur: 0.32, vol: 0.16, type: "triangle" }));
    },
  };

  return {
    prepare() {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      try {
        if (!ctx) { ctx = new AC(); master = ctx.createGain(); master.gain.value = 0.9; master.connect(ctx.destination); }
        ctx.resume().catch(() => {});
      } catch { /* the game works silently if Web Audio is blocked */ }
    },
    play(name, k = 1) {
      if (!ok() || !SOUNDS[name]) return;
      try { SOUNDS[name](Math.max(0.15, Math.min(1, k))); } catch { /* never break the game for a sound */ }
    },
    destroy() { ctx?.close().catch(() => {}); ctx = null; },
  };
}
