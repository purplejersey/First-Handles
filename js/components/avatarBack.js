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

import { PIECES_BACK as P, BACK_BODY as B, BACK_PRINT, RECOLOR_REFS_BACK } from "./puppetRigBack.js";
import { jerseyNumberSVG } from "./jerseyNumber.js";
import { recolorImage, teamColors } from "./recolor.js";

const ASSET = (name) => new URL(`../../assets/avatar/back/${name}.webp`, import.meta.url).href;

// Which joint each piece hangs on.
const PIVOT = { head: "neck", torso: "pelvis", hips: "pelvis" };
for (const s of ["L", "R"]) {
  Object.assign(PIVOT, {
    ["upper" + s]: "sh" + s, ["fore" + s]: "el" + s, ["hand" + s]: "wr" + s,
    ["thigh" + s]: "hip" + s, ["shin" + s]: "kn" + s, ["foot" + s]: "an" + s,
  });
}

export const BACK_ORDER = [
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

function pieceImage(name) {
  const p = P[name];
  return `<image href="${ASSET(name)}" x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" preserveAspectRatio="none"/>`;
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
  const fill = (id) => (id === "print" ? `${nameMarkup(name)}${numberMarkup(number)}` : gear[id] || "");
  const slots = (ids = []) => ids.map((id) => `<g data-slot="${id}">${fill(id)}</g>`).join("");
  const parts = BACK_ORDER.map((n) => {
    const [jx, jy] = B[PIVOT[n]];
    const g = GEAR_SLOTS[n] || {};
    const img = g.replace && gear[g.replace] ? `<g data-slot="${g.replace}">${gear[g.replace]}</g>` : pieceImage(n);
    const scale = n === "head" ? ` scale(${HEAD_SCALE_BACK})` : "";
    return `<g data-j="${n}" transform="translate(${jx},${jy})${scale}">${slots(g.under)}${img}${slots(g.over)}</g>`;
  }).join("");
  return `<g class="avb"><g data-slot="ball">${slot || gear.ball || ""}</g>${parts}</g>`;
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
