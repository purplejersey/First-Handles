// Level 4: One-Hand In-and-Outs (front V), Nov 28.
//
// One loop = two bounces with the same hand:
//   1. OUTSIDE (by his foot): hand B on the ball's outer side pushes it down and in.
//   2. In the air the hand travels in and the forearm rolls over: B -> C -> D -> E.
//   3. INSIDE (arm crossed in front of him, wrist bent): hand E, thumb down and
//      palm out, catches the ball on its inner side and pushes it back out.
//   4. In the air the hand travels out and rolls back: E -> D -> C -> B.
// Each bounce lands at the bottom of the V, between the two catch spots.
//
// The motion places the wrist and the hand angle directly (arm.wrist,
// arm.handAngle, arm.handPose); while touching, the wrist is solved from the ball
// through the hand's own ball offset (HAND_POSES), so the fingers never slide.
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

// ---- tunables (rig units, degrees, fractions of one bounce) ----
export const IN_OUT = {
  cycle: 1.1,                 // seconds per loop (two bounces), slower than Pounds for learning
  outX: -42, inX: 4,          // ball center at the outside and inside catches (Nov 29: crosses further in)
  bottomX: -10,               // where each bounce lands: the bottom of the V, between his feet
  crest: 190, start: 194,     // ball center at the catch / where the push starts after the give
  low: 249,                   // ball center on the floor (ball bottom at the bounce line)
  release: 0.16, floor: 0.34, rebound: 0.375, catch: 0.78,
  catchVelocity: -100,        // ball still rising when the hand meets it
  elbowOut: { out: 0.45, in: 0.8 },
  upperRange: [0, 50],       // upper arm angle limits (deg, + = elbow out); painted at 35 (Nov 30)
  frontFrom: -30, frontSpan: 14,   // bicep goes in front of the jersey as the wrist passes inside the shoulder (x -22)  // elbow swing (0.35 = the rig's usual): more when reaching across
  // hand angle (deg, absolute) at each pose; the painted wrist bend comes with the drawing
  angle: { B: 14, C: 2, D: -10, E: -26 },   // E: wrist curved down a little at the innermost point
  // when the hand switches drawings, as a fraction of each bounce's flight
  rollIn: [0.22, 0.45, 0.68],   // B->C, C->D, D->E on the way in
  rollOut: [0.32, 0.55, 0.78],  // E->D, D->C, C->B on the way out
};

const T = IN_OUT;

// ball height through one bounce (u: 0 -> 1), the same shape as One-Hand Pounds
function ballY(u) {
  const { release, floor, rebound, catch: rc, crest, start, low, catchVelocity: cv } = T;
  if (u < release) return hermite(start, 207, 120, 160, u / release, release);
  if (u < floor) { const t = u - release; return 207 + 160 * t + (low - 207 - 160 * (floor - release)) * (t / (floor - release)) ** 2; }
  if (u < rebound) return low;
  if (u < rc) {
    const d = rc - rebound, t = (u - rebound) / d;
    return low + (2 * (crest - low) - cv * d) * t + (cv * d - (crest - low)) * t * t;
  }
  return hermite(crest, start, cv, 120, (u - rc) / (1 - rc), 1 - rc);
}

// ball x through one bounce from `a` to `b` (Nov 29: a fluid V). Each side of
// the V is a straight line from the bounce spot (bottomX, low) up to its catch
// spot (a or b, crest), and the ball's x simply follows its height along that
// line: straight legs, a crisp bounce at the bottom, and a smooth turn at the
// top where the ball reverses in the hand (it rises a touch above the catch
// spot, so it runs a touch past it on the same line).
function legX(y, top) {
  return T.bottomX + (top - T.bottomX) * (T.low - y) / (T.low - T.crest);
}
function ballX(u, a, b) {
  const y = ballY(u);
  return u < (T.floor + T.rebound) / 2 ? legX(y, a) : legX(y, b);
}

// wrist position that puts this hand's ball spot on the ball
function holdWrist(bx, by, pose, ang) {
  const [ox, oy] = HAND_POSES[pose].ball, c = Math.cos(ang * DEG), s = Math.sin(ang * DEG);
  return { x: bx - (ox * c - oy * s), y: by - (ox * s + oy * c) };
}

// which drawing is showing during a bounce, and the hand angle
function poseAt(u, inward) {
  const { release, catch: rc } = T;
  const seq = inward ? ["B", "C", "D", "E"] : ["E", "D", "C", "B"];
  const marks = inward ? T.rollIn : T.rollOut;
  if (u < release) return seq[0];
  if (u >= rc) return seq[3];
  const f = (u - release) / (rc - release);
  let i = 0;
  while (i < 3 && f >= marks[i]) i++;
  return seq[i];
}
function angleAt(u, inward) {
  const { release, catch: rc } = T;
  const a0 = inward ? T.angle.B : T.angle.E, a1 = inward ? T.angle.E : T.angle.B;
  if (u < release) return a0;
  if (u >= rc) return a1;
  return mix(a0, a1, smooth((u - release) / (rc - release)));
}

function bounce(u, inward) {
  const a = inward ? T.outX : T.inX, b = inward ? T.inX : T.outX;
  const x = ballX(u, a, b), y = ballY(u);
  const touching = u < T.release || u >= T.catch;
  const pose = poseAt(u, inward), handAngle = angleAt(u, inward);
  let wrist;
  if (touching) wrist = holdWrist(x, y, pose, handAngle);
  else {
    // in the air: the wrist leaves with the ball's speed and meets the ball,
    // already in the catching hand's spot, with the ball's speed
    const e = 1e-3, r = T.release, c = T.catch;
    const w0 = holdWrist(ballX(r, a, b), ballY(r), inward ? "B" : "E", angleAt(r, inward));
    const w0b = holdWrist(ballX(r - e, a, b), ballY(r - e), inward ? "B" : "E", angleAt(r - e, inward));
    const w1 = holdWrist(ballX(c, a, b), ballY(c), inward ? "E" : "B", angleAt(c, inward));
    const w1b = holdWrist(ballX(c + e, a, b), ballY(c + e), inward ? "E" : "B", angleAt(c + e, inward));
    const t = (u - r) / (c - r), d = c - r;
    wrist = {
      x: hermite(w0.x, w1.x, (w0.x - w0b.x) / e * 0.4, (w1b.x - w1.x) / e, t, d),
      y: hermite(w0.y, w1.y, (w0.y - w0b.y) / e * 0.4, (w1b.y - w1.y) / e, t, d),
    };
  }
  return { x, y, touching, pose, handAngle, wrist };
}

export const inOutMotion = {
  cycle: T.cycle,
  ballRadius: 19,
  ballX: T.outX,
  floor: 258,
  ballFloor: 268,
  handPoses: true,
  blendArm: true,             // elbow cap + shoulder-cap arm (the arm bends a lot here)
  bouncesPerCycle: 2,
  restPhase: 0,
  sample(p) {
    p = ((p % 1) + 1) % 1;
    const inward = p < 0.5;
    const u = inward ? p * 2 : p * 2 - 1;
    const b = bounce(u, inward);
    const touch = u >= T.floor && u < T.rebound ? Math.sin(Math.PI * (u - T.floor) / (T.rebound - T.floor)) ** 2 : 0;
    const react = (1 - Math.cos(2 * Math.PI * u)) / 2;     // the body gives a little with each push
    return {
      ball: { x: b.x, y: b.y, sx: 1 + 0.075 * touch, sy: 1 - 0.12 * touch, spin: 2 * p },
      touch,
      contact: b.touching,       // hand on the ball (the checker tests the grip)
      near: clamp((b.y - T.crest) / (T.low - T.crest)),
      pose: {
        ...samplePosture("low", 0.8 * react),
        hair: 0, cloth: 0,
        arms: {
          L: { wrist: b.wrist, handAngle: b.handAngle, handPose: b.pose,
            // the bicep comes in front of the jersey as the arm reaches across
            armFront: smooth((b.wrist.x - T.frontFrom) / T.frontSpan),
            upperRange: T.upperRange,
            elbowOut: mix(T.elbowOut.out, T.elbowOut.in, smooth((b.x - T.outX) / (T.inX - T.outX))) },
          R: { upper: -27 + 1.4 * react, fore: -3 - 2 * react, hand: 2 },
        },
      },
    };
  },
};
