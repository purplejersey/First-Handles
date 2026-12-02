// Team colors become CSS variables. The avatar's jersey and ball will read
// the same variables later, ready for the customization module.

import { swatchById } from "./data/swatches.js";

const DEFAULT = { primary: "purple", secondary: "gold" };
const BG = "#15111f";   // the lighter end of the page background

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const toHex = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
function luminance(hex) {
  const [r, g, b] = rgb(hex).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function contrast(a, b) {
  const [x, y] = [luminance(a), luminance(b)].sort((m, n) => n - m);
  return (x + 0.05) / (y + 0.05);
}
// Raise the lightness (keeping the hue, and the saturation for real colours)
// in small steps until the colour reaches the target contrast.
function toHsl([r, g, b]) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  if (!d) return [0, 0, l];
  const s = d / (1 - Math.abs(2 * l - 1));
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(h * 60 + 360) % 360, s, l];
}
function fromHsl([h, s, l]) {
  const c = (1 - Math.abs(2 * l - 1)) * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = l - c / 2;
  const [r, g, b] = h < 60 ? [c, x, 0] : h < 120 ? [x, c, 0] : h < 180 ? [0, c, x] : h < 240 ? [0, x, c] : h < 300 ? [x, 0, c] : [c, 0, x];
  return toHex([r, g, b].map((v) => (v + m) * 255));
}
export function readableOn(hex, bg, target) {
  if (contrast(hex, bg) >= target) return hex;
  const [h, s, l] = toHsl(rgb(hex));
  const sat = s < 0.08 ? 0 : Math.max(s, 0.55);           // greys stay grey
  for (let L = l; L <= 1.0001; L += 0.02) {
    const c = fromHsl([h, sat, Math.min(L, 1)]);
    if (contrast(c, bg) >= target) return c;
  }
  return "#ffffff";
}
const bestInk = (hex) => (contrast(hex, "#111111") >= contrast(hex, "#ffffff") ? "#111111" : "#ffffff");

export function applyTheme(profile) {
  const primary = swatchById(profile?.primary || DEFAULT.primary);
  const secondary = swatchById(profile?.secondary || DEFAULT.secondary);
  const root = document.documentElement.style;
  root.setProperty("--primary", primary.hex);
  root.setProperty("--primary-ink", primary.ink);
  // (Dec 2) UI accent: dark team colours (navy, black, forest green...) get
  // lightened toward white until they read clearly on the dark game chrome.
  // The jersey keeps the real colour (--jersey-trim below).
  const accent = readableOn(secondary.hex, BG, 4.5);
  root.setProperty("--secondary", accent);
  root.setProperty("--secondary-ink", accent === secondary.hex ? secondary.ink : bestInk(accent));
  root.setProperty("--jersey", primary.hex);
  root.setProperty("--jersey-trim", secondary.hex);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", "#0b0912");   // dark game chrome
}
