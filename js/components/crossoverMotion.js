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
const B = { release: 0.16, floor: 0.34, rebound: 0.375, catch: 0.78 };   // fractions of one bounce

// Ball height through one bounce at the approved shape (catch at 190), then
// squeezed toward the floor for a lower version (like Knee-High pounds).
function ballY0(u) {
  const crest = 190, start = 194, cv = -100;
  if (u < B.release) return hermite(start, 207, 120, 160, u / B.release, B.release);
  if (u < B.floor) { const t = u - B.release; return 207 + 160 * t + (LOW - 207 - 160 * (B.floor - B.release)) * (t / (B.floor - B.release)) ** 2; }
  if (u < B.rebound) return LOW;
  if (u < B.catch) {
    const d = B.catch - B.rebound, t = (u - B.rebound) / d;
    return LOW + (2 * (crest - LOW) - cv * d) * t + (cv * d - (crest - LOW)) * t * t;
  }
  return hermite(crest, start, cv, 120, (u - B.catch) / (1 - B.catch), 1 - B.catch);
}

function holdWrist(bx, by, ang) {
  const [ox, oy] = HAND_POSES.B.ball, c = Math.cos(ang * DEG), s = Math.sin(ang * DEG);
  return { x: bx - (ox * c - oy * s), y: by - (ox * s + oy * c) };
}

export function createCrossover({ cycle, catchX, crest, posture, sway, angle, ready }) {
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
  // side a little above where the ball will come back, and meets it moving with it
  const e = 1e-3, r = B.release, c = 1 + B.catch;
  const w0 = holdAt(r), w0b = holdAt(r - e), w1 = holdAt(c), w1b = holdAt(c + e);
  const wr = { x: w1.x + ready.x, y: w1.y + ready.y };       // waiting spot
  // after the push the hand keeps moving a moment and eases to a stop (like the
  // approved pound), drifts to its waiting spot, then meets the ball with its speed
  const v0 = { x: (w0.x - w0b.x) / e, y: (w0.y - w0b.y) / e };   // leaves at the ball's speed (no hitch)
  const FOLLOW = 0.07, APPROACH = 0.42;
  const wl = { x: w0.x + v0.x * FOLLOW / 2, y: w0.y + v0.y * FOLLOW / 2 };
  const leftHand = (s) => {
    s = ((s % 2) + 2) % 2;
    const touching = s < r || s >= c;
    if (touching) return { wrist: holdAt(s), angle: angAt(s), touching };
    let wrist;
    if (s < r + FOLLOW) {
      const tau = s - r, f = tau - tau * tau / (2 * FOLLOW);
      wrist = { x: w0.x + v0.x * f, y: w0.y + v0.y * f };
    } else if (s < c - APPROACH) {
      // back toward the waiting spot: starts from rest, quick early, then a long
      // settle (speed peaks a quarter of the way; never a steady robotic glide)
      const q = clamp((s - r - FOLLOW) / (c - APPROACH - r - FOLLOW)), t = 1 - (1 - q) ** 4 * (1 + 4 * q);
      wrist = { x: mix(wl.x, wr.x, t), y: mix(wl.y, wr.y, t) };
    } else {
      const d = APPROACH, t = (s - (c - APPROACH)) / d;
      wrist = { x: hermite(wr.x, w1.x, 0, (w1b.x - w1.x) / e, t, d), y: hermite(wr.y, w1.y, 0, (w1b.y - w1.y) / e, t, d) };
    }
    return { wrist, angle: angAt(s), touching };
  };
  const arm = (h, react) => ({ wrist: h.wrist, handAngle: h.angle, handPose: "B", upperRange: [0, 50], elbowOut: 0.45 + 0.05 * react });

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
  angle: { push: 16, follow: 8, catch: 20 }, ready: { x: -3, y: -6 },
});
export const crossoverLow = createCrossover({
  cycle: 0.66, catchX: 34, crest: 216, posture: "deep", sway: 2.8,
  angle: { push: 16, follow: 8, catch: 20 }, ready: { x: -2, y: -4 },
});
