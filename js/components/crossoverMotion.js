// Level 4: Crossovers (Dec 1). Two versions, the same move:
//   High: standing taller, the ball comes up to the waist, a wide V hand to hand
//         (Lillard's "Front V's").
//   Low:  sitting deep, the ball comes up to the knee, a short quick V
//         ("low and controlled").
//
// One loop = two bounces:
//   1. The left hand (drawing B, on the ball's outer side) pushes it down and in.
//   2. It bounces once in front of him, between his feet (the bottom of the V).
//   3. The right hand (the same drawing, mirrored) catches it on its outer side,
//      gives with it, and pushes it back the same way.
// The bounce shape and the V are the approved In-and-Outs ones (each side of the
// V is a straight line; the ball's x follows its height along it). While a hand
// holds the ball, its wrist is solved from the ball through the drawing's own
// ball spot, so the fingers never slide. The right hand is computed as the left
// hand's mirror image (mirrored wrist and angle; the avatar mirrors its drawing).
import { HAND_POSES } from "./handPoses.js";
import { samplePosture } from "./postures.js";

const clamp = (x) => Math.max(0, Math.min(1, x));
const smooth = (x) => { const t = clamp(x); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const DEG = Math.PI / 180;
function hermite(a, b, va, vb, t, d) {
  return (2 * t ** 3 - 3 * t * t + 1) * a + (t ** 3 - 2 * t * t + t) * va * d
    + (-2 * t ** 3 + 3 * t * t) * b + (t ** 3 - t * t) * vb * d;
}

const LOW = 249;                    // ball center on the floor
// fractions of one bounce. Dec 2 (Jon: the catching hand was late): the hand now
// meets the ball partway up its rise (catch .62, not at the top) and rides it up
// to the top (.9) before the push back.
const B = { release: 0.16, floor: 0.34, rebound: 0.375, catch: 0.62, top: 0.9 };
const FREE_TOP = 0.78;              // where the free rise would have reached the catch height

// Ball height through one bounce at the approved shape (catch at 190), then
// squeezed toward the floor for a lower version (like Knee-High pounds).
function ballY0(u) {
  const crest = 190, start = 194, cv = -100;
  if (u < B.release) return hermite(start, 207, 120, 160, u / B.release, B.release);
  if (u < B.floor) { const t = u - B.release; return 207 + 160 * t + (LOW - 207 - 160 * (B.floor - B.release)) * (t / (B.floor - B.release)) ** 2; }
  if (u < B.rebound) return LOW;
  const d = FREE_TOP - B.rebound;
  const free = (uu) => { const t = (uu - B.rebound) / d; return LOW + (2 * (crest - LOW) - cv * d) * t + (cv * d - (crest - LOW)) * t * t; };
  if (u < B.catch) return free(u);
  // in the hand: rides up from the catch, slowing to a stop at the top, then
  // starts down into the push
  const yc = free(B.catch), vc = (free(B.catch + 1e-4) - yc) / 1e-4, top = crest - 2;
  if (u < B.top) return hermite(yc, top, vc, 0, (u - B.catch) / (B.top - B.catch), B.top - B.catch);
  return hermite(top, start, 0, 120, (u - B.top) / (1 - B.top), 1 - B.top);
}

function holdWrist(bx, by, ang) {
  const [ox, oy] = HAND_POSES.B.ball, c = Math.cos(ang * DEG), s = Math.sin(ang * DEG);
  return { x: bx - (ox * c - oy * s), y: by - (ox * s + oy * c) };
}

export function createCrossover({ cycle, catchX, crest, posture, sway, angle, ready, dip }) {
  const k = (LOW - crest) / (LOW - 190);
  const ballY = (u) => LOW + (ballY0(u) - LOW) * k;
  const legX = (y, top) => top * (LOW - y) / (LOW - crest);          // V bottom at x = 0, between his feet
  // bounce from the left catch spot to the right one (u: 0 -> 1)
  const ballAt = (u) => {
    const y = ballY(u);
    return { x: u < (B.floor + B.rebound) / 2 ? legX(y, -catchX) : legX(y, catchX), y };
  };
  // the ball over the whole loop (s: 0 -> 2 bounces); the second bounce is the mirror
  const ball = (s) => {
    s = ((s % 2) + 2) % 2;
    if (s < 1) return ballAt(s);
    const b = ballAt(s - 1); return { x: -b.x, y: b.y };
  };
  // the left hand's angle: follows through inward on the push, cocks back to catch
  const angAt = (s) => {
    s = ((s % 2) + 2) % 2;
    if (s < B.release) return mix(angle.push, angle.follow, smooth(s / B.release));
    const c = 1 + B.catch;
    if (s >= c) return mix(angle.catch, angle.push, smooth((s - c) / (2 - c)));
    return mix(angle.follow, angle.catch, smooth((s - B.release) / (c - B.release)));
  };
  const holdAt = (s) => { const b = ball(s); return holdWrist(b.x, b.y, angAt(s)); };
  // the left hand over the loop: holds from its catch (s = 1 + catch) through its
  // push (s < release); in between it leaves with the ball's speed, waits by its
  // side a little below and outside where it will meet the ball, and rises with it
  const e = 1e-3, r = B.release, c = 1 + B.catch;
  const w0 = holdAt(r), w0b = holdAt(r - e), w1 = holdAt(c), w1b = holdAt(c + e);
  const wr = { x: w1.x + ready.x, y: w1.y + ready.y };       // waiting spot, a little above the meet
  // Dec 2 (Jon: the catching hand was late): as the ball drops to the floor the
  // waiting hand sinks with it, then rises with it off the bounce and meets it
  // partway up (it reaches for the ball, never arrives just in time)
  const sFloor = 1 + B.floor, SINK = 0.24;
  // low point, timed with the bounce: on the ball's own incoming line below the
  // meet, far enough back that rising from rest to the ball's speed is a straight
  // path that only speeds up (no swing the wrong way first)
  const vb = { x: (w1b.x - w1.x) / e, y: (w1b.y - w1.y) / e }, vbl = Math.hypot(vb.x, vb.y) || 1;
  const reach = Math.max(dip, vbl * (c - sFloor) / 3);   // 3 = the shortest that never swings back
  const wd = { x: w1.x - vb.x / vbl * reach, y: w1.y - vb.y / vbl * reach };
  // after the push the hand keeps moving a moment and eases to a stop (like the
  // approved pound), heads back to its waiting spot, sinks, then rises to the ball
  const v0 = { x: (w0.x - w0b.x) / e, y: (w0.y - w0b.y) / e };   // leaves at the ball's speed (no hitch)
  const FOLLOW = 0.07;
  const wl = { x: w0.x + v0.x * FOLLOW / 2, y: w0.y + v0.y * FOLLOW / 2 };
  const leftHand = (s) => {
    s = ((s % 2) + 2) % 2;
    const touching = s < r || s >= c;
    if (touching) return { wrist: holdAt(s), angle: angAt(s), touching };
    let wrist;
    if (s < r + FOLLOW) {
      const tau = s - r, f = tau - tau * tau / (2 * FOLLOW);
      wrist = { x: w0.x + v0.x * f, y: w0.y + v0.y * f };
    } else if (s < sFloor - SINK) {
      // back toward the waiting spot: starts from rest, quick early, then a long
      // settle (speed peaks a quarter of the way; never a steady robotic glide)
      const q = clamp((s - r - FOLLOW) / (sFloor - SINK - r - FOLLOW)), t = 1 - (1 - q) ** 4 * (1 + 4 * q);
      wrist = { x: mix(wl.x, wr.x, t), y: mix(wl.y, wr.y, t) };
    } else if (s < sFloor) {
      // sinks with the falling ball, settling at the bounce
      const t = smooth((s - (sFloor - SINK)) / SINK);
      wrist = { x: mix(wr.x, wd.x, t), y: mix(wr.y, wd.y, t) };
    } else {
      // rises with the ball off the bounce and meets it moving with it
      const d = c - sFloor, t = (s - sFloor) / d;
      wrist = { x: hermite(wd.x, w1.x, 0, (w1b.x - w1.x) / e, t, d), y: hermite(wd.y, w1.y, 0, (w1b.y - w1.y) / e, t, d) };
    }
    return { wrist, angle: angAt(s), touching };
  };
  // armFront 1 (Dec 2, Jon: the arms slipped under the jersey and shorts): both
  // upper arms draw in front of the jersey and shorts below the strap line
  const arm = (h, react) => ({ wrist: h.wrist, handAngle: h.angle, handPose: "B", upperRange: [0, 50], elbowOut: 0.45 + 0.05 * react, armFront: 1 });

  return {
    cycle,
    ballRadius: 19,
    ballX: -catchX,
    floor: 258,
    ballFloor: 268,
    handPoses: true,
    twoHands: true,
    blendArm: true,
    bouncesPerCycle: 2,
    restPhase: 0,
    sample(p) {
      p = ((p % 1) + 1) % 1;
      const s = 2 * p, u = s % 1;
      const b = ball(s);
      const L = leftHand(s);
      const Rm = leftHand(s - 1);                   // the right hand = the left hand one bounce later, mirrored
      const touch = u >= B.floor && u < B.rebound ? Math.sin(Math.PI * (u - B.floor) / (B.rebound - B.floor)) ** 2 : 0;
      const react = (1 - Math.cos(2 * Math.PI * u)) / 2;   // the body gives with each push
      const base = samplePosture(posture, 0.8 * react);
      return {
        ball: { x: b.x, y: b.y, sx: 1 + 0.075 * touch, sy: 1 - 0.12 * touch, spin: 2 * p },
        touch,
        contact: L.touching,                        // the checker tests the left hand's grip
        near: clamp((b.y - crest) / (LOW - crest)),
        pose: {
          ...base,
          lean: sway * b.x / catchX,                // the shoulder on the ball's side dips with it
          hair: 0, cloth: 0,
          arms: {
            L: arm(L, react),
            R: { ...arm({ wrist: { x: -Rm.wrist.x, y: Rm.wrist.y }, angle: -Rm.angle }, react) },
          },
        },
      };
    },
  };
}

export const crossoverHigh = createCrossover({
  cycle: 1.0, catchX: 42, crest: 185, posture: "low", sway: 2.4,
  angle: { push: 16, follow: 8, catch: 20 }, ready: { x: -3, y: -3 }, dip: 8,
});
export const crossoverLow = createCrossover({
  cycle: 0.46, catchX: 25, crest: 224, posture: "deeper", sway: 2.8,
  angle: { push: 16, follow: 8, catch: 20 }, ready: { x: -2, y: -2 }, dip: 6,
});
