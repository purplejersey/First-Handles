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

const arm = (ua, ul, fa, fl, h = 0, hp = "rest", hl = 1, ik = 0) => ({ u: [ua, ul], f: [fa, fl], h, hp, hl, ik });
// guide arm locked onto the ball's side (avatarBack.js poseBack: the hand's ball point on the ball)
const guide = (ua, ul, fa, fl, hp = "none", ik = 1, bend = 1) => ({ ...arm(ua, ul, fa, fl, 0, hp, 1, ik), bend });
const F = (n) => n / 60;          // Jon's frame labels (60 fps) as timing anchors
// hp: which hand shows (handsBack.js: set / release / follow on his right, guide on his left;
// "rest" = the painted hanging hand; "none" = hidden behind his body). hold: 0..1, how much the ball rides in his right hand
// (1 = at the hand's own anchor, so any ball style sits in his fingers) vs the keyed carry.

// Angles are written continuously (no jumps across +-180): a blend between two nearly equal
// directions written as -170 and 175 took the long way round and whipped the forearm a full turn
// (Jon, Dec 3: "the arms seem to flap around randomly"; check: tools/qa/back_motion.py). Each arm
// makes one clean move per phase: no waving back and forth.
//
// Arms that swing forward toward the hoop and up (or back down) use a negative 2D length: from behind
// the arm shortens to a point at the shoulder and grows the other way, flipped along its length (the
// right picture for a forward swing: its outer side stays outer). Swinging the angle round instead
// threw the elbow out sideways like a wing (back_motion, Dec 3).
// Jon's shot spec (Dec 3; target: his eight-pose sheet). Right-handed, camera straight behind him.
// One continuous motion from a two-handed gather at the right hip to a compact release above the
// right eyebrow; frame labels at 60 fps are the timing anchors (F(n)). Checks: back_motion.py spec.
//  0000-0016 gather and dip: both hands on the ball just in front of the right hip (hidden by his
//            body from behind; a sliver of orange beside the hip), elbows close to the ribs, hips and
//            knees bend together into a short dip
//  0016-0036 lift from the hip: the ball rises the instant the legs straighten, passing the right
//            ribs, chest and chin to the right eyebrow, behind his torso and head; the right elbow
//            comes forward (short on screen) and under the wrist; no stop at the set point
//  0036-0048 jump and release: heels up, off the floor, right arm extends up and slightly forward;
//            the left hand stays on the ball until the right elbow straightens, then opens; release
//            near the apex (F(46))
//  0048-0064 wrist flick and hold: forearm and fingers aimed at the hoop (into the screen): the hand
//            folds toward it, so from behind it shortens with the fingertips over the wrist (hl),
//            wrist above the elbow, upper arm by the ear; the left hand stays by the face, then
//            relaxes first; the shooting hand holds as the feet come down
//  0064-0096 land and recover: forefeet near the takeoff point, knees bend to absorb, right hand
//            still up at first contact, then the arm folds down as he straightens to a ready stance
export const GATHER = [];        // (kept for older callers: the shot is one motion now)

// Dec 3 review of shot_reel4: the legs finished the dip before the ball lifted (a knee bob, then an
// arm raise); take-off and landing looked like standing; the guide hand left the ball; the release
// hand stayed open. Keys from the revision brief: the ball rises with the hips from the bottom of the
// dip (F16 -> F20), heels peel (F32-F39), a readable flight (apex F49), release still rising (F45),
// compact flick drawing, forefeet first then compression (F61 -> F66). Checks: back_motion.py review,
// shot_handoff.py.
export const SHOT = [
  { t: F(0), guide: 1, pose: { drop: 0, squash: 1, heel: 0, stance: 0, armL: guide(6, 1, -80, 1.1), armR: arm(-8, 1, 15, .55, 0, "none") }, hold: 0, ball: [21, 126] },
  { t: F(8), pose: { drop: 9, kneeOut: 3, squash: .95 }, hold: 0, ball: [21, 133] },
  { t: F(16), guide: 2, pose: { drop: 20, kneeOut: 9, squash: .9, armL: guide(6, 1, -80, 1.1), armR: arm(-7, 1, 20, .6, 0, "none") }, hold: 0, ball: [21, 140] },
  // first push: four frames off the bottom, hips and ball are both already rising
  { t: F(20), pose: { drop: 15, kneeOut: 7, squash: .92, armR: arm(-8, .98, 35, .7, 0, "none") }, hold: 0, ball: [21, 128] },
  { t: F(26), guide: 3, pose: { drop: 8, kneeOut: 4, squash: .96, armL: guide(20, .85, -110, 1.05), armR: arm(-11, .8, 95, .85, 0, "none") }, hold: 0, ball: [20, 100] },
  { t: F(32), pose: { drop: 2, kneeOut: 1, squash: 1, heel: .5, armL: guide(60, .62, -130, 1, "none", 1, .25), armR: arm(-8, .25, 160, .6, 0, "none") }, hold: .3, ball: [17, 62] },
  { t: F(34), pose: { armL: guide(80, .7, -138, 1, "none", 1, -.2) } },
  { t: F(36), guide: 4, pose: { drop: 0, kneeOut: 0, heel: 1, lift: 0, armL: guide(100, .8, -145, 1, "guide", 1, -.6), armR: arm(5, -.3, 180, .55, 0, "set") }, hold: 1, ball: [18, 24] },
  { t: F(39), pose: { lift: 3, armL: guide(105, .95, -147, 1, "guide", 1, -1), armR: arm(5, -.45, 180, .65, 10, "set") }, hold: 1, ball: [19, 14] },
  { t: F(41), pose: { armL: guide(108, 1, -150, 1, "guide", 1, -1) } },
  // final push: the shooting hand takes over, the guide fingertips peel off the ball's side
  { t: F(42), pose: { lift: 10, squash: 1.01, stance: 0, armL: guide(190, .95, -135, .92, "guide", .5, -1), armR: arm(5, -.65, 180, .8, 20, "release") }, hold: 1, ball: [20, 0] },
  // release shortly before the apex, the arm still extending (an arm stopping at the release made the ball pop)
  { t: F(45), guide: 5, release: true, pose: { lift: 15, squash: 1.02, head: { drop: -1 }, armL: guide(178, .6, -146, .6, "guide", 0, -1), armR: arm(5, -.86, 180, .93, 22, "release") }, hold: 1, ball: [16, -18] },
  { t: F(48), guide: 6, pose: { lift: 16.5, stance: -2, armR: arm(4, -.95, 180, 1, 0, "flick") } },
  { t: F(49), pose: { armL: guide(179, .72, -180, .98, "guide", 0, -1) } },
  { t: F(52), pose: { lift: 15.5, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(53), pose: { armL: guide(180, .72, -180, 1, "guide", 0, -1) } },
  { t: F(56), pose: { lift: 9, stance: -1, head: { drop: 0 }, armL: guide(180, .72, -180, 1, "guide", 0, -1), armR: arm(4, -.96, 180, 1, 0, "flick") } },
  // forefeet first, then the heels settle as the hips keep sinking
  { t: F(60), pose: { armL: arm(181, 0.66, -180, 0.93, 0, "guide", 1.00), lift: 2.5, stance: 0, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(61), guide: 7, pose: { lift: 0, heel: 1, drop: 2, squash: 1, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(64), pose: { armL: arm(187, 0.52, -176, 0.68, 0, "guide", 1.00) } },
  { t: F(66), pose: { armL: arm(192, 0.42, -165, 0.50, 0, "guide", 0.84), drop: 16, kneeOut: 7, squash: .92, heel: 0, armR: arm(4, -.9, 172, .92, 0, "flick") } },
  // recovery: he rises out of the landing; the shooting arm lowers a beat behind the guide arm
  { t: F(67), pose: { armL: arm(195, 0.37, -158, 0.41, 0, "guide", 0.69) } },
  { t: F(68), pose: { armL: arm(199, 0.31, -149, 0.33, 0, "guide", 0.54) } },
  { t: F(69), pose: { armL: arm(205, 0.26, -139, 0.25, 0, "guide", 0.41) } },
  { t: F(70), pose: { armL: arm(214, 0.20, -129, 0.18, 0, "guide", 0.30) } },
  { t: F(71), pose: { armL: arm(228, 0.15, -117, 0.12, 0, "guide", 0.30) } },
  { t: F(72), pose: { armL: arm(252, 0.12, -106, 0.08, 0, "guide", 0.30) } },
  { t: F(73), pose: { armL: arm(287, 0.11, -93, 0.08, 0, "rest", 0.30) } },
  { t: F(74), pose: { armL: arm(317, 0.14, -81, 0.08, 0, "rest", 0.30) } },
  { t: F(75), pose: { armL: arm(336, 0.18, -69, 0.08, 0, "rest", 0.30), drop: 9, kneeOut: 4, squash: .96, armR: arm(0, -.4, 148, .65, 0, "flick") } },
  { t: F(76), pose: { armL: arm(347, 0.24, -56, 0.08, 0, "rest", 0.30) } },
  { t: F(77), pose: { armL: arm(355, 0.30, -45, 0.10, 0, "rest", 0.30) } },
  { t: F(78), pose: { armL: arm(360, 0.37, -33, 0.15, 0, "rest", 0.30) } },
  { t: F(79), pose: { armL: arm(364, 0.43, -23, 0.22, 0, "rest", 0.37) } },
  { t: F(80), pose: { armL: arm(368, 0.50, -13, 0.31, 0, "rest", 0.51) } },
  { t: F(84), pose: { armL: arm(377, 0.75, 14, 0.68, 0, "rest", 1.00) } },
  { t: F(85), pose: { drop: 3, kneeOut: 1, squash: .99, armR: arm(-9, .45, 45, .6) } },
  { t: F(88), pose: { armL: arm(382, 0.93, 18, 0.93, 0, "rest", 1.00) } },
  { t: F(90), pose: { drop: 1, armR: arm(-17, .85, -2, .85) } },
  { t: F(92), pose: { armL: arm(383, 1.00, 18, 1.00, 0, "rest", 1.00) } },
  { t: F(96), guide: 8, pose: { armL: arm(383, 1.00, 18, 1.00, 0, "rest", 1.00), drop: 0, kneeOut: 0, squash: 1, armR: arm(-22, 1, -18.7, 1) } },
];
export const RELEASE_T = SHOT.find((k) => k.release).t;
// keys out of time order sample garbage (an F50 key filed after F52 made the guide hand jerk out for
// a frame, Dec 3): refuse to load instead
for (const [name, ks] of Object.entries({ GATHER, SHOT })) ks.forEach((k, i) => {
  if (i && k.t <= ks[i - 1].t) throw new Error(`shotMotion: ${name} key ${i} (t ${(k.t * 60).toFixed(0)}) is not after key ${i - 1}`);
});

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
  // the ball and its hold weight fill the same way (copying froze the ball for two frames, then it
  // jumped 24 units, Dec 3); after the last key that has a ball, there is no held ball
  const withBall = keys.map((k, i) => (k.ball ? i : -1)).filter((i) => i >= 0);
  const lastBall = withBall[withBall.length - 1];
  keys.forEach((k, i) => {
    if (i > lastBall) { out[i].hold = 0; return; }
    const a = [...withBall].reverse().find((j) => j <= i), b = withBall.find((j) => j >= i);
    const f = a === b || a === undefined ? 0 : (k.t - keys[a].t) / (keys[b].t - keys[a].t);
    const A = keys[a ?? b], Bk = keys[b];
    out[i]["ball.0"] = A.ball[0] + (Bk.ball[0] - A.ball[0]) * f;
    out[i]["ball.1"] = A.ball[1] + (Bk.ball[1] - A.ball[1]) * f;
    out[i].hold = (A.hold ?? 0) + ((Bk.hold ?? 0) - (A.hold ?? 0)) * f;
  });
  return out;
}
// a key that doesn't mention an arm keeps that arm's hand (it used to reset to "rest", so a legs-only
// or guide-only key flashed the painted hand into view and broke the held ball's anchor, Dec 3)
const handAt = (keys, side, i) => {
  for (let j = i; j >= 0; j--) { const hp = keys[j].pose[`arm${side}`]?.hp; if (hp) return hp; }
  return "rest";
};
const cache = new WeakMap();
/** Pose (plus ball centre while held) at time t seconds into a key list. */
export function sampleKeys(keys, t, rest) {
  if (!cache.has(keys)) cache.set(keys, filled(keys, rest));
  const fk = cache.get(keys), ts = keys.map((k) => k.t), out = {};
  const chans = new Set(fk.flatMap((f) => Object.keys(f)));
  for (const ch of chans) {
    // a channel that stops (the held ball after its last key) only covers the keys that have it
    const idx = fk.map((f, i) => (ch in f ? i : -1)).filter((i) => i >= 0);
    if (t > ts[idx[idx.length - 1]] + 1e-9) continue;
    out[ch] = monotone(idx.map((i) => ts[i]), idx.map((i) => fk[i][ch]), t);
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
