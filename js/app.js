// Router: turns the URL hash into a screen.
// #/setup  #/edit  #/home  #/levels  #/level/1  #/drill/1-1  #/done/1-1  #/shot/hot-shot

import { getProfile } from "./progress.js";
import { applyTheme } from "./theme.js";
import { renderSetup } from "./screens/setup.js";
import { renderHome } from "./screens/home.js";
import { renderLevels } from "./screens/levels.js";
import { renderLevel } from "./screens/level.js";
import { renderDrill } from "./screens/drill.js";
import { renderNiceWork } from "./screens/nicework.js";
import { renderShotGame } from "./screens/shot.js";
import { prepareDrill } from "./components/drillAnimation.js";
import { prepareShot } from "./components/shotStage.js";
import { initMusic } from "./music.js";
import { showTitleScreen } from "./components/titleScreen.js";

const app = document.getElementById("app");
let cleanup = null;

// (Dec 2, Jon: "a stutter... that follows the clicks... almost feels like a
// browser page loading") the old screen used to vanish at once and every block of
// the new one faded in from invisible, so the first frame after a tap was empty.
// Now the browser crossfades the old screen straight into the new one (View
// Transitions); older browsers just switch instantly. Reduced motion: no fade.
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
let firstRoute = true;
function route() {
  const canFade = !firstRoute && document.startViewTransition && !reduceMotion.matches;
  firstRoute = false;
  if (!canFade) { showRoute(); return; }
  // a second tap or a redirect mid-fade makes the browser skip the first fade
  // and reject its promises: that's expected, so keep it out of the console
  const t = document.startViewTransition(showRoute);
  t.ready.catch(() => {}); t.finished.catch(() => {});
}

function showRoute() {
  if (cleanup) { cleanup(); cleanup = null; }
  document.getElementById("overlay-root").innerHTML = "";

  const profile = getProfile();
  applyTheme(profile);

  const [name, arg] = location.hash.replace(/^#\/?/, "").split("/");

  if (!profile && name !== "setup") {
    location.replace("#/setup");
    return;
  }

  const screens = {
    setup: () => renderSetup(app, { editing: false }),
    edit: () => renderSetup(app, { editing: true }),
    home: () => renderHome(app),
    levels: () => renderLevels(app),
    level: () => renderLevel(app, arg),
    drill: () => renderDrill(app, arg),
    done: () => renderNiceWork(app, arg),
    shot: () => renderShotGame(app, arg),
  };

  const render = screens[name];
  if (!render) {
    location.replace(profile ? "#/home" : "#/setup");
    return;
  }
  cleanup = render() || null;
  // get the next screens ready while this one is up: the player in the current colours, ball, court
  // (a drill then opens complete, with nothing loading or changing colour once it shows)
  (window.requestIdleCallback || ((f) => setTimeout(f, 200)))(() => { prepareDrill(); if (name === "levels" || name === "home") prepareShot(); });
  window.scrollTo(0, 0);
  const heading = app.querySelector("h1, h2");
  if (heading) { heading.setAttribute("tabindex", "-1"); heading.focus({ preventScroll: true }); }
}

// A browser can reopen a saved map URL. Start a new page load at the
// player card, while keeping map navigation and direct drill links usable.
if (getProfile() && /^#\/?(?:levels|level\/[^/]+)\/?$/.test(location.hash)) {
  history.replaceState(history.state, "", "#/home");
}
window.addEventListener("hashchange", route);
route();
showTitleScreen();
initMusic();
