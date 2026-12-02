// Levels screen, generated from the data file.

import { levelGroups } from "../data/levels.js";
import { isLevelUnlocked, isLevelComplete, isStepDone, getStars } from "../progress.js";
import { levelList, wireList } from "../components/levelList.js";
import { showToast } from "../components/toast.js";
import { go, header, wireNav } from "../ui.js";

export function renderLevels(root) {
  // one tile per level number; a level with versions sums its versions
  const groups = levelGroups();
  const items = groups.map((group) => {
    const level = group.levels[0];
    const steps = group.levels.flatMap((l) => l.steps);
    const unlocked = isLevelUnlocked(level);
    const hasContent = steps.length > 0;
    const done = steps.filter((st) => isStepDone(st.id)).length;
    const stars = steps.reduce((n, st) => n + getStars(st.id), 0);
    const versions = group.levels.length > 1;
    return {
      id: String(group.num),
      label: `Level ${group.num}`,
      // (Dec 1) locked levels still show their name, so he can see what's coming
      sublabel: hasContent ? (versions ? `${group.name} · ${group.levels.length} versions` : level.title) : unlocked ? "Coming soon" : "Locked",
      meta: unlocked && hasContent ? `${done}/${steps.length} steps  ·  \u2605 ${stars}/${steps.length * 3}` : "",
      progress: unlocked && hasContent ? done / steps.length : null,
      state: !unlocked ? "locked" : group.levels.every(isLevelComplete) ? "done" : "open",
    };
  });

  root.innerHTML = `
    ${header("Levels", "#/home")}
    <section class="stack">${levelList(items)}</section>`;

  wireList(root, (id) => {
    const group = groups.find((g) => String(g.num) === id);
    if (!group.levels.some((l) => l.steps.length)) return showToast("Coming soon!");
    go(`#/level/${id}`);
  });
  wireNav(root);
}
