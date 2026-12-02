// A level's page (Dec 2, design "A+"): a ball badge header, version tabs
// (Waist / Knee / Ankle) when the level has versions, and the chosen
// version's steps. #/level/1 opens the version he's working on;
// #/level/1b opens Knee-High directly.

import { getLevel, getStars, isLevelComplete, isLevelUnlocked, isStepDone, isStepUnlocked, setStars } from "../progress.js";
import { levelGroups, groupOf } from "../data/levels.js";
import { reviewHtml, starString } from "./nicework.js";
import { ballBadge, levelList, wireList } from "../components/levelList.js";
import { escapeHtml, go, handLabel, starChip, wireNav } from "../ui.js";

const starsOf = (levels) => levels.flatMap((l) => l.steps).reduce((n, st) => n + getStars(st.id), 0);
const maxOf = (levels) => levels.flatMap((l) => l.steps).length * 3;

export function renderLevel(root, levelId) {
  const group = levelGroups().find((g) => String(g.num) === String(levelId) && g.levels.length > 1);
  // #/level/<num> picks the first unfinished open version
  const level = group
    ? group.levels.find((l) => isLevelUnlocked(l) && !isLevelComplete(l)) ?? group.levels[0]
    : getLevel(levelId);
  if (!level || !level.steps.length || !isLevelUnlocked(level)) {
    go("#/levels");
    return;
  }
  const siblings = groupOf(level).levels;
  const versions = siblings.length > 1;

  let currentFound = false;
  const items = level.steps.map((step, i) => {
    const done = isStepDone(step.id);
    const state = done ? "done" : isStepUnlocked(step.id) ? "open" : "locked";
    const current = state === "open" && !currentFound;
    if (current) currentFound = true;
    return {
      id: step.id,
      badge: String(i + 1),
      label: handLabel(step.hand),
      sublabel: `Step ${i + 1} \u00b7 ${step.seconds} seconds`,
      end: done ? starString(getStars(step.id)) : current ? "Start \u203a" : "",
      edit: done,
      state,
      current,
    };
  });

  const tabs = versions ? `
    <div class="version-tabs" role="tablist" aria-label="Versions">
      ${siblings.map((v) => {
        const open = isLevelUnlocked(v);
        const mark = isLevelComplete(v) ? " \u2713" : "";
        return `<button role="tab" class="version-tab${isLevelComplete(v) ? " version-tab--done" : ""}" data-version="${escapeHtml(String(v.id))}"
          aria-selected="${v === level}" ${open ? "" : "disabled"}>${escapeHtml(v.version.split("-")[0])}${mark}${open ? "" : " \ud83d\udd12"}</button>`;
      }).join("")}
    </div>
    <p class="version-sub"><b>${escapeHtml(level.version)}</b> \u00b7 ${level.steps.filter((st) => isStepDone(st.id)).length}/${level.steps.length} steps \u00b7 \u2605 ${starsOf([level])}/${maxOf([level])}</p>` : "";

  root.innerHTML = `
    <header class="topbar topbar--level">
      <button class="btn-back" data-go="#/levels" aria-label="Back">&larr; Back</button>
      ${ballBadge("open", level.num ?? level.id, " ball--head")}
      <h1><span class="topbar__kicker">Level ${escapeHtml(String(level.num ?? level.id))}</span>${escapeHtml(versions ? level.name : level.title)}</h1>
      ${starChip(`${starsOf(siblings)}/${maxOf(siblings)}`)}
    </header>
    <section class="stack level-page">${tabs}${levelList(items)}</section>`;

  root.querySelectorAll("[data-version]").forEach((tab) =>
    tab.addEventListener("click", () => go(`#/level/${tab.dataset.version}`)));
  wireList(root, (stepId) => go(`#/drill/${stepId}`));
  root.querySelectorAll("[data-edit]").forEach((btn) =>
    btn.addEventListener("click", () => editStars(root, level, btn.dataset.edit, levelId)));
  wireNav(root);
}

// (Dec 2) Change a finished step's stars: same choices as after the drill,
// saved exactly as picked (can go down too).
function editStars(root, level, stepId, levelId) {
  const step = level.steps.find((st) => st.id === stepId);
  const i = level.steps.indexOf(step) + 1;
  const sheet = document.createElement("div");
  sheet.className = "sheet";
  sheet.innerHTML = `
    <div class="sheet__card" role="dialog" aria-modal="true" aria-label="Change stars">
      <p class="sheet__kicker">Step ${i} \u00b7 ${escapeHtml(handLabel(step.hand))} \u00b7 ${step.seconds}s</p>
      ${reviewHtml(step, getStars(stepId), "Change your stars")}
      <div class="sheet__actions">
        <button class="btn btn-big btn-quiet" data-sheet="cancel">Cancel</button>
        <button class="btn btn-big" data-sheet="save">Save</button>
      </div>
    </div>`;
  sheet.querySelector(".review__best")?.remove();
  sheet.querySelector(".review__hint").textContent = "Tap the stars you really earned";
  let picked = getStars(stepId);
  const close = () => { sheet.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  sheet.querySelectorAll(".star-opt").forEach((opt) => opt.addEventListener("click", () => {
    picked = Number(opt.dataset.stars);
    sheet.querySelectorAll(".star-opt").forEach((o) => o.setAttribute("aria-checked", String(o === opt)));
  }));
  sheet.querySelector('[data-sheet="cancel"]').addEventListener("click", close);
  sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
  sheet.querySelector('[data-sheet="save"]').addEventListener("click", () => {
    setStars(stepId, picked, true);
    close();
    renderLevel(root, levelId);
  });
  document.addEventListener("keydown", onKey);
  document.body.append(sheet);
  sheet.querySelector('.star-opt[aria-checked="true"]')?.focus();
}
