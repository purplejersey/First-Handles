// Drill flow: tutorial loops with tips -> Start -> 3-2-1 -> timer runs next
// to the looping animation -> timer ends -> Done. "Lost it" (any time, even
// right at the end) pauses until he taps "I'm ready", then restarts in full.

import { restartMusic, setTrack, preloadDrillMusic } from "../music.js";
import { DRILLS, DRILL_TIPS } from "../data/levels.js";
import { completeStep, findStep, getProfile, isDevMode, isMusicOn, isStepUnlocked } from "../progress.js";
import { drillAnimation, mountDrillAnimation, prepareDrill } from "../components/drillAnimation.js";
import { setPendingResult } from "./nicework.js";
import { escapeHtml, go, handLabel, wireNav } from "../ui.js";

function createCountdownSound() {
  let context;
  function playTone(frequency, volume, duration, type = "sine") {
    if (!context || !isMusicOn() || document.hidden) return;
    const now = context.currentTime;
    const oscillator = context.createOscillator();
    const envelope = context.createGain();
    oscillator.type = type;
    oscillator.frequency.value = frequency;
    envelope.gain.setValueAtTime(0, now);
    envelope.gain.linearRampToValueAtTime(volume, now + 0.009);
    envelope.gain.exponentialRampToValueAtTime(0.001, now + duration);
    oscillator.connect(envelope);
    envelope.connect(context.destination);
    oscillator.start(now);
    oscillator.stop(now + duration + 0.01);
  }
  return {
    prepare() {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      try {
        context ??= new AudioContextClass();
        context.resume().catch(() => {});
      } catch {
        // Keep the visual countdown available if Web Audio is disabled.
      }
    },
    tick(number) {
      playTone([0, 880, 700, 560][number], 0.22, 0.18);
    },
    // Last 5 seconds: loud enough to hear over the drill music. A bright
    // triangle beep plus a sine an octave up so it cuts through the beat.
    finalTick() {
      playTone(988, 0.5, 0.16, "triangle");
      playTone(1976, 0.12, 0.12);
    },
    // Time's up at 0: a longer, lower horn.
    endHorn() {
      playTone(523, 0.45, 0.55, "triangle");
      playTone(784, 0.3, 0.55, "triangle");
    },
    destroy() {
      context?.close().catch(() => {});
    }
  };
}

// The drill screen appears complete: everything it draws is loaded, recoloured and decoded first
// (prepareDrill, started early by the app), and it stays hidden for the frame its images take to
// confirm. Until then the previous screen stays up. (Dec 3, Jon: "no spawning or loading that takes
// place after we begin seeing the drill screen".)
export function renderDrill(root, stepId) {
  const ready = prepareDrill();
  let cleanup = null, cancelled = false;
  const show = () => {
    if (cancelled) return;
    root.classList.add("is-preparing");
    cleanup = renderDrillNow(root, stepId) || null;
    const imgs = [...root.querySelectorAll(".anim__svg image")];
    const cap = new Promise((res) => setTimeout(res, 1200));          // never stuck hidden
    Promise.race([Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => {}) : null))), cap])
      .then(() => { if (!cancelled) root.classList.remove("is-preparing"); });
  };
  if (ready.done) show();
  else Promise.race([ready, new Promise((res) => setTimeout(res, 2500))]).then(show);
  return () => { cancelled = true; root.classList.remove("is-preparing"); if (cleanup) cleanup(); };
}

function renderDrillNow(root, stepId) {
  const found = findStep(stepId);
  if (!found || !isStepUnlocked(stepId)) {
    go("#/levels");
    return;
  }
  const { level, step } = found;
  const tips = DRILL_TIPS[step.drill]?.key || [];

  root.innerHTML = `
    <header class="topbar topbar--drill">
      <button class="btn-back" data-go="#/level/${level.id}" aria-label="Back">&larr; Back</button>
      <h1><span class="topbar__kicker">Step ${level.num ?? level.id}-${level.steps.indexOf(step) + 1} · ${escapeHtml(handLabel(step.hand))}</span>${escapeHtml(level.title)}</h1>
    </header>
    <section class="drill" data-phase="intro">
      <div class="drill__stage">${drillAnimation({ drill: step.drill, hand: step.hand, view: DRILLS[step.drill]?.view || "mirror", number: getProfile()?.number ?? "", closeFrame: true })}
        <div class="court-hud"><span>${step.hand === "both" ? "Use both hands" : `Copy with your ${handLabel(step.hand).toLowerCase()}`}</span>
          <button type="button" class="court-speed" data-act="slow" aria-pressed="false" aria-label="Half-speed demonstration">½×</button>
        </div>${isDevMode() ? `<button class="dev-skip" data-act="skip" title="Developer mode: jump to time's up">Skip &#9197;</button>` : ""}
        <div class="countdown" aria-live="assertive"></div>
      </div>
      <div class="drill__panel">
        <div class="timer" aria-live="off">
          <span class="timer__label"></span>
          <svg class="timer__ring" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="45" pathLength="100"/><circle class="timer__arc" cx="50" cy="50" r="45" pathLength="100"/></svg>
          <span class="timer__value">${step.seconds}</span>
        </div>
        <div class="drill__actions">
          <p id="practice-duration" class="practice-duration">${step.seconds}-second set</p>
          <button class="btn btn-huge practice-start" data-act="start" aria-describedby="practice-duration">Start drill</button>
          <button class="btn btn-huge" data-act="ready">I'm ready</button>
          <button class="btn btn-huge btn-done" data-act="done">Done</button>
          <button class="btn btn-huge btn-lost" data-act="lost">Lost it</button>
        </div>
        ${tips.length ? `<details class="practice-tips">
          <summary>Dribble tips</summary>
          <ul class="tips">${tips.map((tip) => `<li>${escapeHtml(tip)}</li>`).join("")}</ul>
        </details>` : ""}
      </div>
    </section>`;

  const section = root.querySelector(".drill");
  const value = root.querySelector(".timer__value");
  const label = root.querySelector(".timer__label");
  const countdown = root.querySelector(".countdown");
  const arc = root.querySelector(".timer__arc");
  let timers = [];
  let wakeLock = null;
  const tipsBox = root.querySelector(".practice-tips");
  if (tipsBox && matchMedia("(orientation: landscape) and (min-height: 500px)").matches) tipsBox.open = true;
  const anim = mountDrillAnimation(root.querySelector(".drill__stage"));
  const countdownSound = createCountdownSound();
  anim.setPhase("intro");
  const slow = root.querySelector('[data-act="slow"]');
  slow.addEventListener("click", () => {
    const enabled = slow.getAttribute("aria-pressed") === "false";
    slow.setAttribute("aria-pressed", String(enabled));
    anim.setSpeed(enabled ? 0.5 : 1);
  });

  // The animation follows the drill phase (loops, or freezes in the stance).
  const setPhase = (phase) => {
    section.dataset.phase = phase;
    if (phase !== "running") value.classList.remove("timer__value--final");
    anim.setPhase(phase);
  };
  const clearTimers = () => { timers.forEach(clearInterval); timers = []; };

  function startCountdown() {
    clearTimers();
    setTrack(null);
    countdownSound.prepare();
    setPhase("countdown");
    value.textContent = step.seconds;
    arc.style.strokeDashoffset = "0";
    label.textContent = "Get ready";
    keepAwake();
    let n = 3;
    const show = (text) => {
      countdown.textContent = text;
      if (typeof text === "number") countdownSound.tick(text);
    };
    show(n);
    timers.push(setInterval(() => {
      n -= 1;
      if (n > 0) {
        show(n);
      } else {
        show("GO!");
        setTimeout(() => { if (countdown.textContent === "GO!") countdown.textContent = ""; }, 650);
        startTimer();
      }
    }, 1000));
  }

  function startTimer() {
    clearTimers();
    setPhase("running");
    label.textContent = "Time left";
    const end = performance.now() + step.seconds * 1000;
    setTrack("drill", { restart: true });
    let previous;
    const updateTimer = () => {
      const left = Math.max(0, Math.ceil((end - performance.now()) / 1000));
      if (left === previous) return;
      previous = left;
      value.textContent = left;
      arc.style.strokeDashoffset = String(100 * (1 - left / step.seconds));
      const finalSeconds = left > 0 && left <= 5;
      value.classList.toggle("timer__value--final", finalSeconds);
      if (finalSeconds) countdownSound.finalTick();
      if (left <= 0) finish();
    };
    timers.push(setInterval(updateTimer, 100));
    updateTimer();
  }

  function finish() {
    clearTimers();
    setPhase("finished");
    countdownSound.endHorn();
    restartMusic();                                  // menu track from the top each time a drill ends
    label.textContent = "Time’s up";
    value.textContent = "0";
    arc.style.strokeDashoffset = "100";
    releaseAwake();
    root.querySelector('[data-act="done"]').focus();
  }

  async function keepAwake() {
    try { wakeLock = await navigator.wakeLock?.request("screen"); } catch { wakeLock = null; }
  }
  function releaseAwake() {
    try { wakeLock?.release(); } catch { /* ignore */ }
    wakeLock = null;
  }

  // Lost it: stop and wait until he says he's ready (timer restarts in full).
  function pause() {
    clearTimers();
    setTrack(null);
    countdown.textContent = "";
    setPhase("paused");
    label.textContent = "Reset your stance";
    value.textContent = step.seconds;
    releaseAwake();
    root.querySelector('[data-act="ready"]').focus();
  }

  preloadDrillMusic();
  root.querySelector('[data-act="start"]').addEventListener("click", () => {
    slow.setAttribute("aria-pressed", "false");
    anim.setSpeed(1);
    startCountdown();
  });
  root.querySelector('[data-act="lost"]').addEventListener("click", pause);
  root.querySelector('[data-act="ready"]').addEventListener("click", startCountdown);
  root.querySelector('[data-act="done"]').addEventListener("click", () => {
    // Saved right here, the moment Done is tapped.
    setPendingResult(completeStep(step.id));
    go(`#/done/${step.id}`);
  });

  // Developer mode only: jump straight to "time's up" (he still taps Done).
  root.querySelector('[data-act="skip"]')?.addEventListener("click", () => {
    countdown.textContent = "";
    finish();
  });

  wireNav(root);

  return () => { clearTimers(); releaseAwake(); anim.destroy(); countdownSound.destroy(); setTrack("menu"); };
}
