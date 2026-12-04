// From-behind puppet for the shot game (camera behind the player, facing the hoop).
//
// Same idea as the front puppet (avatar.js): one painted figure (art/source/back/rig_v2.png)
// cut into pieces by tools/avatar/cut_back.py, each piece hung on its joint. Everything
// that can change is drawn by code or swapped, never painted in:
//   - team colors: recolor masks (jersey = R, trim = G), same engine as the front
//   - number: jerseyNumber.js, the same block numerals as the player card and front view
//   - name: the app's display font, printed across the shoulder blades
//   - ball: the `slot` markup (any unlockable ball style), drawn behind everything
//
// Layer order (docs/BACK_VIEW.md): the ball is furthest from the camera, then the arms
// (they reach forward, away from us), head, legs, shorts, and the jersey on top, so the
// collar covers the neck and the armhole straps cover the tops of the arms.

import { PIECES_BACK as P, BACK_BODY as B, BACK_PRINT, RECOLOR_REFS_BACK, BACK_JOINTS } from "./puppetRigBack.js";
import { jerseyNumberSVG } from "./jerseyNumber.js";
import { recolorImage, recoloredNow, decodeImage, teamColors } from "./recolor.js";
import { HANDS_BACK as HANDS_PAINTED } from "./handsBack.js";
import { HANDS_BACK_DERIVED } from "./handsBackDerived.js";
// painted hands plus hands derived from them (same registration), e.g. the dribble hand (Dec 3)
const HANDS_BACK = { ...HANDS_PAINTED, ...HANDS_BACK_DERIVED };

const ASSET = (name) => new URL(`../../assets/avatar/back/${name}.webp`, import.meta.url).href;

// Which joint each piece hangs on.
const PIVOT = { head: "neck", torso: "pelvis", hips: "pelvis", pitL: "pelvis", pitR: "pelvis" };
for (const s of ["L", "R"]) {
  Object.assign(PIVOT, {
    ["upper" + s]: "sh" + s, ["fore" + s]: "el" + s, ["hand" + s]: "wr" + s,
    ["thigh" + s]: "hip" + s, ["shin" + s]: "kn" + s, ["foot" + s]: "an" + s,
  });
}

export const BACK_ORDER = [
  "pitL", "pitR",                     // side of the body at the armpits (rides on the torso, under the arms)
  "upperL", "upperR", "foreL", "foreR", "handL", "handR",
  "head",
  "thighL", "thighR", "shinL", "shinR", "footL", "footR",
  "hips", "torso",
];

// Gear slots: an empty layer for every future add-on, inside the piece it moves with, so it
// poses for free. Gear art is drawn in that piece's own art frame (same x/y/w/h as the piece
// image), e.g. paint a headband over head.webp's canvas. "under" draws before the piece's
// image, "over" after it, in the order listed; "replace" swaps the piece image itself.
// Rules per slot (hem lines, edges, bounds) live in docs/BACK_VIEW.md "Gear slots".
export const GEAR_SLOTS = {
  head: { over: ["headband"] },
  torso: { under: ["undershirt"], over: ["print", "jerseyPatch"] },   // print = name + number
  upperL: { over: ["armSleeveUpperL", "undershirtSleeveL"] },          // the jersey strap covers the tops
  upperR: { over: ["armSleeveUpperR", "undershirtSleeveR"] },
  foreL: { over: ["armSleeveForeL", "wristbandL"] },
  foreR: { over: ["armSleeveForeR", "wristbandR"] },
  thighL: { over: ["legSleeveThighL"] },                                // art starts below the shorts hem
  thighR: { over: ["legSleeveThighR"] },
  shinL: { over: ["legSleeveShinL", "socksL"] },                        // socks over the sleeve at the ankle
  shinR: { over: ["legSleeveShinR", "socksR"] },
  footL: { replace: "shoesL" },                                          // a shoe style swaps the foot art
  footR: { replace: "shoesR" },
};
// Whole-figure slots: "ball" is behind the body (further from the camera than he is).
// The back body came out slightly bigger than the front's (jersey +17%), so the head is scaled
// up around the neck joint to keep the front puppet's head-to-body look. Gear in the head
// slot scales with it. Posing must keep this scale (see poseBack).
export let HEAD_SCALE_BACK = 1.15;
export function setHeadScaleForQA(k) { HEAD_SCALE_BACK = k; }
export const FIGURE_SLOTS = ["ball"];
export const PIECES_BACK_FOR_QA = P;

const r3 = (n) => Math.round(n * 1000) / 1000;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// Team-colour pieces go in with their finished recolour when ready (prepareBackPlayer), so the shot
// screen never shows the original art and then swaps it (same rule as the front view, Dec 3).
let markupColors = null;
function pieceHref(name) {
  if (RECOLOR_REFS_BACK[name] && markupColors) return recoloredNow(ASSET(name), markupColors.jersey, markupColors.trim) || ASSET(name);
  return ASSET(name);
}
function pieceImage(name) {
  const p = P[name];
  return `<image href="${pieceHref(name)}" x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" preserveAspectRatio="none"/>`;
}

const preparedBack = new Map();
/** Load, recolour and decode every image the back-view player can show, for these colours, ahead
 *  of time. Cached per colours; `.done` once finished; never rejects. */
export function prepareBackPlayer(colors = teamColors()) {
  const key = `${colors.jersey}|${colors.trim}`;
  if (preparedBack.has(key)) return preparedBack.get(key);
  const pieces = Object.keys(P).filter((n) => !n.startsWith("hand") || n === "handL" || n === "handR");
  const job = Promise.all([
    ...pieces.filter((n) => !RECOLOR_REFS_BACK[n]).map((n) => decodeImage(ASSET(n))),
    ...Object.keys(HANDS_BACK).map((n) => decodeImage(HAND_ASSET(n))),
    ...Object.keys(RECOLOR_REFS_BACK).map((n) => recolorImage(ASSET(n), ASSET(`${n}_mask`), colors.jersey, colors.trim, RECOLOR_REFS_BACK[n]).then(decodeImage, () => null)),
  ]).then(() => { job.done = true; });
  job.done = false;
  preparedBack.set(key, job);
  return job;
}

// Name across the shoulder blades: upright display font, sized to fit between the trim.
function nameMarkup(name) {
  const text = String(name || "").trim().toUpperCase().slice(0, 12);
  if (!text) return "";
  const z = BACK_PRINT.name;
  const size = Math.min(z.height * 1.3, z.maxWidth / (text.length * 0.5));   // Anton is ~0.5 em wide per letter
  return `<text class="avb-name" x="${z.x}" y="${r3(z.y + size * 0.36)}" text-anchor="middle"
      font-size="${r3(size)}" style="font-family:var(--display);letter-spacing:0.04em"
      fill="var(--jersey-trim)" stroke="rgba(16,6,32,0.55)" stroke-width="${r3(size * 0.08)}" paint-order="stroke">${esc(text)}</text>`;
}

function numberMarkup(number) {
  const z = BACK_PRINT.number;
  return `<g class="avb-num">${jerseyNumberSVG(number, { cx: z.x, cy: z.y, height: z.height, maxWidth: z.maxWidth })}</g>`;
}

/**
 * SVG markup for the from-behind avatar (no <svg> wrapper), standing in the art's pose.
 * Coordinates: the drill box's 0-300 space with the pelvis at x 0 and the floor at y 258;
 * the caller places it with a transform.
 * opts.slot: markup drawn behind the whole body (the ball).
 */
export function backAvatarMarkup({ number = "", name = "", slot = "", gear = {} } = {}) {
  markupColors = teamColors();
  const fill = (id) => (id === "print" ? `${nameMarkup(name)}${numberMarkup(number)}` : gear[id] || "");
  const slots = (ids = []) => ids.map((id) => `<g data-slot="${id}">${fill(id)}</g>`).join("");
  const parts = BACK_ORDER.filter((n) => P[n]).map((n) => {
    const [jx, jy] = B[PIVOT[n]];
    const g = GEAR_SLOTS[n] || {};
    let img = g.replace && gear[g.replace] ? `<g data-slot="${g.replace}">${gear[g.replace]}</g>` : pieceImage(n);
    if (n === "handL" || n === "handR") img = handVariants(n.slice(-1), img);
    const scale = n === "head" ? ` scale(${HEAD_SCALE_BACK})` : "";
    const sole = n === "footL" || n === "footR" ? solePeek(n) : "";
    const inner = `${slots(g.under)}${sole}${img}${slots(g.over)}`;
    const piece = BONE_END[n]
      ? `<g data-j="${n}" transform="translate(${jx},${jy})${scale}"><clipPath id="avb-crop-${n}" clipPathUnits="userSpaceOnUse"><path data-crop="${n}" d="${NO_CROP}"/></clipPath><g clip-path="url(#avb-crop-${n})">${inner}</g></g>`
      : `<g data-j="${n}" transform="translate(${jx},${jy})${scale}">${inner}</g>`;
    if (n === "upperL") return shoulderDisc("L") + shoulderDisc("R") + piece;   // under the upper arms
    if (n === "thighL") return seatPanel() + piece;                                // behind the thighs
    if (n === "upperR") return piece + elbowDisc("L") + elbowDisc("R");   // discs between upper arms and forearms
    if (n === "handL") return wristDisc("L") + wristDisc("R") + piece;     // discs between forearms and hands
    return piece;
  }).join("");
  return `<g class="avb"><g data-slot="ball">${slot || gear.ball || ""}</g>${parts}</g>`;
}

// Skin-tone disc at the elbow (measured from the art), shaded like the front puppet's, so a
// sharp bend never shows the chopped corner where the upper arm and forearm fade out.
function elbowDisc(side) {
  const { r, color } = BACK_JOINTS["el" + side];
  const [x, y] = B["el" + side];
  return `<g data-j="elbowDisc${side}" transform="translate(${x},${y})"><defs><radialGradient id="avb-el-${side}" cx="0.45" cy="0.42" r="0.6">
      <stop offset="0" stop-color="${color}"/><stop offset="0.75" stop-color="${color}"/><stop offset="1" stop-color="${color}" stop-opacity="0.85"/>
    </radialGradient></defs><circle r="${r}" fill="url(#avb-el-${side})"/></g>`;
}

// The seat of the shorts, behind the thighs, riding the pelvis: in the narrower stance the two shorts
// legs meet edge to edge, which left a hairline slit down the middle (Dec 3); shorts are one piece of
// cloth to the inseam. Team colour in shade; only shows through that line, never below the hem.
function seatPanel() {
  return `<g data-j="seat"><rect x="-2.6" y="4" width="5.2" height="21" rx="2" fill="var(--jersey)"/><rect x="-2.6" y="4" width="5.2" height="21" rx="2" fill="rgba(10,6,20,.45)"/></g>`;
}

// And at the shoulder, under the upper arm, as wide as the arm: an arm pointing at or away from the
// camera is cropped to a disc there (setBone), and the painting's soft shoulder edge left it lumpy.
// A hanging or raised arm covers it.
function shoulderDisc(side) {
  const { color } = BACK_JOINTS["el" + side], r = BONE_END["upper" + side].r;
  return `<g data-j="shoulderDisc${side}"><circle r="${r}" fill="${color}"/></g>`;
}

// The same at the wrist (forearm tapers, so a little smaller): a hand tilted back for the release
// opened a wedge on the inside of the wrist (a 100 px see-through spot beside the head, Dec 3).
function wristDisc(side) {
  const { color } = BACK_JOINTS["el" + side], r = BACK_JOINTS["el" + side].r * 0.85;
  return `<g data-j="wristDisc${side}"><circle r="${r3(r)}" fill="${color}"/></g>`;
}

// Shot hands (handsBack.js) as swappable variants inside the hand group; the painted resting
// hand is "rest". Each variant is pre-turned so the group's single turn (forearm angle minus the
// resting hand's art angle) lines it up with the forearm too.
const HAND_ASSET = (name) => new URL(`../../assets/avatar/back/hand_${name}.webp`, import.meta.url).href;
function handVariants(side, restImg) {
  const base = P["hand" + side].rest;
  const vs = Object.entries(HANDS_BACK).filter(([, h]) => h.side === side).map(([name, h]) =>
    `<g data-hp="${name}" style="opacity:0" transform="rotate(${r3(base - h.rest)})"><image href="${HAND_ASSET(name)}" x="${h.x}" y="${h.y}" width="${h.w}" height="${h.h}" preserveAspectRatio="none"/></g>`);
  return `<g data-hp="rest">${restImg}</g>${vs.join("")}`;
}

// The sole's underside, seen under the heel as it peels up (drawn by code in the shoe's trim colour,
// so team colours carry; a shoe style can bring its own via the shoes slot). Scaled 0..1 by the heel.
function solePeek(n) {
  const p = P[n], w = p.w * 0.66, x = p.x + (p.w - w) / 2, top = p.y + p.h - 2.2;
  // one crescent of outsole tucked under the heel, in shade (a lime bar with a dark stripe read as
  // a separate bar floating under the shoe at first contact, Dec 3 review)
  return `<g transform="translate(0,${r3(top)})"><g data-sole="${n.slice(-1)}" transform="scale(1,0)">
      <rect x="${r3(x)}" y="0" width="${r3(w)}" height="5.2" rx="2.6" fill="var(--jersey-trim)"/>
      <rect x="${r3(x)}" y="0" width="${r3(w)}" height="5.2" rx="2.6" fill="rgba(20,12,30,.42)"/>
    </g></g>`;
}

/** Put gear markup into a slot (or clear it with ""), in that piece's art frame. */
export function setBackGear(svgRoot, id, markup) {
  const el = svgRoot.querySelector(`.avb [data-slot="${id}"]`);
  if (el) el.innerHTML = markup;
  return !!el;
}

/** A gear piece made from one image painted on the parent piece's canvas. */
export function gearImage(href, parentPiece) {
  const p = P[parentPiece];
  return `<image href="${href}" x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" preserveAspectRatio="none"/>`;
}

/** Paint the jersey, shorts, shoes and trim in the team colors. Cached per color pair. */
export function applyBackTeamColors(svgRoot, colors = teamColors()) {
  const jobs = Object.keys(RECOLOR_REFS_BACK).map((name) => {
    const img = svgRoot.querySelector(`.avb [data-j="${name}"] > image`);
    if (!img) return null;
    return recolorImage(ASSET(name), ASSET(`${name}_mask`), colors.jersey, colors.trim, RECOLOR_REFS_BACK[name])
      .then((url) => { if (img.isConnected) img.setAttribute("href", url); })
      .catch(() => {});
  });
  return Promise.all(jobs);
}

// ---------- posing ----------
// A back pose (all optional; units are the rig's, angles in degrees):
//   drop   pelvis down (dip), lift: whole body up (jump), sway: pelvis sideways
//   squash torso height (forward lean foreshortens the back from behind), tilt: torso turn
//   head   { tilt, drop }   kneeOut: knees apart (squat), stance: feet apart (+ = wider)
//   stagger: the right foot ahead of the left, toward the hoop (art units higher on screen)
// The idle stance is narrower than the painting's and slightly staggered (Dec 3 review: "Start with
// each ankle nearer the vertical line under its hip and put the right shooting foot slightly ahead");
// a bend comes from depth (pelvis down, thigh shortening on screen), with little sideways knee push
//   armL / armR { u: [angle, len], f: [angle, len], h: angle }   upper arm, forearm, hand
//          angle: bone direction (0 = straight down, + = toward screen left, - = screen right)
//          len: 2D length / art length (an arm reaching toward the hoop foreshortens)
//          h: hand turn relative to the forearm
// Positions come out in the art's frame (pelvis x 0, floor y 258).
const DEG = 180 / Math.PI;
const HAND_LEN = 24;            // wrist to fingertips, art units (shot hands and the painted hand)
const HEEL_UP = 6;              // how far the ankle rises when the heels peel up off the forefeet
const segAngle = (dx, dy) => Math.atan2(-dx, dy) * DEG;
const dirOf = (a) => [-Math.sin(a / DEG), Math.cos(a / DEG)];   // unit vector of a bone at angle a
const r2 = (n) => Math.round(n * 100) / 100;
const len = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];

const ART = {
  upperL: len(B.shL, B.elL), upperR: len(B.shR, B.elR), foreL: len(B.elL, B.wrL), foreR: len(B.elR, B.wrR),
  thighL: len(B.hipL, B.knL), thighR: len(B.hipR, B.knR), shinL: len(B.knL, B.anL), shinR: len(B.knR, B.anR),
};
/** The art's own pose, as a pose object (everything at rest). */
export function restPoseBack() {
  const arm = (s) => {
    const sh = B["sh" + s], el = B["el" + s], wr = B["wr" + s];
    return { u: [segAngle(...sub(el, sh)), 1], f: [segAngle(...sub(wr, el)), 1], h: 0 };
  };
  return { drop: 0, lift: 0, sway: 0, squash: 1, tilt: 0, head: { tilt: 0, drop: 0 }, kneeOut: 0, stance: -8, stagger: 3, armL: arm("L"), armR: arm("R") };
}

/** Collect the joint groups once, so posing each frame is cheap. */
export function backRigRefs(svgRoot) {
  const refs = {};
  svgRoot.querySelectorAll(".avb [data-j]").forEach((el) => { refs[el.dataset.j] = el; });
  svgRoot.querySelectorAll(".avb [data-sole]").forEach((el) => { refs["sole" + el.dataset.sole] = el; });
  svgRoot.querySelectorAll(".avb [data-crop]").forEach((el) => { refs["crop" + el.dataset.crop] = el; });
  for (const side of ["L", "R"]) {
    refs["hp" + side] = Object.fromEntries([...(refs["hand" + side]?.querySelectorAll(":scope > [data-hp]") || [])].map((g) => [g.dataset.hp, g]));
  }
  return refs;
}

// transform for a piece hung at `p`, its bone turned to `a` and stretched to `s` along itself
const boneT = (p, a, s, rest) => `translate(${r2(p[0])},${r2(p[1])}) rotate(${r2(a)}) scale(1,${r2(s)}) rotate(${r2(-rest)})`;

// Foreshortened limbs. A bone pointing toward or away from the camera is short on screen. Squashing
// its flat painting to that length made a wide, square-ended tab (the shoulder end and armpit filler
// fanned around the pivot like paper turning edge-on, Dec 3 review). So an arm bone squashes only to
// MIN_SQUASH of its length; shorter than that it is cropped to its on-screen length with a rounded
// end as wide as the limb: the near end of a receding arm, the rest hidden behind it.
// r: half the limb's width near that end (art units, measured across the painted shaft).
const BONE_END = { upperL: { r: 6.5 }, upperR: { r: 6.5 }, foreL: { r: 5 }, foreR: { r: 5 } };
const MIN_SQUASH = 0.55;
const NO_CROP = "M-400-400H400V400H-400Z";
function setBone(refs, n, p, a, s, rest, artLen, blend = 0) {
  const k = Math.abs(s) >= MIN_SQUASH ? s : (s < 0 ? -MIN_SQUASH : MIN_SQUASH);
  refs[n]?.setAttribute("transform", boneT(p, a, k, rest));
  const crop = refs["crop" + n];
  if (!crop) return;
  if (Math.abs(s) >= MIN_SQUASH) { crop.setAttribute("d", NO_CROP); return; }
  // in the bone frame before the squash (bone along +y from the pivot). The far end is rounded at
  // the on-screen length (a circle on screen, so an ellipse r x r/|k| here); the near end and the
  // sides close in on the limb as it shortens (u: 1 at MIN_SQUASH, 0 pointing straight at or away
  // from the camera), so a limb end-on is a disc at its joint that looks the same whichever way it
  // points (the painted shoulder end and armpit filler spun around the pivot, Dec 3)
  // blend (opt-in, pose.cropBlend, the dribble, Dec 4): the far end blends too: at MIN_SQUASH a flat
  // cut at the on-screen length, matching the uncropped painting just above it, rounding down to r as
  // the bone shortens further (a fixed r narrowed the wrist end the moment a forearm crossed MIN_SQUASH:
  // a one-frame pinch). Off (0) everywhere else, so the approved jump shot is unchanged.
  const u = (Math.abs(s) / MIN_SQUASH) ** 2, r0 = BONE_END[n].r, rt = r0 + (60 - r0) * u, w = 1.3 * r0 + 60 * u;
  const r = r0 + (60 - r0) * u ** 4 * blend, ak = Math.abs(k), L = Math.abs(s) * artLen / ak, c = Math.max(L - r / ak, 0);
  const pts = [];
  for (let i = 0; i <= 16; i++) { const t = Math.PI + Math.PI * i / 16; pts.push([rt * Math.cos(t), (rt / ak) * Math.sin(t)]); }   // near end (above the pivot)
  pts.push([w, 0], [w, c]);
  for (let i = 0; i <= 16; i++) { const t = Math.PI * i / 16; pts.push([r * Math.cos(t), c + (r / ak) * Math.sin(t)]); }      // far end
  pts.push([-w, c], [-w, 0]);
  const shaft = pts;
  const cr = Math.cos(rest * Math.PI / 180), sr = Math.sin(rest * Math.PI / 180);
  crop.setAttribute("d", "M" + shaft.map(([x, y]) => `${r2(x * cr - y * sr)},${r2(x * sr + y * cr)}`).join("L") + "Z");
}

/**
 * Pose the back puppet. Returns the joint positions (for the ball, shadow and checks).
 */
export function poseBack(refs, pose) {
  const P0 = restPoseBack();
  const q = { ...P0, ...pose, head: { ...P0.head, ...(pose.head || {}) } };
  const set = (k, t) => refs[k] && refs[k].setAttribute("transform", t);
  const J = {};

  // pelvis, hips (shorts move rigidly with the pelvis)
  const pel = [B.pelvis[0] + q.sway, B.pelvis[1] + q.drop - q.lift];
  J.pelvis = pel;
  set("hips", `translate(${r2(pel[0])},${r2(pel[1])}) rotate(${r2(q.tilt * 0.4)})`);
  set("seat", `translate(${r2(pel[0])},${r2(pel[1])}) rotate(${r2(q.tilt * 0.4)})`);

  // torso: turns about the pelvis and shortens with lean; shoulders and neck ride on it
  const tc = Math.cos(q.tilt / DEG), ts = Math.sin(q.tilt / DEG);
  const onTorso = (pt) => {
    const dx = pt[0] - B.pelvis[0], dy = (pt[1] - B.pelvis[1]) * q.squash;
    return [pel[0] + dx * tc - dy * ts, pel[1] + dx * ts + dy * tc];
  };
  const torsoT = `translate(${r2(pel[0])},${r2(pel[1])}) rotate(${r2(q.tilt)}) scale(1,${r2(q.squash)})`;
  set("torso", torsoT); set("pitL", torsoT); set("pitR", torsoT);
  J.neck = onTorso(B.neck);
  set("head", `translate(${r2(J.neck[0])},${r2(J.neck[1] + q.head.drop)}) rotate(${r2(q.tilt + q.head.tilt)}) scale(${HEAD_SCALE_BACK})`);

  // legs: ankles stay planted (or rise with the jump); the dip is taken up in depth, so the
  // thigh foreshortens and the shin stays near upright; knees can spread for a squat.
  // heel (0..1): the heels peel up off planted forefeet (ankle rises, the sole's underside shows
  // under the heel); lift: the whole body off the floor (feet in the air keep the heels up).
  const heel = Math.max(0, Math.min(1, q.heel || 0));
  for (const s of ["L", "R"]) {
    const side = s === "L" ? -1 : 1;
    const hip = [pel[0] + (B["hip" + s][0] - B.pelvis[0]), pel[1]];
    const an = [B["an" + s][0] + side * q.stance, B["an" + s][1] - q.lift - heel * HEEL_UP - (s === "R" ? q.stagger || 0 : 0)];
    const restShin = sub(B["kn" + s], B["an" + s]);                  // ankle -> knee in the art
    const kn = [an[0] + restShin[0] + side * q.kneeOut, an[1] + restShin[1] * (1 - 0.15 * Math.max(0, q.drop) / 20)];
    const th = sub(kn, hip), sh = sub(an, kn);
    set("thigh" + s, boneT(hip, segAngle(...th), Math.hypot(...th) / ART["thigh" + s], P["thigh" + s].rest));
    set("shin" + s, boneT(kn, segAngle(...sh), Math.hypot(...sh) / ART["shin" + s], P["shin" + s].rest));
    set("foot" + s, `translate(${r2(an[0])},${r2(an[1])})`);
    if (refs["sole" + s]) refs["sole" + s].setAttribute("transform", `scale(1,${r2(heel)})`);
    Object.assign(J, { ["hip" + s]: hip, ["kn" + s]: kn, ["an" + s]: an });
  }
  Object.assign(J, { lift: q.lift, heel, drop: q.drop });

  // arms: hung from the shoulders on the torso. The shooting arm (R) goes first: it holds the ball.
  // The guide arm (L) can lock its hand onto the ball (armL.ik 0..1): its arm is solved so the guide
  // drawing's own ball point lands on the ball's centre (a hand placed by angles drifted off the ball
  // and read as a second raised arm, Dec 3); from behind that tucks it behind his head as the ball rises.
  const armJ = (s, arm) => {
    const sh = onTorso(B["sh" + s]);
    const du = dirOf(arm.u[0]), el = [sh[0] + du[0] * ART["upper" + s] * arm.u[1], sh[1] + du[1] * ART["upper" + s] * arm.u[1]];
    const df = dirOf(arm.f[0]), wr = [el[0] + df[0] * ART["fore" + s] * arm.f[1], el[1] + df[1] * ART["fore" + s] * arm.f[1]];
    return { sh, el, wr };
  };
  const handAnchor = (name, wr, ha, hl) => {
    const hv = HANDS_BACK[name];
    if (!hv || !hv.ball) return null;
    const r0 = -hv.rest / DEG, x0 = hv.ball[0] * Math.cos(r0) - hv.ball[1] * Math.sin(r0), y0 = (hv.ball[0] * Math.sin(r0) + hv.ball[1] * Math.cos(r0)) * hl;
    const r1 = ha / DEG;
    return [wr[0] + x0 * Math.cos(r1) - y0 * Math.sin(r1), wr[1] + x0 * Math.sin(r1) + y0 * Math.cos(r1)];
  };
  const drawArm = (s, arm, P2) => {
    const { sh, el, wr } = P2;
    // drawn from joint positions; a keyed negative length (a forward swing) keeps its flipped drawing
    let ua = segAngle(...sub(el, sh)), ul = len(sh, el) / ART["upper" + s];
    if (arm.u[1] < 0) { ua += 180; ul = -ul; }
    let fa = segAngle(...sub(wr, el)), fl = len(el, wr) / ART["fore" + s];
    if (P2.keyed) { ua = arm.u[0]; ul = arm.u[1]; fa = arm.f[0]; fl = arm.f[1]; }
    // keep angles continuous with the keyed ones (no sudden turn by 360)
    ua = arm.u[0] + (((ua - arm.u[0]) % 360) + 540) % 360 - 180; fa = arm.f[0] + (((fa - arm.f[0]) % 360) + 540) % 360 - 180;
    setBone(refs, "upper" + s, sh, ua, ul, P["upper" + s].rest, ART["upper" + s]);
    setBone(refs, "fore" + s, el, fa, fl, P["fore" + s].rest, ART["fore" + s], q.cropBlend || 0);
    set("elbowDisc" + s, `translate(${r2(el[0])},${r2(el[1])})`);
    set("shoulderDisc" + s, `translate(${r2(sh[0])},${r2(sh[1])})`);
    set("wristDisc" + s, `translate(${r2(wr[0])},${r2(wr[1])})`);
    // hl: hand length on screen (kept 1 for real drawings; the flick is its own drawing, Dec 3)
    const hl = arm.hl ?? 1, ha = fa + (arm.h || 0);
    set("hand" + s, `translate(${r2(wr[0])},${r2(wr[1])}) rotate(${r2(ha)}) scale(1,${r2(hl)}) rotate(${r2(-P["hand" + s].rest)})`);
    const hp = arm.hp || "rest", from = arm.hpFrom || hp, mix = arm.mix ?? 1;
    const hlen = (HANDS_BACK[hp] && HANDS_BACK[hp].len) || HAND_LEN;
    { const d = dirOf(ha); J["tip" + s] = [wr[0] + d[0] * hlen * hl, wr[1] + d[1] * hlen * hl]; }
    Object.assign(J, { ["sh" + s]: sh, ["el" + s]: el, ["wr" + s]: wr, ["handAng" + s]: ha, ["hp" + s]: hp });
    // hand drawings swap on one frame (replacement animation): a crossfade between two different
    // hand shapes showed a see-through double hand mid-swap (Dec 3). Only the held ball glides.
    for (const [name, g] of Object.entries(refs["hp" + s] || {})) g.style.opacity = name === hp ? 1 : 0;
    // a hidden or empty hand still has a ball point: where the set hand would hold it (the ball
    // blended toward nothing while hidden, then jumped to the set hand when it appeared, Dec 3)
    const holdAt = (n) => handAnchor(n, wr, ha, hl) || (s === "R" ? handAnchor("set", wr, ha, hl) : null);
    const aTo = holdAt(hp), aFrom = holdAt(from) || aTo;
    if (aTo) J["ball" + s] = hp === from ? aTo : [aFrom[0] + (aTo[0] - aFrom[0]) * mix, aFrom[1] + (aTo[1] - aFrom[1]) * mix];
    else if (aFrom) J["ball" + s] = aFrom;
  };

  drawArm("R", q.armR, { ...armJ("R", q.armR), keyed: true });
  // the held ball: the keyed carry blended into the shooting hand's anchor (hold 0..1)
  if (q.ball) {
    const hb = J.ballR, w = q.hold || 0;
    J.ball = hb && w > 0 ? [q.ball[0] + (hb[0] - q.ball[0]) * w, q.ball[1] + (hb[1] - q.ball[1]) * w] : [...q.ball];
  }
  // guide arm, locked onto the ball's side by weight
  const aL = q.armL, k = J.ball ? Math.max(0, Math.min(1, aL.ik || 0)) : 0;
  const key = armJ("L", aL);
  if (k > 0) {
    // exact solve: forearm + guide hand are one rigid reach from the elbow to the hand's ball point
    // (solving the wrist, then turning the hand about it, drifted off the ball, Dec 3)
    const a1 = ART.upperL * Math.abs(aL.u[1]), b1 = ART.foreL * Math.abs(aL.f[1]);
    const o0 = handAnchor("guide", [0, 0], aL.h || 0, 1);              // ball point from the wrist, forearm pointing down
    const c0 = [o0[0], b1 + o0[1]];                                      // elbow -> ball point, forearm pointing down
    const cl = Math.hypot(...c0), delta = segAngle(...c0);
    const sh = key.sh, d0 = sub(J.ball, sh), dist = Math.hypot(...d0);
    const d = Math.max(Math.abs(a1 - cl) + 0.5, Math.min(a1 + cl - 0.01, dist));
    const u = [d0[0] / (dist || 1), d0[1] / (dist || 1)];
    const ca = Math.max(-1, Math.min(1, (a1 * a1 + d * d - cl * cl) / (2 * a1 * d))), sa = Math.sqrt(1 - ca * ca);
    // bend (+1..-1, keyed): which side of the shoulder-to-ball line the elbow sits. His elbow is outer
    // either way, but that side changes as the ball passes above his shoulder; in 3D the elbow swings
    // through in depth, so from behind it passes over the line (the arm reads straight for a moment)
    // instead of jumping across (it flipped 180 deg in one frame, Dec 3)
    const bend = Math.max(-1, Math.min(1, aL.bend ?? 1));
    const el = [sh[0] + a1 * (u[0] * ca - u[1] * sa * bend), sh[1] + a1 * (u[1] * ca + u[0] * sa * bend)];
    const bp = [sh[0] + u[0] * d, sh[1] + u[1] * d];             // where the ball point lands (on the ball if reachable)
    // forearm angle and its on-screen length so that elbow -> wrist -> hand's ball point lands on bp
    const w = sub(bp, el), wl = Math.hypot(...w);
    const bl = Math.max(0.3 * b1, -o0[1] + Math.sqrt(Math.max(0, wl * wl - o0[0] * o0[0])));
    const fa = segAngle(...w) - segAngle(o0[0], bl + o0[1]), df = dirOf(fa);
    const sol = { sh, el, wr: [el[0] + df[0] * bl, el[1] + df[1] * bl] };
    const lerp = (A, B2) => [A[0] + (B2[0] - A[0]) * k, A[1] + (B2[1] - A[1]) * k];
    drawArm("L", aL, { sh: key.sh, el: lerp(key.el, sol.el), wr: lerp(key.wr, sol.wr) });
  } else {
    drawArm("L", aL, { ...key, keyed: true });
  }
  // where the guide hand's ball point is (QA: does the guide hand belong to the ball?)
  J.guideBall = handAnchor("guide", J.wrL, J.handAngL, 1);
  return J;
}
