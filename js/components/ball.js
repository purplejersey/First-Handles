// The ball as a swappable style: one sprite sheet per style, a full turn about the spin axis
// in BALL_FRAMES frames (8 x 6 grid of CELL px cells), the same sheet the drills use.
// A new ball style = a new sheet with the same grid, size and centre (docs/LAYER_BOUNDS.md
// "Gear slots"). Used by the shot game; the drills still draw their own copy (drillAnimation.js).
export const BALL_FRAMES = 48, BALL_COLS = 8, BALL_CELL = 256;
const DEFAULT_SHEET = new URL("../../assets/avatar/ball_spin.webp", import.meta.url).href;

/** Ball markup centred on (0, 0) with radius r; move it with a transform on a parent. */
export function ballSprite(r, sheet = DEFAULT_SHEET) {
  return `<svg data-ball-inner x="${-r}" y="${-r}" width="${2 * r}" height="${2 * r}" viewBox="0 0 ${BALL_CELL} ${BALL_CELL}" overflow="hidden">
      <image href="${sheet}" width="${BALL_CELL * BALL_COLS}" height="${BALL_CELL * BALL_FRAMES / BALL_COLS}"/>
    </svg>`;
}

/** Show spin frame `frame` (any integer; wraps). */
export function setBallFrame(inner, frame) {
  const f = ((Math.round(frame) % BALL_FRAMES) + BALL_FRAMES) % BALL_FRAMES;
  inner.setAttribute("viewBox", `${(f % BALL_COLS) * BALL_CELL} ${Math.floor(f / BALL_COLS) * BALL_CELL} ${BALL_CELL} ${BALL_CELL}`);
}
