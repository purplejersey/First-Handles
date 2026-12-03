// Swappable layout for the Levels screens. Today: a clean list with
// basketball badges (Dec 2, design "A+"). A game-style path map can replace
// this file without touching the data (parked in the brief).
// items: [{ id, label, sublabel?, badge?, end?, progress? (0..1),
//           state: "open"|"done"|"locked", current?, edit? (pencil button) }]

import { escapeHtml } from "../ui.js";

const CHECK = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>`;
const LOCK = `<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>`;
const SEAMS = `<svg class="ball__seams" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 0v40M0 20h40M7 4c6 8 6 24 0 32M33 4c-6 8-6 24 0 32"/></svg>`;

// A little basketball with a number, a check (done) or a lock inside.
export function ballBadge(state, text, extra = "") {
  const inner = state === "done" ? CHECK : state === "locked" ? LOCK : `<span>${escapeHtml(String(text))}</span>`;
  return `<span class="ball ball--${state}${extra}" aria-hidden="true">${SEAMS}${inner}</span>`;
}

export function levelList(items) {
  return `
    <ol class="tile-list">
      ${items.map((item) => `
        <li>
          <button class="tile tile--${item.state}${item.current ? " tile--current" : ""}${item.bonus ? " tile--bonus" : ""}" data-id="${escapeHtml(item.id)}"
            ${item.state === "locked" ? 'aria-disabled="true"' : ""}>
            ${ballBadge(item.state, item.badge ?? "")}
            <span class="tile__body">
              <span class="tile__label">${escapeHtml(item.label)}</span>
              ${item.sublabel ? `<span class="tile__sub">${escapeHtml(item.sublabel)}</span>` : ""}
              ${item.progress != null ? `<span class="tile__bar" aria-hidden="true"><i style="width:${Math.round(item.progress * 100)}%"></i></span>` : ""}
            </span>
            ${item.end && !item.edit ? `<span class="tile__end">${escapeHtml(item.end)}</span>` : ""}
          </button>
          ${item.edit ? `<button class="tile__edit" data-edit="${escapeHtml(item.id)}" aria-label="Change stars for ${escapeHtml(item.label)}">
            <span class="tile__end">${escapeHtml(item.end)}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16v4zM14 6l4 4"/></svg></button>` : ""}
        </li>`).join("")}
    </ol>`;
}

// Calls onSelect(id) for open/done tiles; locked tiles give a little shake.
export function wireList(root, onSelect) {
  root.querySelectorAll(".tile").forEach((tile) => {
    tile.addEventListener("click", () => {
      if (tile.classList.contains("tile--locked")) {
        tile.classList.remove("shake");
        void tile.offsetWidth;
        tile.classList.add("shake");
        return;
      }
      onSelect(tile.dataset.id);
    });
  });
}
