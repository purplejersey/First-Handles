// Camera, court spots and ball flight for the shot game (camera behind the shooter, facing the hoop).
//
// The court images are rendered by tools/scene/court_scene.py with the same camera:
//   --d 10 --f 300 --hc 3.8 --s 13 --feet 290 --ang <spot> --layer back|front
// "back" is everything but the hoop's front rim and front net; "front" is only those, drawn over the
// ball once it's beyond them, so a make drops into the net. A new court or hoop style = re-render
// both layers with the same camera (docs/LAYER_BOUNDS.md "Gear slots": scene swaps keep the camera).
//
// World units are feet: x to the right, y up, z away from the camera. The shooter stands at z = d.

import { BALL_R } from "./shotMotion.js";

export const CAM = { f: 300, d: 10, hc: 3.8, feet: 290, s: 13, w: 400, h: 300 };   // hc 3.8: room above the rim for the arc (Dec 3)
export const ART_UNITS_PER_FT = 58.5;                       // back puppet: 257 units head to floor = a 4.4 ft kid
export const K = CAM.f / CAM.d / ART_UNITS_PER_FT;           // puppet scale on screen
export const BALL_R_FT = BALL_R / ART_UNITS_PER_FT;          // so the flying ball is exactly the held ball's size
const YH = CAM.feet - (CAM.f * CAM.hc) / CAM.d;             // horizon

export const RIM = { x: 0, y: 10, z: CAM.d + CAM.s, r: 0.75 };
export const SPOTS = [
  { id: "lc", ang: -70, label: "Left corner" },
  { id: "lw", ang: -35, label: "Left wing" },
  { id: "top", ang: 0, label: "Top" },
  { id: "rw", ang: 35, label: "Right wing" },
  { id: "rc", ang: 70, label: "Right corner" },
];
export const courtLayer = (spot, layer) => new URL(`../../assets/scene/shot/${layer}_${spot}.webp`, import.meta.url).href;

/** World point -> screen [x, y, units per foot there]. */
export function project(x, y, z) {
  return [CAM.w / 2 + (CAM.f * x) / z, YH + (CAM.f * (CAM.hc - y)) / z, CAM.f / z];
}
/** The puppet's art frame (pelvis x 0, floor 258) -> world, at the shooter's depth. */
export function artToWorld(ax, ay) {
  return [ax / ART_UNITS_PER_FT, (258 - ay) / ART_UNITS_PER_FT, CAM.d];
}
/** Transform that puts the back puppet on the court. */
export const puppetTransform = () => `translate(${CAM.w / 2},${CAM.feet - 258 * K}) scale(${K})`;

const G = 32;                                                // ft/s^2

/**
 * Ball flight from the release point to a target near the rim.
 * result: "make" (through the centre), or a miss: "short" | "long" | "left" | "right"
 * Returns { dur, at(t) -> { x, y, z, spin } } with t in seconds since release.
 */
export function makeFlight(from, result = "make", apex = 12.5) {   // apex: the frame top is ~13.4 ft at mid-flight; higher leaves the screen (Dec 3)
  const miss = { make: [0, 0], short: [0, -1.05], long: [0, 1.0], left: [-1.0, 0], right: [1.0, 0] }[result] || [0, 0];
  const target = [RIM.x + miss[0], RIM.y, RIM.z + miss[1]];
  const up = Math.max(0.5, apex - from[1]), down = Math.max(0.3, apex - target[1]);
  const t1 = Math.sqrt((2 * up) / G), t2 = Math.sqrt((2 * down) / G), T = t1 + t2;   // to the rim's height
  const vy = G * t1;
  const vx = (target[0] - from[0]) / T, vz = (target[2] - from[2]) / T;
  const pre = (t) => ({ x: from[0] + vx * t, y: from[1] + vy * t - 0.5 * G * t * t, z: from[2] + vz * t });

  let after;
  if (result === "make") {
    // through the net (slowed by it), then a drop to the floor and a small bounce under the hoop
    const tn = 0.16, netDrop = 1.6;
    const bottom = { x: target[0] + vx * tn * 0.3, y: target[1] - netDrop, z: target[2] + vz * tn * 0.3 };
    const fall = Math.sqrt((2 * (bottom.y - BALL_R_FT)) / G);
    after = (t) => {
      if (t < tn) { const k = t / tn; return { x: target[0] + (bottom.x - target[0]) * k, y: target[1] - netDrop * k, z: target[2] + (bottom.z - target[2]) * k }; }
      t -= tn;
      if (t < fall) return { ...bottom, y: bottom.y - 0.5 * G * t * t };
      t -= fall;
      const v = G * fall * 0.45, b = v / G;                 // bounce: 45% back
      return { ...bottom, y: BALL_R_FT + Math.max(0, v * Math.min(t, 2 * b) - 0.5 * G * Math.min(t, 2 * b) ** 2) };
    };
    return { dur: T + tn + fall + (2 * G * fall * 0.45) / G, release: T, at: (t) => ({ ...(t < T ? pre(t) : after(t - T)), spin: t }), result };
  }
  // misses: off the rim, bouncing away from it and dropping to the floor
  // off the rim the ball kicks back toward the shooter (never into the board), long ones higher;
  // side misses kick out sideways (a long one bounced into the backboard and vanished, Dec 3)
  // (a weak kick fell back through the rim and read as a make: misses must clearly leave the hoop)
  const out = { short: [0.15, -1], long: [0.3, -1], left: [-1, -0.35], right: [1, -0.35] }[result];
  const hit = pre(T), bv = 11, bvy = result === "long" ? 8 : 5;
  const fall = (bvy + Math.sqrt(bvy * bvy + 2 * G * (hit.y - BALL_R_FT))) / G;
  after = (t) => {
    const tt = Math.min(t, fall);
    return { x: hit.x + out[0] * bv * tt * 0.6, y: Math.max(BALL_R_FT, hit.y + bvy * tt - 0.5 * G * tt * tt), z: hit.z + out[1] * bv * tt * 0.6 };
  };
  return { dur: T + fall + 0.2, release: T, at: (t) => ({ ...(t < T ? pre(t) : after(t - T)), spin: t }), result };
}
