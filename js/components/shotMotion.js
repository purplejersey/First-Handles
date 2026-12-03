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

const arm = (ua, ul, fa, fl, h = 0, hp = "rest") => ({ u: [ua, ul], f: [fa, fl], h, hp });
// hp: which hand shows (handsBack.js: set / release / follow on his right, guide on his left;
// "rest" = the painted hanging hand; "none" = hidden behind his body). hold: 0..1, how much the ball rides in his right hand
// (1 = at the hand's own anchor, so any ball style sits in his fingers) vs the keyed carry.

// Angles are written continuously (no jumps across +-180): a blend between two nearly equal
// directions written as -170 and 175 took the long way round and whipped the forearm a full turn
// (Jon, Dec 3: "the arms seem to flap around randomly"; check: tools/qa/back_motion.py). Each arm
// makes one clean move per phase: no waving back and forth.
// While the ball is held in front of his belly and chest (guides 1-6) his hands are completely
// hidden by his body from behind: hp "none" (fingers peeking past the jersey's sides made hairline
// seams, Dec 3). They come into view above his shoulders as the ball rises to the set point.
export const GATHER = [
  { t: 0.00, guide: 1, pose: { drop: 0, squash: 1, armL: arm(6, 1, -55, .7, 0, "none"), armR: arm(-6, 1, -305, .7, 0, "none") }, hold: 0, ball: [0, 118] },
  { t: 0.28, guide: 3, pose: { drop: 26, kneeOut: 13, squash: .88, armL: arm(-3, .97, -30, .55, 0, "none"), armR: arm(3, .97, -330, .55, 0, "none") }, hold: 0, ball: [0, 192] },
  { t: 0.50, guide: 5, pose: { drop: 3, kneeOut: 2, squash: .98, armL: arm(30, .85, -100, 1.1, 0, "none"), armR: arm(-30, .85, -260, 1.1, 0, "none") }, hold: 0, ball: [0, 95] },
  { t: 0.62, guide: 6, pose: { drop: 0, kneeOut: 0, squash: 1, armL: arm(55, .7, -115, 1.15, 0, "none"), armR: arm(-50, .7, -215, 1.15, 0, "none") }, hold: 0, ball: [0, 48] },   // forearms reach in: hands hidden behind him (a short forearm left the hand lying on the elbow)
  { t: 0.72, guide: 7, pose: { armL: arm(62, .45, -120, 1, 0, "guide"), armR: arm(-62, .55, -176, .8, 0, "set") }, hold: .6, ball: [16, 40] },
  { t: 0.84, guide: 8, pose: { armL: arm(70, .3, -120, 1.1, 0, "guide"), armR: arm(-100, .3, -180, .9, 0, "set") }, hold: 1, ball: [31, 25] },
];

export const SHOT = [
  { t: 0.00, guide: 8, pose: { lift: 0, armL: arm(70, .3, -120, 1.1, 0, "guide"), armR: arm(-100, .3, -180, .9, 0, "set") }, hold: 1, ball: [31, 25] },
  { t: 0.12, guide: 10, pose: { lift: 10, squash: 1.01, armL: arm(140, .7, -175, 1, 0, "guide"), armR: arm(-140, .7, -180, .95, 30, "release") }, hold: 1, ball: [24, 2] },
  { t: 0.24, guide: 12, release: true, pose: { lift: 22, squash: 1.02, head: { drop: -1 }, armL: arm(140, .78, -185, .85, 0, "guide"), armR: arm(-165, .95, -180, 1, 30, "release") }, hold: 1, ball: [14, -22] },
  { t: 0.36, guide: 13, pose: { lift: 22, squash: 1.02, head: { drop: -1 }, armL: arm(135, .8, -190, .8, 0, "guide"), armR: arm(-166, .95, -181, 1, 0, "follow") } },
  { t: 0.50, guide: 14, pose: { lift: 8, squash: 1, head: { drop: 0 }, armL: arm(110, .85, -215, .85), armR: arm(-168, .95, -182, .95, 0, "follow") } },
  // the shooting arm comes down toward the hoop: from behind it folds inward behind his back
  // (covered by the jersey and head) and comes out hanging, one continuous turn, no flip, spread
  // over the landing so it never whips (back_motion: <= 18 deg per frame)
  { t: 0.58, pose: { lift: 2, armR: arm(-215, .45, -225, .55, 0, "follow") } },
  { t: 0.66, pose: { lift: 0, armR: arm(-285, .3, -295, .4) } },
  { t: 0.68, guide: 15, pose: { lift: 0, drop: 10, kneeOut: 4, squash: .96, armL: arm(35, .95, -320, .95), armR: arm(-300, .35, -310, .42) } },
  { t: 0.76, pose: { armR: arm(-345, .65, -360, .6) } },
  { t: 1.00, guide: 16, pose: { drop: 0, kneeOut: 0, squash: 1, stance: 2, armL: arm(23, 1, -342, 1), armR: arm(-382, 1, -378.7, 1) } },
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
const HAND_FADE = 0.05;      // s: the held ball glides from one hand's anchor to the next (the drawings swap at once)
// A key that leaves a field out gets it from the keys either side, in proportion to time (it used
// to copy the previous value, so an in-between key for one arm froze the other arm, which then
// snapped to catch up: back_motion, Dec 3). Before the first key that sets a field: the rest pose.
function filled(keys, rest) {
  const own = keys.map((k) => {
    const f = flatten(k.pose);
    for (const s of ["L", "R"]) delete f[`arm${s}.hp`];   // hand ids are not numbers: handled as steps
    return f;
  });
  const chans = new Set([...Object.keys(flatten(rest)), ...own.flatMap((f) => Object.keys(f))]);
  const r0 = flatten(rest);
  const out = keys.map(() => ({}));
  for (const ch of chans) {
    if (ch.endsWith(".hp")) continue;
    const set = own.map((f, i) => (ch in f ? i : -1)).filter((i) => i >= 0);
    keys.forEach((k, i) => {
      if (ch in own[i]) { out[i][ch] = own[i][ch]; return; }
      const a = [...set].reverse().find((j) => j < i), b = set.find((j) => j > i);
      if (a === undefined && b === undefined) out[i][ch] = r0[ch] ?? 0;
      else if (a === undefined) out[i][ch] = r0[ch] ?? own[b][ch];
      else if (b === undefined) out[i][ch] = own[a][ch];
      else out[i][ch] = own[a][ch] + (own[b][ch] - own[a][ch]) * (k.t - keys[a].t) / (keys[b].t - keys[a].t);
    });
  }
  let ball = null, hold = 0;
  keys.forEach((k, i) => {
    if (k.ball) ball = k.ball;
    hold = k.hold ?? hold;
    if (ball) { out[i]["ball.0"] = ball[0]; out[i]["ball.1"] = ball[1]; }
    out[i].hold = hold;
  });
  return out;
}
const handAt = (keys, side, i) => keys[i].pose[`arm${side}`]?.hp ?? "rest";
const cache = new WeakMap();
/** Pose (plus ball centre while held) at time t seconds into a key list. */
export function sampleKeys(keys, t, rest) {
  if (!cache.has(keys)) cache.set(keys, filled(keys, rest));
  const fk = cache.get(keys), ts = keys.map((k) => k.t), out = {};
  for (const ch of Object.keys(fk[fk.length - 1])) {
    out[ch] = monotone(ts, fk.map((f) => f[ch] ?? fk[0][ch]), t);
  }
  const u = unflatten(out);
  const { ball, hold, ...pose } = u;
  let i = 0; while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
  for (const s of ["L", "R"]) {
    const a = pose[`arm${s}`] || (pose[`arm${s}`] = {});
    a.hp = handAt(keys, s, i);
    a.hpFrom = i > 0 ? handAt(keys, s, i - 1) : a.hp;
    a.mix = Math.min(1, Math.max(0, (t - keys[i].t) / HAND_FADE));
  }
  return { pose, ball, hold };
}
