// A level's step list (e.g. 1-1 to 1-6).

import { getLevel, getStars, isLevelComplete, isLevelUnlocked, isStepDone, isStepUnlocked } from "../progress.js";
import { levelGroups, groupOf } from "../data/levels.js";
import { starString } from "./nicework.js";
import { levelList, wireList } from "../components/levelList.js";
import { go, handLabel, header, wireNav } from "../ui.js";

// (Dec 1) #/level/1 = Level 1's versions (Waist-High, Knee-High, Ankle-Low)
function renderVersions(root, group) {
  const items = group.levels.map((level) => {
    const unlocked = isLevelUnlocked(level);
    const done = level.steps.filter((st) => isStepDone(st.id)).length;
    const stars = level.steps.reduce((n, st) => n + getStars(st.id), 0);
    return {
      id: String(level.id),
      label: level.version,
      sublabel: unlocked ? `${done}/${level.steps.length} steps` : "Locked",
      meta: unlocked ? `\u2605 ${stars}/${level.steps.length * 3}` : "",
      progress: unlocked ? done / level.steps.length : null,
      state: !unlocked ? "locked" : isLevelComplete(level) ? "done" : "open",
    };
  });
  root.innerHTML = `
    ${header(`Level ${group.num}: ${group.name}`, "#/levels")}
    <section class="stack">${levelList(items)}</section>`;
  wireList(root, (id) => go(`#/level/${id}`));
  wireNav(root);
}

export function renderLevel(root, levelId) {
  const group = levelGroups().find((g) => String(g.num) === String(levelId) && g.levels.length > 1);
  if (group) {
    if (!isLevelUnlocked(group.levels[0])) { go("#/levels"); return; }
    renderVersions(root, group);
    return;
  }
  const level = getLevel(levelId);
  if (!level || !level.steps.length || !isLevelUnlocked(level)) {
    go("#/levels");
    return;
  }

  const items = level.steps.map((step, i) => ({
    id: step.id,
    label: `Step ${i + 1}`,
    sublabel: `${handLabel(step.hand)} · ${step.seconds}s`,
    meta: isStepDone(step.id) ? starString(getStars(step.id)) : "",
    state: isStepDone(step.id) ? "done" : isStepUnlocked(step.id) ? "open" : "locked",
  }));

  root.innerHTML = `
    ${header(`Level ${level.num ?? level.id}: ${level.title}`, groupOf(level).levels.length > 1 ? `#/level/${level.num}` : "#/levels")}
    <section class="stack">${levelList(items)}</section>`;

  wireList(root, (stepId) => go(`#/drill/${stepId}`));
  wireNav(root);
}
