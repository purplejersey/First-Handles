// Hot Shot: the bonus shot game (Dec 3). Ten shots, two from each of five spots. He dribbles at the
// spot; hold to shoot, let go in the green: the meter beside him fills over the tier's meterTime, and
// where he lets go decides the shot: perfect band = swish, green = make, orange = a coin flip, outside
// = an early or late miss. The jump shot starts at the next top of his dribble (the ball back at the
// hip), never cutting a bounce short; the result is always decided before the ball leaves his hand.
// Tuning: js/data/levels.js BONUS. Stage: js/components/shotStage.js. Sounds: js/sfx.js.
//
// Flow: ready (dribbling) -> aim (held: the meter fills; the shot starts at the next top of the
// dribble) -> judged (let go, or the meter full) -> the ball hits (tap to skip ahead) -> next shot ->
// results after ten (stars, best, shoot again).

import { createShotStage, RELEASE_T, SHOT_END, prepareShot, DRIBBLE_T, DRIBBLE_HIT } from "../components/shotStage.js";
import { isMake } from "../components/shotScene.js";
import { createSfx } from "../sfx.js";
import { setTrack, restartMusic, preloadDrillMusic } from "../music.js";
import { bonusById, getBonus, getBonusTier, getProfile, isBonusUnlocked, isBonusTierUnlocked, saveBonusRound, setBonusTier } from "../progress.js";
import { teamColors } from "../components/recolor.js";
import { escapeHtml, go, wireNav } from "../ui.js";

const FLASH = { swish: "Swish!", rimin: "Bucket!", bank: "Bucket!" };
const MISS_TEXT = { short: "Front rim", long: "Back iron", left: "Rim out", right: "Rim out", rattle: "In and out", board: "Off the glass", airball: "Airball" };
const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const pick = (list) => list[Math.floor(Math.random() * list.length)];

/** The bands for a shot: the tier's target, moved per spot (Pro) or at random (All-Star); band
 *  widths scaled for the spot (threes a little tighter). */
export function zoneFor(tier, spot, game) {
  const roam = tier.roam ? (Math.random() * 2 - 1) * tier.roam : 0, k = game?.spotScale?.[spot] ?? 1;
  return { target: tier.target + (tier.offset?.[spot] || 0) + roam, perfect: tier.perfect * k, green: tier.green * k, orange: tier.orange * k };
}

/** The meter reading at let-go (0..1) and the shot's bands -> the result, a timing word, the band. */
export function judgeRelease(p, spot, zone, odds = 0.5, roll = Math.random()) {
  const d = p - zone.target, a = Math.abs(d), early = d < 0;
  if (a <= zone.perfect) return { result: "swish", timing: "Perfect", band: "perfect" };
  if (a <= zone.green) return { result: early || spot === "ftc" ? "rimin" : pick(["bank", "rimin"]), timing: "Good", band: "green" };
  if (a <= zone.orange) {                                   // the orange band: a coin flip
    if (roll < odds) return { result: early || spot === "ftc" ? "rimin" : pick(["rimin", "bank"]), timing: "Close one", band: "orange" };
    return { result: early ? pick(["short", "rattle"]) : pick(["rattle", "left", "right"]), timing: "So close", band: "orange" };
  }
  if (early) return { result: p < 0.35 ? "airball" : "short", timing: p < 0.35 ? "Too early" : "Early", band: "out" };
  // late: the meter stops at the top
  if (p >= 0.999) return { result: "board", timing: "Let go sooner", band: "out" };
  return { result: pick(["long", "left", "right"]), timing: "Late", band: "out" };
}

// Like the drill screen: it shows up complete (player, courts, ball ready first; prepareShot).
export function renderShotGame(root, id = "hot-shot") {
  const ready = prepareShot();
  let cleanup = null, cancelled = false;
  const show = () => {
    if (cancelled) return;
    root.classList.add("is-preparing");
    cleanup = renderShotNow(root, id) || null;
    const imgs = [...root.querySelectorAll(".shot__svg image")];
    Promise.race([Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => {}) : null))), new Promise((r) => setTimeout(r, 1200))])
      .then(() => { if (!cancelled) root.classList.remove("is-preparing"); });
  };
  if (ready.done) show();
  else Promise.race([ready, new Promise((r) => setTimeout(r, 2500))]).then(show);
  return () => { cancelled = true; root.classList.remove("is-preparing"); if (cleanup) cleanup(); };
}

function renderShotNow(root, id) {
  const game = bonusById(id);
  if (!game || !isBonusUnlocked(game)) { go("#/levels"); return; }
  let tier = game.tiers.find((t) => t.id === getBonus(game.id).tier && isBonusTierUnlocked(game.id, t.id)) || game.tiers[0];
  const profile = getProfile() || {};
  const N = game.spots.length;

  root.innerHTML = `
    <header class="topbar topbar--shot">
      <button class="btn-back" data-go="#/levels" aria-label="Back">&larr; Back</button>
      <h1><span class="topbar__kicker">Bonus game</span>${escapeHtml(game.name)}</h1>
    </header>
    <section class="shot" data-phase="ready">
      <div class="shot__stage" tabindex="0" role="button" aria-label="Shoot: press and hold, let go when the meter is in the green" aria-describedby="shot-hint">
        <svg class="shot__svg" preserveAspectRatio="xMidYMid slice" aria-hidden="true"></svg>
        <div class="shot__hud" aria-hidden="true">
          <p class="shot__score"><b>0</b><span>/${N}</span></p>
          <ol class="shot__pips">${game.spots.map(() => `<li></li>`).join("")}</ol>
          <p class="shot__spot"></p>
        </div>
        <div class="shot__meter" aria-hidden="true">
          <div class="shot__tube"><i class="shot__orange"></i><i class="shot__zone"></i><i class="shot__perfect"></i><i class="shot__fill"></i><i class="shot__mark"></i></div>
          <span class="shot__timing"></span>
        </div>
        <div class="shot__flash" aria-live="polite"></div>
        <div class="shot__results" hidden></div>
      </div>
      <div class="shot__tiers" role="radiogroup" aria-label="Difficulty"></div>
        <p class="shot__hint" id="shot-hint"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V10m0-.5V4.5a1.5 1.5 0 0 1 3 0V10m0-1a1.5 1.5 0 0 1 3 0v4.5a6 6 0 0 1-6 6h-1a6 6 0 0 1-5-2.7L3.6 13a1.6 1.6 0 0 1 2.5-2l2.9 2.6"/></svg><span>Hold to shoot. Let go in the green.</span></p>
    </section>`;
  wireNav(root);

  const section = root.querySelector(".shot");
  const stageEl = root.querySelector(".shot__stage");
  const svg = root.querySelector(".shot__svg");
  const meter = root.querySelector(".shot__meter");
  const fill = root.querySelector(".shot__fill"), zone = root.querySelector(".shot__zone"), perfect = root.querySelector(".shot__perfect"), mark = root.querySelector(".shot__mark");
  const orange = root.querySelector(".shot__orange");
  const timingEl = root.querySelector(".shot__timing");
  const flash = root.querySelector(".shot__flash");
  const hint = root.querySelector(".shot__hint");
  const scoreEl = root.querySelector(".shot__score b");
  const pips = [...root.querySelectorAll(".shot__pips li")];
  const spotEl = root.querySelector(".shot__spot");
  const results = root.querySelector(".shot__results");
  const tiersEl = root.querySelector(".shot__tiers");

  const stage = createShotStage(svg, { spot: game.spots[0], number: profile.number ?? "", name: profile.name ?? "", colors: teamColors() });
  const sfx = createSfx();
  preloadDrillMusic();

  let idx = 0, makes = 0, streak = 0, quickTaps = 0, zoneNow = zoneFor(tier, game.spots[0], game);
  let phase = "ready", judged = null, flight = null, evIdx = 0, contactT = null, raf = 0, musicOn = false, releasedSound = false;
  // clocks (ms): the dribble's start (its tops are every DRIBBLE_T), the press, the shot's start
  let dribble0 = performance.now(), pressAt = 0, shotStart = null, lastPhase = 0;

  // ---- meter: a tall tube right of the player, from his knees to above his head (follows resizes) ----
  function placeMeter() {
    const m = svg.getScreenCTM(), box = stageEl.getBoundingClientRect();
    if (!m) return;
    const pt = (x, y) => { const p = svg.createSVGPoint(); p.x = x; p.y = y; const q = p.matrixTransform(m); return [q.x - box.left, q.y - box.top]; };
    const [x, yTop] = pt(246, 62), [, yBot] = pt(246, 262);
    meter.style.left = `${x}px`; meter.style.top = `${yTop}px`; meter.style.height = `${yBot - yTop}px`;
  }
  function setZone() {
    zoneNow = zoneFor(tier, game.spots[idx], game);
    const band = (el, hw) => { el.style.bottom = `${(zoneNow.target - hw) * 100}%`; el.style.height = `${hw * 200}%`; };
    band(orange, zoneNow.orange); band(zone, zoneNow.green); band(perfect, zoneNow.perfect);
  }

  // ---- difficulty: picked before the first shot of a round; locked tiers show what opens them ----
  function renderTiers() {
    const canPick = phase === "ready" && idx === 0;
    tiersEl.innerHTML = game.tiers.map((t) => {
      const open = isBonusTierUnlocked(game.id, t.id), st = getBonusTier(game.id, t.id).stars;
      const need = t.unlock ? game.tiers.find((x) => x.id === t.unlock.tier)?.name : "";
      const stars = open ? `<span class="shot__tier-stars" aria-label="${st} of 3 stars">${[1, 2, 3].map((i) => `<i class="${i <= st ? "is-on" : ""}">\u2605</i>`).join("")}</span>`
        : `<span class="shot__tier-lock">${t.unlock.stars}\u2605 on ${escapeHtml(need)}</span>`;
      return `<button type="button" role="radio" class="shot__tier${t.id === tier.id ? " is-picked" : ""}${open ? "" : " is-locked"}" data-tier="${t.id}"
        aria-checked="${t.id === tier.id}" ${open && canPick ? "" : 'aria-disabled="true"'}>
        <span class="shot__tier-name">${escapeHtml(t.name)}</span>${stars}</button>`;
    }).join("");
    tiersEl.classList.toggle("is-locked-in", !canPick);
  }
  tiersEl.addEventListener("click", (e) => {
    const b = e.target.closest("[data-tier]");
    if (!b || b.getAttribute("aria-disabled") === "true") return;
    pickTier(b.dataset.tier);
  });
  function pickTier(tid) {
    const t = game.tiers.find((x) => x.id === tid);
    if (!t || !isBonusTierUnlocked(game.id, tid)) return;
    tier = t; setBonusTier(game.id, tid);
    reset();
  }
  function setMeter(p) { fill.style.height = `${Math.min(1, p) * 100}%`; }

  function showSpot() {
    const spot = stage.spot;
    spotEl.textContent = spot.label;
    pips.forEach((li, i) => li.classList.toggle("is-current", i === idx));
    setZone(); setMeter(0); mark.hidden = true; timingEl.textContent = "";
    section.dataset.phase = phase = "ready";
    renderTiers();
    shotStart = null; dribble0 = performance.now(); lastPhase = 0;
    stage.renderDribble(0);
    requestAnimationFrame(placeMeter);
  }

  function showFlash(text, kind, sub = "") {
    flash.className = `shot__flash is-${kind}`;
    flash.innerHTML = `<span class="shot__flash-word">${escapeHtml(text)}</span>${sub ? `<span class="shot__flash-sub">${escapeHtml(sub)}</span>` : ""}`;
    void flash.offsetWidth; flash.classList.add("is-on");
  }

  // ---- input: press = start the shot, let go = release ----
  function press(e) {
    if (e) e.preventDefault();
    sfx.prepare();
    if (!musicOn) { setTrack("drill", { restart: true }); musicOn = true; }
    if (phase === "flight" && contactT != null) { next(); return; }       // tap to skip ahead
    if (phase !== "ready") return;
    section.dataset.phase = phase = "aim";
    renderTiers();
    pressAt = performance.now(); judged = null; flight = null; evIdx = 0; contactT = null; releasedSound = false;
    // the shot starts at the next top of the dribble (the ball back at his hip)
    const T = DRIBBLE_T * 1000;
    shotStart = dribble0 + Math.ceil((pressAt - dribble0) / T - 1e-6) * T;
    flash.className = "shot__flash"; flash.innerHTML = "";
    sfx.play("tick");
  }
  function release(e) {
    if (phase !== "aim") return;
    if (e) e.preventDefault();
    judge(Math.min(1, (performance.now() - pressAt) / 1000 / tier.meterTime));
  }
  function judge(p) {
    const spot = game.spots[idx];
    judged = { ...judgeRelease(p, spot, zoneNow, game.orangeOdds ?? 0.5), p };
    stage.setResult(judged.result);
    mark.style.bottom = `${p * 100}%`; mark.hidden = false;
    // the timing word shows with the result (under the call); the meter keeps just the release mark
    timingEl.textContent = "";
    if (judged.timing === "Perfect") sfx.play("perfect");
    quickTaps = p < 0.4 ? quickTaps + 1 : 0;
    section.dataset.phase = phase = "flight";
  }

  function onContact(made) {
    contactT = performance.now();
    const li = pips[idx];
    if (made) {
      makes++; streak++;
      scoreEl.textContent = makes; li.classList.add("is-make");
      section.classList.remove("is-scored"); void section.offsetWidth; section.classList.add("is-scored");
      showFlash(FLASH[judged.result] || "Bucket!", "make", streak >= 3 ? `${streak} in a row` : judged.timing === "Perfect" ? "Perfect timing" : judged.band === "orange" ? "Close one" : "");
      sfx.play("make", judged.result === "swish" ? 1 : 0.6);
    } else {
      streak = 0; li.classList.add("is-miss");
      showFlash(MISS_TEXT[judged.result] || "Miss", "miss", judged.timing);
      sfx.play(judged.result === "airball" ? "airball" : "miss");
    }
    li.classList.remove("is-current");
  }

  // one loop for the screen's life: the dribble until the shot starts, then the shot and the flight
  function tick(now) {
    raf = requestAnimationFrame(tick);
    if (phase === "done") return;
    if (phase === "aim") {
      const p = (now - pressAt) / 1000 / tier.meterTime;
      setMeter(p);
      if (p >= 1) judge(1);                              // held to the top of the meter: late
    }
    if (shotStart == null || now < shotStart) {
      const r = stage.renderDribble((now - dribble0) / 1000);
      const wrapped = r.phase < lastPhase;               // the bounce: crossed the floor-contact frame
      if (wrapped ? (lastPhase < DRIBBLE_HIT || r.phase >= DRIBBLE_HIT) : (lastPhase < DRIBBLE_HIT && r.phase >= DRIBBLE_HIT)) sfx.play("floor", 0.42);
      lastPhase = r.phase;
      return;
    }
    const t = (now - shotStart) / 1000;
    const r = stage.render(t);
    if (r.released && !releasedSound) { releasedSound = true; sfx.play("release"); }
    if (r.flight) {
      flight = r.flight;
      const ft = t - RELEASE_T;
      // sounds on contact; the first contact (or, for an airball, the first bounce) shows the result
      while (evIdx < flight.events.length && flight.events[evIdx].t <= ft) {
        const ev = flight.events[evIdx++];
        sfx.play(ev.type === "net" ? "swish" : ev.type, ev.strength);
        if (contactT == null && (ev.type === "net" ? true : !flight.made)) onContact(flight.made);
      }
      // the next shot: a moment after the result shows, or when the ball has settled
      if (contactT != null && (now - contactT > 1500 || r.shotDone)) next();
    }
  }

  function next() {
    if (phase === "between") return;
    idx++;
    if (idx >= N) { finish(); return; }
    if (quickTaps >= 2) hint.querySelector("span").textContent = "Hold a little longer. Let go in the green.";
    else if (idx >= 2) hint.classList.add("is-hidden");
    // a quick fade between shots: the ball is back in his hands (and the court changes between spots)
    section.dataset.phase = phase = "between";
    svg.classList.add("is-moving");
    setTimeout(() => { stage.setSpot(game.spots[idx]); showSpot(); svg.classList.remove("is-moving"); }, reduceMotion() ? 0 : 160);
    if (quickTaps >= 2) hint.classList.remove("is-hidden");
  }

  function finish() {
    section.dataset.phase = phase = "done";
    const stars = game.stars.filter((n) => makes >= n).length;
    const saved = saveBonusRound(game.id, makes, stars, tier.id);
    renderTiers();
    const opened = saved.unlocked.map((tid) => game.tiers.find((t) => t.id === tid)).filter(Boolean)[0];
    sfx.play("fanfare", stars);
    restartMusic();
    const starRow = [1, 2, 3].map((i) => `<span class="${i <= stars ? "is-on" : ""}">★</span>`).join("");
    results.innerHTML = `
      <div class="shot__card" role="dialog" aria-labelledby="shot-final">
        <p class="shot__stars" aria-label="${stars} of 3 stars">${starRow}</p>
        <h2 id="shot-final" class="shot__final"><b>${makes}</b><span>/${N}</span></h2>
        <p class="shot__best">${saved.newBest && saved.plays > 1 ? "New best!" : `Best ${saved.best}/${N}`}</p>
        <p class="shot__goal">${opened ? `<b class="shot__unlocked">${escapeHtml(opened.name)} unlocked!</b>` : stars < 3 ? `Make ${game.stars[stars]} for ${stars + 1} star${stars ? "s" : ""}` : `Three stars on ${escapeHtml(tier.name)}`}</p>
        <div class="shot__actions">
          ${opened ? `<button class="btn btn-huge" data-act="tier" data-tier="${opened.id}">Play ${escapeHtml(opened.name)}</button>` : ""}
          <button class="btn ${opened ? "btn-quiet" : "btn-huge"}" data-act="again">Shoot again</button>
          <button class="btn btn-quiet" data-go="#/levels">Back to training</button>
        </div>
      </div>`;
    results.hidden = false;
    wireNav(results);
    results.querySelector('[data-act="again"]').addEventListener("click", reset);
    results.querySelector('[data-act="tier"]')?.addEventListener("click", (e) => pickTier(e.currentTarget.dataset.tier));
    results.querySelector(".btn-huge").focus({ preventScroll: true });
  }

  function reset() {
    idx = 0; makes = 0; streak = 0; quickTaps = 0;
    scoreEl.textContent = "0";
    pips.forEach((li) => li.classList.remove("is-make", "is-miss", "is-current"));
    results.hidden = true; results.innerHTML = "";
    flash.className = "shot__flash"; flash.innerHTML = "";
    hint.classList.remove("is-hidden"); hint.querySelector("span").textContent = "Hold to shoot. Let go in the green.";
    musicOn = false;
    stage.setSpot(game.spots[0]); showSpot();
  }

  // pointer: the whole stage is the button; keyboard: Space or Enter, held
  const onDown = (e) => {
    if (e.button > 0 || e.target.closest(".shot__results")) return;
    stageEl.setPointerCapture?.(e.pointerId); press(e);
  };
  const onUp = (e) => { if (!e.target.closest?.(".shot__results")) release(e); };
  const onKeyDown = (e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat && !e.target.closest(".shot__results")) press(e); };
  const onKeyUp = (e) => { if (e.key === " " || e.key === "Enter") release(e); };
  stageEl.addEventListener("pointerdown", onDown);
  stageEl.addEventListener("pointerup", onUp);
  stageEl.addEventListener("pointercancel", onUp);
  stageEl.addEventListener("keydown", onKeyDown);
  stageEl.addEventListener("keyup", onKeyUp);
  stageEl.addEventListener("contextmenu", (e) => e.preventDefault());
  const onResize = () => placeMeter();
  window.addEventListener("resize", onResize);
  stage.colorsReady.then(() => { if (phase === "ready" && idx === 0) showSpot(); });
  showSpot();
  raf = requestAnimationFrame(tick);

  // QA hooks (tools/test/shot_game.py)
  window.__shotGame = { state: () => ({ phase, idx, makes, judged, spot: stage.spot.id, tier: tier.id, zone: zoneNow, meterTime: tier.meterTime, shotStart, pressAt }), press, release, judge: (p) => { press(); judge(p); }, next, pickTier, stage };

  return () => {
    cancelAnimationFrame(raf);
    window.removeEventListener("resize", onResize);
    sfx.destroy();
    if (musicOn && phase !== "done") restartMusic();
    delete window.__shotGame;
  };
}
