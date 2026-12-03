// Training screen (was "Levels"; renamed Dec 2), generated from the data file.

import { levelGroups, BONUS } from "../data/levels.js";
import { isLevelUnlocked, isLevelComplete, isStepDone, getStars, getTotals, getBonus, isBonusUnlocked, getLevel } from "../progress.js";
import { levelList, wireList } from "../components/levelList.js";
import { showToast } from "../components/toast.js";
import { go, header, starChip, wireNav } from "../ui.js";

export function renderLevels(root) {
  // one tile per level number; a level with versions sums its versions
  const groups = levelGroups();
  let currentFound = false;
  const items = groups.map((group) => {
    const level = group.levels[0];
    const steps = group.levels.flatMap((l) => l.steps);
    const unlocked = isLevelUnlocked(level);
    const hasContent = steps.length > 0;
    const done = steps.filter((st) => isStepDone(st.id)).length;
    const stars = steps.reduce((n, st) => n + getStars(st.id), 0);
    const versions = group.levels.length > 1;
    const state = !unlocked || !hasContent ? "locked" : group.levels.every(isLevelComplete) ? "done" : "open";
    // (Dec 2) the first open level is "current": gold ring, progress bar, Continue
    const current = state === "open" && !currentFound;
    if (current) currentFound = true;
    const count = `${done}/${steps.length} steps`;
    return {
      id: String(group.num),
      badge: String(group.num),
      // (Dec 1) locked levels still show their name, so he can see what's coming
      label: hasContent ? group.name : "Coming soon",
      sublabel: !hasContent || !unlocked ? "" : state === "done" ? "Done" : versions ? `${group.levels.length} versions \u00b7 ${count}` : count,
      progress: current ? done / steps.length : null,
      end: current ? (done ? "Continue \u203a" : "Start \u203a") : state === "done" ? `\u2605 ${stars}` : state === "open" ? "\u203a" : "",
      state,
      current,
    };
  });

  // bonus games sit right after the level they follow
  for (const bonus of [...BONUS].reverse()) {
    const after = getLevel(bonus.after);
    const at = items.findIndex((it) => it.id === String(after?.num));
    if (at === -1) continue;
    const open = isBonusUnlocked(bonus), b = getBonus(bonus.id);
    items.splice(at + 1, 0, {
      id: `bonus:${bonus.id}`, badge: "\u2605", label: bonus.name, bonus: true,
      sublabel: !open ? `Bonus game \u2013 finish Level ${after.num} to play` : b.plays ? `Bonus game \u2013 best ${b.best}/${bonus.spots.length}` : `Bonus game \u2013 ${bonus.spots.length} shots`,
      end: !open ? "" : b.stars ? `\u2605 ${b.stars}` : "Play \u203a",
      state: open ? (b.stars ? "done" : "open") : "locked",
    });
  }

  root.innerHTML = `
    ${header("Training", "#/home", "topbar--levels", starChip(getTotals().stars))}
    <section class="stack levels-list">${levelList(items)}</section>`;

  wireList(root, (id) => {
    if (id.startsWith("bonus:")) {
      const bonus = BONUS.find((b) => `bonus:${b.id}` === id);
      if (!isBonusUnlocked(bonus)) return showToast(`Finish Level ${getLevel(bonus.after)?.num} to play`);
      return go(`#/${bonus.game}/${bonus.id}`);
    }
    const group = groups.find((g) => String(g.num) === id);
    if (!group.levels.some((l) => l.steps.length)) return showToast("Coming soon!");
    go(`#/level/${id}`);
  });
  wireNav(root);
}
