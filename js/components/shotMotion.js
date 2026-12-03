// Jump shot for the bonus shot game, seen from behind (docs/BACK_VIEW.md).
//
// Keyframes traced from the 16 pose guides (art/source/back/sheetA.png, sheetB.png; "guide"
// is the panel number). Two parts, to fit hold-to-gather / release-to-shoot:
//   GATHER  plays while the player holds: dip, ball up to the set point, then waits there
//   SHOT    plays on release: jump, release, follow-through, land, recover
// Pose fields are documented in avatarBack.js poseBack(). Arm angles: + = toward screen
// left (his left arm rises through +90 to +180), - = toward screen right (his right, the
// shooting arm, rises through -90 to -180); len < 1 = the bone points toward the hoop.
// ball: centre in the art's frame (pelvis x 0, floor y 258); free after the release.

export const BALL_R = 19;          // same ball size as the drills (motions.js R), so every ball style fits both

const arm = (ua, ul, fa, fl, h = 0) => ({ u: [ua, ul], f: [fa, fl], h });

export const GATHER = [
  { t: 0.00, guide: 1, pose: { drop: 0, squash: 1, armL: arm(16, .93, -85, .66), armR: arm(-16, .93, 85, .66) }, ball: [0, 118] },
  { t: 0.28, guide: 3, pose: { drop: 26, kneeOut: 13, squash: .88, armL: arm(4, .9, -30, .55), armR: arm(-4, .9, 30, .55) }, ball: [0, 192] },
  { t: 0.50, guide: 5, pose: { drop: 3, kneeOut: 2, squash: .98, armL: arm(30, .85, -100, .75), armR: arm(-30, .85, 100, .75) }, ball: [0, 95] },
  { t: 0.62, guide: 6, pose: { drop: 0, kneeOut: 0, squash: 1, armL: arm(60, .8, -150, .45), armR: arm(-60, .8, 150, .45) }, ball: [0, 48] },
  { t: 0.72, guide: 7, pose: { armL: arm(60, .7, -140, .8), armR: arm(-55, .6, -170, .8) }, ball: [16, 40] },
  { t: 0.84, guide: 8, pose: { armL: arm(60, .5, -135, 1), armR: arm(-100, .3, -180, .9) }, ball: [31, 25] },
];

export const SHOT = [
  { t: 0.00, guide: 8, pose: { lift: 0, armL: arm(60, .5, -135, 1), armR: arm(-100, .3, -180, .9) }, ball: [31, 25] },
  { t: 0.12, guide: 10, pose: { lift: 10, squash: 1.01, armL: arm(100, .7, -160, .9), armR: arm(-140, .7, -178, .95) }, ball: [24, 2] },
  { t: 0.24, guide: 12, release: true, pose: { lift: 22, squash: 1.02, head: { drop: -1 }, armL: arm(130, .8, 175, .8), armR: arm(-165, .95, -180, 1, -50) }, ball: [14, -22] },
  { t: 0.36, guide: 13, pose: { lift: 22, squash: 1.02, head: { drop: -1 }, armL: arm(125, .8, 175, .8), armR: arm(-165, .95, -180, 1, -70) } },
  { t: 0.50, guide: 14, pose: { lift: 8, squash: 1, head: { drop: 0 }, armL: arm(55, .95, 45, .9), armR: arm(-165, .95, -180, .95, -70) } },
  { t: 0.68, guide: 15, pose: { lift: 0, drop: 10, kneeOut: 4, squash: .96, armL: arm(30, .95, 25, .95), armR: arm(-30, .9, -60, .6, 0) } },
  { t: 1.00, guide: 16, pose: { drop: 0, kneeOut: 0, squash: 1, stance: 2, armL: arm(23, 1, 18, 1), armR: arm(-22, 1, -18.7, 1) } },
];
export const RELEASE_T = SHOT.find((k) => k.release).t;

// ---------- sampling ----------
// Monotone cubic (Fritsch-Carlson) per number: smooth through every key, never overshoots,
// so a joint never swings past where the guide puts it.
function flatten(o, pre = "", out = {}) {
  for (const [k, v] of Object.entries(o)) {
    if (typeof v === "number") out[pre + k] = v;
    else if (Array.isArray(v)) v.forEach((x, i) => { out[`${pre}${k}.${i}`] = x; });
    else if (v && typeof v === "object") flatten(v, `${pre}${k}.`, out);
  }
  return out;
}
function unflatten(flat) {
  const out = {};
  for (const [path, v] of Object.entries(flat)) {
    const ks = path.split(".");
    let o = out;
    ks.forEach((k, i) => {
      if (i === ks.length - 1) { o[k] = v; return; }
      if (!(k in o)) o[k] = /^\d+$/.test(ks[i + 1]) ? [] : {};
      o = o[k];
    });
  }
  return out;
}
function monotone(ts, ys, t) {
  const n = ts.length;
  if (t <= ts[0]) return ys[0];
  if (t >= ts[n - 1]) return ys[n - 1];
  let i = 0; while (t > ts[i + 1]) i++;
  const d = (k) => (ys[k + 1] - ys[k]) / (ts[k + 1] - ts[k]);
  const m = (k) => {
    if (k === 0 || k === n - 1) return 0;              // ease out of the first key and into the last
    const a = d(k - 1), b = d(k);
    if (a * b <= 0) return 0;                          // a turning point: flat, no overshoot
    const h0 = ts[k] - ts[k - 1], h1 = ts[k + 1] - ts[k];
    const w1 = 2 * h1 + h0, w2 = h1 + 2 * h0;
    return (w1 + w2) / (w1 / a + w2 / b);              // weighted harmonic mean (Fritsch-Carlson)
  };
  const h = ts[i + 1] - ts[i], s = (t - ts[i]) / h;
  const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
  return h00 * ys[i] + h10 * h * m(i) + h01 * ys[i + 1] + h11 * h * m(i + 1);
}

// Every key carries the full pose (missing fields filled from the key before), so each
// channel has a value at every key.
function filled(keys, rest) {
  let prev = flatten(rest);
  return keys.map((k) => {
    const f = { ...prev, ...flatten(k.pose) };
    if (k.ball) { f["ball.0"] = k.ball[0]; f["ball.1"] = k.ball[1]; }
    prev = f;
    return f;
  });
}
const cache = new WeakMap();
/** Pose (plus ball centre while held) at time t seconds into a key list. */
export function sampleKeys(keys, t, rest) {
  if (!cache.has(keys)) cache.set(keys, filled(keys, rest));
  const fk = cache.get(keys), ts = keys.map((k) => k.t), out = {};
  for (const ch of Object.keys(fk[fk.length - 1])) {
    out[ch] = monotone(ts, fk.map((f) => f[ch] ?? fk[0][ch]), t);
  }
  const u = unflatten(out);
  const { ball, ...pose } = u;
  return { pose, ball };
}
