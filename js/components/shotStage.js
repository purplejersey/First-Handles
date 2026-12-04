// The shot game's stage: a court spot, the back puppet's jump shot and the ball's flight, drawn into
// one SVG (viewBox 400x300, the camera in shotScene.js). Used by the game screen (screens/shot.js) and
// the QA preview (tools/qa/shot_preview.html), so what the checks measure is what the game draws.
//
//   const stage = createShotStage(svg, { spot, number, name, colors })
//   stage.setSpot(id)            new spot: court layers swap, puppet back to standing
//   stage.setResult(r)           the shot's result (shotScene.js MAKES / MISSES); may come any time
//                                before the release frame; until then the ball follows a make's path
//   stage.render(t)              t: seconds since the shot started; < 0 = standing
//   stage.renderDribble(t)       the dribble loop at t seconds (any t; it repeats every DRIBBLE_T);
//                                its tops (t = k * DRIBBLE_T) are the shot's first frame
//                                returns { released, flight, shotDone }
//   stage.ballScreen()           the visible ball [x, y, r] in the 400x300 frame
//
// Layers, back to front: court (everything but the rim's front and the net), ball beyond the rim,
// rim front + net, ball nearer than the rim, his shadow, the puppet (the held ball rides in its slot).

import { backAvatarMarkup, backRigRefs, poseBack, restPoseBack, applyBackTeamColors, prepareBackPlayer } from "./avatarBack.js";
import { decodeImage, teamColors } from "./recolor.js";
import { SHOT, BALL_R, RELEASE_T, sampleKeys, DRIBBLE, DRIBBLE_T, DRIBBLE_HIT, DRIBBLE_FLOOR } from "./shotMotion.js";
import { ballSprite, setBallFrame } from "./ball.js";
import { CAM, K, BALL_R_FT, project, artToWorld, puppetTransform, courtLayer, makeFlight, spotById, rimFor, SPOTS } from "./shotScene.js";

const BALL_SHEET = new URL("../../assets/avatar/ball_spin.webp", import.meta.url).href;
const preparedShot = new Map();
/** Everything the shot game draws (back-view player in these colours, all five courts, the ball),
 *  loaded, recoloured and decoded ahead of time. Cached per colours; `.done`; never rejects. */
export function prepareShot(colors = teamColors()) {
  const key = `${colors.jersey}|${colors.trim}`;
  if (preparedShot.has(key)) return preparedShot.get(key);
  const job = Promise.all([prepareBackPlayer(colors), decodeImage(BALL_SHEET),
    ...SPOTS.flatMap((s) => ["back", "front"].map((l) => decodeImage(courtLayer(s.id, l))))]).then(() => { job.done = true; });
  job.done = false;
  preparedShot.set(key, job);
  return job;
}

export const SHOT_END = SHOT[SHOT.length - 1].t;
export { RELEASE_T, DRIBBLE_T, DRIBBLE_HIT };

export function createShotStage(svg, { spot = "ftc", number = "", name = "", colors = null } = {}) {
  svg.setAttribute("viewBox", "0 0 400 300");
  svg.innerHTML = `
    <image class="court-back" width="400" height="300" preserveAspectRatio="none"/>
    <g class="fly far"><g class="b">${ballSprite(BALL_R_FT * 100)}</g></g>
    <image class="court-front" width="400" height="300" preserveAspectRatio="none"/>
    <g class="fly near"><g class="b">${ballSprite(BALL_R_FT * 100)}</g></g>
    <ellipse class="shadow" cx="200" cy="${CAM.feet + 1}" rx="44" ry="6" fill="#000" opacity=".35"/>
    <ellipse class="ball-shadow" cx="0" cy="${CAM.feet - 1}" rx="9" ry="2.2" fill="#000" opacity="0" style="display:none"/>
    <g class="puppet" transform="${puppetTransform()}">${backAvatarMarkup({ number, name, slot: `<g class="held">${ballSprite(BALL_R)}</g>` })}</g>`;
  const refs = backRigRefs(svg), held = svg.querySelector(".held");
  const fly = { far: svg.querySelector(".fly.far"), near: svg.querySelector(".fly.near") };
  const shadow = svg.querySelector(".shadow"), ballShadow = svg.querySelector(".ball-shadow");
  const courtBack = svg.querySelector(".court-back"), courtFront = svg.querySelector(".court-front");
  let SP, RIM, result = null, flight = null, preFlight = null, releaseWorld = null;

  function drawPuppet(t, keys = SHOT) {
    const { pose, ball, hold } = keys === SHOT ? sampleKeys(SHOT, Math.max(0, Math.min(t, SHOT_END)), restPoseBack()) : sampleKeys(keys, t, restPoseBack());
    const J = poseBack(refs, { ...pose, ball, hold });
    const lift = pose.lift || 0;
    shadow.setAttribute("rx", (44 - lift * 0.5).toFixed(2));
    shadow.setAttribute("opacity", (0.35 - lift * 0.006).toFixed(3));
    return J.ball;
  }
  const releasePoint = () => { const rb = drawPuppet(RELEASE_T); return artToWorld(rb[0], rb[1]); };
  function hideFlying() { fly.far.style.display = fly.near.style.display = "none"; }
  function showFlying(p) {
    const [x, y, k] = project(p.x, p.y, p.z);
    const beyond = p.z > RIM.z - RIM.r * 0.6;          // beyond the rim's front: under the rim/net layer
    for (const [nm, g] of Object.entries(fly)) {
      const on = (nm === "far") === beyond;
      g.style.display = on ? "" : "none";
      if (on) {
        g.setAttribute("transform", `translate(${x.toFixed(2)},${y.toFixed(2)}) scale(${(k / 100).toFixed(4)})`);
        setBallFrame(g.querySelector("[data-ball-inner]"), -p.spin * 90);      // backspin
      }
    }
  }

  const stage = {
    setSpot(id) {
      SP = spotById(id); RIM = rimFor(SP);
      courtBack.setAttribute("href", courtLayer(SP.id, "back"));
      courtFront.setAttribute("href", courtLayer(SP.id, "front"));
      result = null; flight = null; preFlight = null; releaseWorld = null;
      stage.render(-1);
    },
    get spot() { return SP; },
    setResult(r) {
      result = r;
      // already released on a make's path: carry on from where the ball is (rare: let go in the
      // last 4 frames before the release), the real flight starts at the release point
      flight = null;
    },
    renderDribble(t) {
      const tt = ((t % DRIBBLE_T) + DRIBBLE_T) % DRIBBLE_T;
      const b = drawPuppet(tt, DRIBBLE);
      held.style.display = ""; held.setAttribute("transform", `translate(${b[0]},${b[1]})`);
      hideFlying();
      // the ball's shadow on the court: small and faint up at his hip, full at the bounce
      // (at the bounce's depth: ahead of his feet, so a touch up the court from his own shadow)
      const x = CAM.w / 2 + b[0] * K, h = Math.max(0, (DRIBBLE_FLOOR - 19) - b[1]) / 110;
      ballShadow.style.display = "";
      ballShadow.setAttribute("cx", x.toFixed(2));
      ballShadow.setAttribute("cy", (CAM.feet + (DRIBBLE_FLOOR - 258) * K - 1).toFixed(2));
      ballShadow.setAttribute("rx", (BALL_R * K * (0.95 - 0.35 * h)).toFixed(2));
      ballShadow.setAttribute("opacity", (0.42 - 0.3 * h).toFixed(3));
      return { phase: tt };
    },
    render(t) {
      ballShadow.style.display = "none";
      if (t < 0) {                                      // standing, ball at the hip
        const b = drawPuppet(0);
        held.style.display = ""; held.setAttribute("transform", `translate(${b[0]},${b[1]})`);
        hideFlying();
        return { released: false, flight: null, shotDone: false };
      }
      const b = drawPuppet(t);
      if (t <= RELEASE_T) {
        // the last frames before release: the ball rolls off the fingertips onto its flight path (the
        // path traced back in time), so it leaves at flight speed (it popped from 1.4 to 9.8 units a
        // frame at separation, Dec 3)
        const W = 4 / 60;
        if (t > RELEASE_T - W) {
          if (!releaseWorld) { releaseWorld = releasePoint(); drawPuppet(t); }
          if (!preFlight) preFlight = makeFlight(releaseWorld, result || "swish", SP);
          const u = (t - (RELEASE_T - W)) / W, k = u * u;
          const hx = CAM.w / 2 + b[0] * K, hy = CAM.feet - 258 * K + b[1] * K;
          const p = preFlight.at(t - RELEASE_T), [fx, fy, fk] = project(p.x, p.y, p.z);
          const x = hx + (fx - hx) * k, y = hy + (fy - hy) * k, sc = (BALL_R * K + (BALL_R_FT * fk - BALL_R * K) * k) / (BALL_R_FT * 100);
          held.style.display = "none"; fly.far.style.display = "none"; fly.near.style.display = "";
          fly.near.setAttribute("transform", `translate(${x.toFixed(2)},${y.toFixed(2)}) scale(${sc.toFixed(4)})`);
          setBallFrame(fly.near.querySelector("[data-ball-inner]"), -p.spin * 90);
        } else {
          held.style.display = ""; held.setAttribute("transform", `translate(${b[0]},${b[1]})`);
          hideFlying();
        }
        return { released: false, flight: null, shotDone: false };
      }
      held.style.display = "none";
      if (!flight) {
        if (!releaseWorld) { releaseWorld = releasePoint(); drawPuppet(t); }
        flight = preFlight && preFlight.result === (result || "swish") ? preFlight : makeFlight(releaseWorld, result || "swish", SP);
      }
      const ft = t - RELEASE_T;
      showFlying(flight.at(Math.min(ft, flight.dur)));
      return { released: true, flight, shotDone: ft >= flight.dur };
    },
    ballScreen() {
      for (const el of [held, fly.far, fly.near]) {
        if (el.style.display === "none") continue;
        const m = el.getCTM(), s0 = svg.getCTM().inverse().multiply(m);
        const inner = el.querySelector("[data-ball-inner]"), r = +inner.getAttribute("width") / 2;
        return [s0.e, s0.f, r * Math.hypot(s0.a, s0.b)];
      }
      return null;
    },
    /** The rim's front centre on screen (for effects at the hoop). */
    rimScreen() { const [x, y, k] = project(RIM.x, RIM.y, RIM.z); return [x, y, k * RIM.r]; },
    colorsReady: colors ? applyBackTeamColors(svg, colors) : Promise.resolve(),
  };
  stage.setSpot(spot);
  return stage;
}
