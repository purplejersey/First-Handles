// Camera, court spots and ball flight for the shot game (camera behind the shooter, facing the hoop).
//
// The court images are rendered by tools/scene/court_scene.py with the same camera, per spot:
//   --d 10 --f 300 --hc 3.8 --feet 290 --ang <spot.ang> --s <spot.s> --layer back|front
//   (tools/scene/render_shot_spots.py does all five)
// "back" is everything but the hoop's front rim and front net; "front" is only those, drawn over the
// ball once it's beyond them, so a make drops into the net. A new court or hoop style = re-render
// both layers with the same camera (docs/LAYER_BOUNDS.md "Gear slots": scene swaps keep the camera).
//
// World units are feet: x to the right, y up, z away from the camera. The shooter stands at z = d.

import { BALL_R } from "./shotMotion.js";

export const CAM = { f: 300, d: 10, hc: 3.8, feet: 290, w: 400, h: 300 };   // hc 3.8: room above the rim for the arc (Dec 3)
export const ART_UNITS_PER_FT = 58.5;                       // back puppet: 257 units head to floor = a 4.4 ft kid
export const K = CAM.f / CAM.d / ART_UNITS_PER_FT;           // puppet scale on screen
export const BALL_R_FT = BALL_R / ART_UNITS_PER_FT;          // so the flying ball is exactly the held ball's size
const YH = CAM.feet - (CAM.f * CAM.hc) / CAM.d;             // horizon

// Where he shoots from, on the court (feet from the rim's centre: x = his right, z = toward the
// free-throw line). Jon (Dec 3): behind the foul line, lined up with different spots of the key,
// and behind the 3-point line. NBA lines as drawn: free-throw line 13.75 ft, key 16 ft wide
// (lane lines x +-8), arc 23.75 ft. The camera stays behind him facing the rim, so each spot is
// rendered at its own angle and distance (court_scene.py --ang --s).
const FT_BACK = 13.75 + 1.5, ARC_BACK = 25;
const spot = (id, label, x, z) => ({ id, label, x, z, ang: Math.round((Math.atan2(x, z) * 180) / Math.PI * 10) / 10, s: Math.round(Math.hypot(x, z) * 100) / 100 });
export const SPOTS = [
  spot("ftc", "Free-throw line", 0, FT_BACK),
  spot("lel", "Left elbow", -8, FT_BACK),
  spot("rel", "Right elbow", 8, FT_BACK),
  spot("l3", "Left three", -8, Math.sqrt(ARC_BACK ** 2 - 64)),
  spot("r3", "Right three", 8, Math.sqrt(ARC_BACK ** 2 - 64)),
];
export const spotById = (id) => SPOTS.find((p) => p.id === id) || SPOTS[0];
/** The rim in world space for a spot (straight ahead of the camera). */
export const rimFor = (sp) => ({ x: 0, y: 10, z: CAM.d + sp.s, r: 0.75 });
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
const FLOOR = BALL_R_FT;                                     // ball centre on the floor
const REST = 0.5;                                            // floor bounce: half the speed back

// Results. Makes: swish (clean), rimin (front rim, pop, drops in), bank (off the board, in).
// Misses: short (front rim brick), long (back iron), left / right (rim out), rattle (front rim, back
// rim, out), board (backboard brick), airball (touches nothing). "make" = swish (older callers).
export const MAKES = ["swish", "rimin", "bank"];
export const MISSES = ["short", "long", "left", "right", "rattle", "board", "airball"];
export const isMake = (r) => r === "make" || MAKES.includes(r);

// a ballistic path made of arcs: each arc starts at p with velocity v; contacts are events
function arcs() {
  const list = [], events = [];
  let t = 0;
  const api = {
    list, events,
    get t() { return t; },
    add(p, v, dur, ev) { list.push({ t0: t, p, v, dur }); t += dur; if (ev) events.push({ t, ...ev }); return api.end(); },
    end() { const a = list[list.length - 1]; return a ? posAt(a, a.dur) : null; },
    vel() { const a = list[list.length - 1]; return { x: a.v.x, y: a.v.y - G * a.dur, z: a.v.z }; },
    // a straight, slowed segment (through the net): from p to q over dur, gravity off
    line(p, q, dur, ev) { list.push({ t0: t, p, q, dur }); t += dur; if (ev) events.push({ t, ...ev }); return q; },
    at(tt) {
      const a = list.find((x) => tt < x.t0 + x.dur) || list[list.length - 1];
      // before the first arc (negative t): the arc traced back in time (the ball rolling off the
      // fingertips onto its path uses it)
      return posAt(a, a === list[0] ? Math.min(tt - a.t0, a.dur) : Math.min(Math.max(tt - a.t0, 0), a.dur));
    },
  };
  return api;
}
function posAt(a, u) {
  if (a.q) { const k = u / a.dur; return { x: a.p.x + (a.q.x - a.p.x) * k, y: a.p.y + (a.q.y - a.p.y) * k, z: a.p.z + (a.q.z - a.p.z) * k }; }
  return { x: a.p.x + a.v.x * u, y: a.p.y + a.v.y * u - 0.5 * G * u * u, z: a.p.z + a.v.z * u };
}
// time for a ball at height y moving up at vy to fall to height y1
const fallTime = (y, vy, y1) => (vy + Math.sqrt(Math.max(0, vy * vy + 2 * G * (y - y1)))) / G;

// from p with velocity v: fall to the floor, then bounce twice (events "floor"), then roll a little
function toFloor(A, p, v, bounces = 2, damp = 0.7) {
  let pos = p, vel = v;
  const d = fallTime(pos.y, vel.y, FLOOR);
  pos = A.add(pos, vel, d, { type: "floor", strength: Math.min(1, Math.abs(vel.y - G * d) / 22) });
  let vy = Math.abs(vel.y - G * d) * REST;
  for (let i = 0; i < bounces; i++) {
    const db = (2 * vy) / G;
    vel = { x: vel.x * damp, y: 0, z: vel.z * damp };
    pos = A.add(pos, { x: vel.x, y: vy, z: vel.z }, db, { type: "floor", strength: Math.min(1, vy / 22) });
    vy *= REST;
  }
  A.line(pos, { x: pos.x + vel.x * 0.18, y: FLOOR, z: pos.z + vel.z * 0.18 }, 0.35);      // rolls to a stop
}

/**
 * Ball flight from the release point (world feet) for a result (above) at a spot.
 * Returns { dur, release (s to the first contact), at(t) -> { x, y, z, spin }, events: [{ t, type:
 * "rim" | "board" | "net" | "floor", strength }], result, made }. t: seconds since release.
 */
export function makeFlight(from, result = "make", sp = SPOTS[0]) {
  if (result === "make") result = "swish";
  const RIM = rimFor(sp), BOARD_Z = RIM.z + 1.25, R = RIM.r;
  // a longer shot arcs higher; capped so the ball stays on screen at mid-flight (it left the top, Dec 3)
  const zMid = (from[2] + RIM.z) / 2, top = CAM.hc + (YH / CAM.f) * zMid - BALL_R_FT - 0.6;
  const apex = Math.min(11.5 + 0.1 * sp.s, top);
  // where the arc first arrives (rim height unless said otherwise)
  const aim = {
    swish: [0, 0], rimin: [0, -0.62], bank: [0.35, 0], short: [0, -1.05], long: [0, 1.0], left: [-1.0, 0], right: [1.0, 0],
    rattle: [0.1, -0.66], board: [-0.45, 0], airball: [0, -2.6],
  }[result] || [0, 0];
  let target = { x: RIM.x + aim[0], y: RIM.y, z: RIM.z + aim[1] };
  if (result === "bank" || result === "board") target = { x: RIM.x + aim[0], y: result === "bank" ? 11.1 : 11.9, z: BOARD_Z - BALL_R_FT };
  if (result === "airball") target.y = RIM.y - 1.6;
  const up = Math.max(0.5, apex - from[1]), down = Math.max(0.3, apex - target.y);
  const t1 = Math.sqrt((2 * up) / G), t2 = Math.sqrt((2 * down) / G), T = t1 + t2;
  const v0 = { x: (target.x - from[0]) / T, y: G * t1, z: (target.z - from[2]) / T };
  const A = arcs();
  const start = { x: from[0], y: from[1], z: from[2] };
  const firstHit = { swish: "net", bank: "board", board: "board", airball: null }[result];
  let p = A.add(start, v0, T, { type: firstHit === undefined ? "rim" : firstHit, strength: 1 });
  let made = isMake(result);
  const hoopCentre = { x: RIM.x, y: RIM.y, z: RIM.z };
  // through the net (slowed), then down to the floor under the hoop
  const throughNet = (q, ev = { type: "net", strength: 0.8 }) => {
    const bottom = { x: q.x, y: q.y - 1.6, z: q.z + 0.05 };
    A.line(q, bottom, 0.16, ev.type === "net" ? null : null);
    if (ev.type !== "net") A.events.push({ t: A.t - 0.16, ...ev });
    toFloor(A, bottom, { x: 0, y: -3, z: 0.2 });
  };
  switch (result) {
    case "swish":
      throughNet(p, { type: "net-done", strength: 0 });
      break;
    case "rimin": {                                    // front rim, small pop, drops through the middle
      const d = 0.34, vz = (hoopCentre.z - p.z) / d, vy = (G * d) / 2 - 0.2 / d;
      p = A.add(p, { x: (hoopCentre.x - p.x) / d, y: vy, z: vz }, d, { type: "net", strength: 0.55 });
      throughNet({ ...p, x: hoopCentre.x, z: hoopCentre.z }, { type: "net-done", strength: 0 });
      break;
    }
    case "bank": {                                     // off the board, down into the rim
      const d = 0.26, q = { x: hoopCentre.x + 0.1, y: RIM.y, z: hoopCentre.z };
      const v = { x: (q.x - p.x) / d, y: (q.y - p.y + 0.5 * G * d * d) / d, z: (q.z - p.z) / d };
      p = A.add(p, v, d, { type: "net", strength: 0.7 });
      throughNet(p, { type: "net-done", strength: 0 });
      break;
    }
    case "rattle": {                                   // front rim, up and over to the back rim, out the side
      const d = 0.4, back = { x: RIM.x + 0.25, y: RIM.y, z: RIM.z + R - 0.05 };
      const v = { x: (back.x - p.x) / d, y: (back.y - p.y + 0.5 * G * d * d) / d, z: (back.z - p.z) / d };
      p = A.add(p, v, d, { type: "rim", strength: 0.6 });
      toFloor(A, p, { x: 6.5, y: 5, z: -4 });
      break;
    }
    case "board": {                                    // off the board, down onto the front of the rim, out
      const d = 0.3, q = { x: p.x * 0.6, y: RIM.y, z: RIM.z - R + 0.1 };
      const v = { x: (q.x - p.x) / d, y: (q.y - p.y + 0.5 * G * d * d) / d, z: (q.z - p.z) / d };
      p = A.add(p, v, d, { type: "rim", strength: 0.8 });
      toFloor(A, p, { x: -3, y: 6, z: -7 });
      break;
    }
    case "airball": {
      const v = A.vel();
      toFloor(A, p, v, 2, 0.35);
      break;
    }
      break;
    default: {
      // off the rim the ball kicks back toward the shooter (never into the board), long ones higher;
      // side misses kick out sideways (a long one bounced into the backboard and vanished, Dec 3)
      // (a weak kick fell back through the rim and read as a make: misses must clearly leave the hoop)
      const out = { short: [0.15, -1], long: [0.3, -1], left: [-1, -0.35], right: [1, -0.35] }[result] || [0.15, -1];
      const bv = 11 * 0.6, bvy = result === "long" ? 8 : 5;
      toFloor(A, p, { x: out[0] * bv, y: bvy, z: out[1] * bv });
    }
  }
  const events = A.events.filter((e) => e.type && e.type !== "net-done").sort((a, b) => a.t - b.t);
  return { dur: A.t, release: T, at: (t) => ({ ...A.at(t), spin: t }), events, result, made };
}
