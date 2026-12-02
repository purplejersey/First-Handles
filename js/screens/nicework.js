// "Nice work!" screen after every step. Stays until he picks:
// Next step / Retry / Back. Completion was already saved on Done.
// Post-drill review: he taps the stars he earned (honor system). Saved on tap;
// the best per step is kept and never goes down.

import { findStep, getProfile, getStars, isLevelUnlocked, isStepDone, setStars } from "../progress.js";
import { DRILL_TIPS, LEVELS, groupOf } from "../data/levels.js";
import { showCelebration } from "../components/celebration.js";
import { escapeHtml, go, wireNav } from "../ui.js";

let pending = null;

export function starString(n) {
  return "\u2605".repeat(n) + "\u2606".repeat(3 - n);
}
export function setPendingResult(result) { pending = result; }

export function renderNiceWork(root, stepId) {
  const found = findStep(stepId);
  if (!found || !isStepDone(stepId)) {
    go("#/levels");
    return;
  }
  const { level, step, index } = found;
  const next = level.steps[index + 1];
  const isLast = !next;
  // (Dec 1) last step of a level: offer the next level (e.g. Waist-High -> Knee-High)
  const nextLevel = isLast ? LEVELS[LEVELS.indexOf(level) + 1] : null;
  const nextLevelGo = nextLevel?.steps.length && isLevelUnlocked(nextLevel) ? `#/level/${nextLevel.id}` : "";
  const profile = getProfile();

  root.innerHTML = `
    <section class="nicework stack center">
      <div class="bcast">
        <div class="bcast__band">
          <span class="bcast__kicker">Step ${escapeHtml(`${level.num ?? level.id}-${index + 1}`)} complete</span>
          <h1 class="bcast__title">Nice work!</h1>
        </div>
        <div class="bcast__tag"><b>#${escapeHtml(profile.number ?? "")}</b> ${escapeHtml(profile.name)}</div>
      </div>
      <div class="nicework__body">
      ${reviewHtml(step)}
      <div class="stack actions">
        ${next ? `<button class="btn btn-huge" data-go="#/drill/${next.id}">Next step</button>` : ""}
        ${nextLevelGo ? `<button class="btn btn-huge" data-go="${nextLevelGo}">Next level: ${escapeHtml(nextLevel.version || nextLevel.name)}</button>` : ""}
        <div class="actions__row">
          <button class="btn btn-big btn-quiet" data-go="#/drill/${step.id}">Retry</button>
          <button class="btn btn-big btn-quiet" data-go="${!isLast ? `#/level/${level.id}` : groupOf(level).levels.length > 1 ? `#/level/${level.num}` : "#/levels"}">Back</button>
        </div>
      </div>
      </div>
    </section>`;
  wireNav(root);
  wireReview(root, step);

  // Celebrate only right after Done (not on a page reload).
  if (pending && pending.stepId === stepId) {
    const result = pending;
    pending = null;
    if (result.levelJustCompleted) {
      showCelebration({ kind: "level", title: `${level.title} Complete!` });
    } else {
      showCelebration({ kind: "step", title: "Step complete!" });
    }
  }
}

// ---------- post-drill review ----------
export function reviewHtml(step, selected = 1, title = "How did it go?") {
  const challenges = DRILL_TIPS[step.drill]?.stars || {};
  const options = [
    { n: 1, text: "Finished the time" },
    { n: 2, text: challenges[2] },
    { n: 3, text: challenges[3] },
  ].filter((o) => o.text);
  return `
    <div class="review">
      <h2 class="review__title">${escapeHtml(title)}</h2>
      <p class="review__hint">Tap the stars you earned</p>
      <div class="review__options" role="radiogroup" aria-label="Stars earned">
        ${options.map((o) => `
          <button class="star-opt" role="radio" aria-checked="${o.n === selected}" data-stars="${o.n}">
            <span class="star-opt__stars" aria-hidden="true">${starString(o.n)}</span>
            <span class="star-opt__text">${escapeHtml(o.text)}</span>
          </button>`).join("")}
      </div>
      <p class="review__best" aria-live="polite"></p>
    </div>`;
}

function wireReview(root, step) {
  const best = root.querySelector(".review__best");
  const showBest = () => { best.textContent = `Your best: ${starString(getStars(step.id))}`; };
  root.querySelectorAll(".star-opt").forEach((btn) => {
    btn.addEventListener("click", () => {
      root.querySelectorAll(".star-opt").forEach((b) => b.setAttribute("aria-checked", String(b === btn)));
      setStars(step.id, btn.dataset.stars);
      showBest();
    });
  });
  showBest();
}
