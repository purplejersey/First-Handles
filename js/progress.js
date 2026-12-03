// Saved profile + progress, kept in this browser only (no sync in v1).
// Completions are recorded per step so rewards can attach to them later.

import { LEVELS, BONUS } from "./data/levels.js";

const KEY = "firstHandles.v1";

function blank() {
  return { profile: null, completions: {} };
}

let state = load();

function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return blank();
    const parsed = JSON.parse(raw);
    return { ...blank(), ...parsed, completions: parsed.completions || {} };
  } catch {
    return blank();
  }
}

function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    // Storage full or blocked: the app keeps working for this visit.
  }
}

// ---------- profile ----------
export function getProfile() {
  return state.profile;
}

export function setProfile(profile) {
  state.profile = profile;
  save();
}

// ---------- lookups ----------
export function getLevel(levelId) {
  return LEVELS.find((l) => String(l.id) === String(levelId)) || null;
}

export function findStep(stepId) {
  for (const level of LEVELS) {
    const index = level.steps.findIndex((s) => s.id === stepId);
    if (index !== -1) return { level, step: level.steps[index], index };
  }
  return null;
}

// ---------- status ----------
export function isStepDone(stepId) {
  return Boolean(state.completions[stepId]);
}

export function isLevelComplete(level) {
  return !level.preview && level.steps.length > 0 && level.steps.every((s) => isStepDone(s.id));
}

export function isLevelUnlocked(level) {
  if (isDevMode() && level.steps.length > 0) return true;
  const index = LEVELS.indexOf(level);
  if (index <= 0) return true;
  // (Dec 1) a level he has already started stays open, so splitting a level
  // into versions never locks him out of levels he had reached
  if (level.steps.some((s) => isStepDone(s.id))) return true;
  return isLevelComplete(LEVELS[index - 1]);
}

export function isStepUnlocked(stepId) {
  const found = findStep(stepId);
  if (!found || !isLevelUnlocked(found.level)) return false;
  if (isDevMode() || found.index === 0) return true;
  return isStepDone(found.level.steps[found.index - 1].id);
}

// ---------- the single "step complete" signal ----------
// Everything that finishes a step (Done button now, camera counting later)
// calls this one function. Listeners can react via the "stepcomplete" event.
export function completeStep(stepId) {
  const found = findStep(stepId);
  if (!found) return null;
  const wasLevelComplete = isLevelComplete(found.level);
  const now = new Date().toISOString();
  const prev = state.completions[stepId];
  state.completions[stepId] = {
    count: (prev?.count || 0) + 1,
    stars: prev?.stars || 1,
    firstAt: prev?.firstAt || now,
    lastAt: now,
  };
  save();
  const result = {
    stepId,
    level: found.level,
    firstTime: !prev,
    levelJustCompleted: !wasLevelComplete && isLevelComplete(found.level),
    isLastStep: found.index === found.level.steps.length - 1,
  };
  window.dispatchEvent(new CustomEvent("stepcomplete", { detail: result }));
  return result;
}

// ---------- stars (honor system, best per step, never goes down) ----------
export function getStars(stepId) {
  const c = state.completions[stepId];
  return c ? c.stars || 1 : 0;
}

// exact: true sets the stars as picked, even lower (Dec 2: Jon wants him to be
// able to fix an accidental tap or rethink a step from the level page).
export function setStars(stepId, stars, exact = false) {
  const c = state.completions[stepId];
  if (!c) return 0;
  const n = Math.min(3, Math.max(1, Number(stars) || 1));
  c.stars = exact ? n : Math.max(c.stars || 1, n);
  save();
  return c.stars;
}

/** Totals for the player card: steps finished, stars earned, reps (times finished). */
export function getTotals() {
  const all = Object.values(state.completions);
  const bonusStars = Object.values(state.bonus || {}).reduce((n, b) => n + (b.stars || 0), 0);
  return {
    steps: all.length,
    stars: all.reduce((n, c) => n + (c.stars || 1), 0) + bonusStars,
    reps: all.reduce((n, c) => n + (c.count || 1), 0),
  };
}

// ---------- bonus games (best score + stars, never go down) ----------
// Saved per bonus: { tier (last picked), tiers: { <tier id>: { best, stars, plays } } }. A save
// from before tiers ({ best, stars, plays }) is the first tier's.
export function getBonus(id) {
  const b = (state.bonus && state.bonus[id]) || {};
  const tiers = b.tiers || (b.plays ? { [firstTier(id)]: { best: b.best, stars: b.stars, plays: b.plays } } : {});
  const all = Object.values(tiers);
  return {
    tier: b.tier || firstTier(id), tiers,
    best: Math.max(0, ...all.map((t) => t.best || 0)), stars: all.reduce((n, t) => n + (t.stars || 0), 0), plays: all.reduce((n, t) => n + (t.plays || 0), 0),
  };
}
const firstTier = (id) => BONUS.find((b) => b.id === id)?.tiers?.[0]?.id || "rookie";
export function getBonusTier(id, tier) { return getBonus(id).tiers[tier] || { best: 0, stars: 0, plays: 0 }; }
export function isBonusTierUnlocked(id, tier) {
  const t = bonusById(id)?.tiers?.find((x) => x.id === tier);
  if (!t) return false;
  if (!t.unlock || isDevMode()) return true;
  return getBonusTier(id, t.unlock.tier).stars >= t.unlock.stars;
}
export function setBonusTier(id, tier) {
  state.bonus ||= {};
  const b = getBonus(id);
  state.bonus[id] = { tier, tiers: b.tiers };
  save();
}
export function isBonusUnlocked(bonus) {
  if (isDevMode()) return true;
  const level = getLevel(bonus.after);
  return Boolean(level && isLevelComplete(level));
}
/** Saves a finished round at a tier; returns { best, stars, plays, newBest, unlocked: [tier ids] }. */
export function saveBonusRound(id, score, stars, tier = firstTier(id)) {
  state.bonus ||= {};
  const tiersOf = bonusById(id)?.tiers || [];
  const lockedBefore = tiersOf.filter((t) => !isBonusTierUnlocked(id, t.id)).map((t) => t.id);
  const b = getBonus(id), prev = getBonusTier(id, tier);
  const next = { best: Math.max(prev.best, score), stars: Math.max(prev.stars, stars), plays: prev.plays + 1 };
  state.bonus[id] = { tier, tiers: { ...b.tiers, [tier]: next } };
  save();
  return { ...next, newBest: score > prev.best, unlocked: lockedBefore.filter((t) => isBonusTierUnlocked(id, t)) };
}
export const bonusById = (id) => BONUS.find((b) => b.id === id) || null;

// ---------- developer mode (testing only) ----------
// Opens playable levels and steps and shows a Skip button in drills.
export function isDevMode() {
  return Boolean(state.dev);
}

export function setDevMode(on) {
  state.dev = Boolean(on);
  save();
}

// ---------- music (on by default, saved on this device) ----------
export function isMusicOn() {
  return state.music !== false;
}

export function setMusicOn(on) {
  state.music = Boolean(on);
  save();
}

// For testing on devices. Parent controls come later.
export function resetProgress() {
  state.completions = {};
  state.bonus = {};
  save();
}
