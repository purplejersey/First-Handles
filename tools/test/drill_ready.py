"""The drill screen shows up complete: no piece of the player, ball or court loads or changes colour
after it is visible.

Dec 3, Jon: "when I change the user colors, then proceed to a drill, the animation/players close
glitch and take a second to load. We should make sure there's no spawning or loading that takes
place after we begin seeing the drill screen."

It changes the team colours (as the Edit screen does), goes to a drill right away, and at the first
frame the drill's player is on screen checks: every recoloured piece already shows the new colours
(a recoloured image, not the original art), and every image in the stage is already decoded (its
decode() settles within one frame). Repeated for a fresh page load straight into a drill, and on a
throttled CPU (4x slower) where the old timing was worst.

usage: python3 tools/test/drill_ready.py [--url http://localhost:8765/]
"""
import argparse, asyncio, json
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser(); ap.add_argument("--url", default="http://localhost:8765/"); a = ap.parse_args()

PROBE_SHOT = r"""
() => new Promise((resolve) => {
  const t0 = performance.now();
  function visible(el) { if (!el) return false; const r = el.getBoundingClientRect(); if (!r.width) return false;
    for (let x = el; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.visibility === "hidden" || s.display === "none" || +s.opacity < 0.05) return false; } return true; }
  function frame() {
    const svg = document.querySelector(".shot__svg");
    if (svg && visible(svg)) {
      const recolor = ["torso", "hips", "thighL", "thighR", "footL", "footR"].map((n) => { const im = svg.querySelector(`.avb [data-j="${n}"] image`); return { n, href: im ? im.getAttribute("href") : null }; });
      const imgs = [...svg.querySelectorAll("image")], t1 = performance.now();
      Promise.all(imgs.map((im) => (im.decode ? im.decode().then(() => performance.now() - t1, () => -1) : Promise.resolve(0)))).then((times) => {
        resolve({ after: Math.round(t1 - t0), notRecolored: recolor.filter((r) => !r.href || !r.href.startsWith("blob:")).map((r) => r.n),
          slowest: Math.round(Math.max(0, ...times)), failed: times.filter((x) => x < 0).length, images: imgs.length,
          slowestImg: (imgs[times.indexOf(Math.max(...times))].getAttribute("href") || "").split("/").pop().slice(0, 40) });
      });
      return;
    }
    if (performance.now() - t0 > 8000) { resolve({ timeout: true }); return; }
    requestAnimationFrame(frame);
  }
  frame();
})
"""

PROBE = r"""
() => new Promise((resolve) => {
  // first frame a drill stage with a player is visible
  const t0 = performance.now();
  function visible(el) { if (!el) return false; const r = el.getBoundingClientRect(); if (!r.width) return false;
    for (let x = el; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.visibility === "hidden" || s.display === "none" || +s.opacity < 0.05) return false; } return true; }
  function frame() {
    const svg = document.querySelector(".drill .anim__svg");
    if (svg && visible(svg)) {
      const recolor = ["torso", "hips", "thighL", "thighR", "footL", "footR"].map((n) => {
        const im = svg.querySelector(`[data-j="${n}"] > image`); return { n, href: im ? im.getAttribute("href") : null };
      });
      const imgs = [...svg.querySelectorAll("image")].filter((im) => getComputedStyle(im).display !== "none");
      const t1 = performance.now();
      Promise.all(imgs.map((im) => (im.decode ? im.decode().then(() => performance.now() - t1, () => -1) : Promise.resolve(0)))).then((times) => {
        resolve({ after: Math.round(t1 - t0), notRecolored: recolor.filter((r) => !r.href || !r.href.startsWith("blob:")).map((r) => r.n),
          slowest: Math.round(Math.max(0, ...times)), failed: times.filter((x) => x < 0).length, images: imgs.length });
      });
      return;
    }
    if (performance.now() - t0 > 8000) { resolve({ timeout: true }); return; }
    requestAnimationFrame(frame);
  }
  frame();
})
"""


async def run(b, label, throttle, fresh, target="#/drill/1-1"):
    ctx = await b.new_context(viewport={"width": 390, "height": 740})
    pg = await ctx.new_page()
    if throttle:
        cdp = await ctx.new_cdp_session(pg); await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    st = {"profile": {"name": "Jordan", "number": "23", "primary": "purple", "secondary": "gold"}, "completions": {}, "dev": True}
    await pg.add_init_script(f"if (!sessionStorage.getItem('seeded')) {{ localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(st))}); sessionStorage.setItem('seeded','1'); }} sessionStorage.setItem('firstHandles.titleSeen','1')")
    if fresh:
        # a new page load straight into a drill, with colours never used before on this page
        await pg.goto(a.url + "#/home"); await pg.wait_for_timeout(300)
        await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('firstHandles.v1')); s.profile.primary = 'teal'; s.profile.secondary = 'orange'; localStorage.setItem('firstHandles.v1', JSON.stringify(s)); }""")
        await pg.goto(a.url + "#/drill/1-1")
        r = await pg.evaluate(PROBE)
    else:
        await pg.goto(a.url + "#/home"); await pg.wait_for_timeout(1500)
        # change colours the way the Edit screen saves them, then straight to a drill
        await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('firstHandles.v1')); s.profile.primary = 'red'; s.profile.secondary = 'neon'; localStorage.setItem('firstHandles.v1', JSON.stringify(s)); }""")
        await pg.evaluate("location.hash = '#/edit'"); await pg.wait_for_timeout(200)
        btn = pg.locator("button[type=submit], .setup [data-act=save], .btn-cta").first
        if await btn.count(): await btn.click()
        await pg.wait_for_timeout(50)
        await pg.evaluate(f"location.hash = '{target}'")
        r = await pg.evaluate(PROBE_SHOT if "shot" in target else PROBE)
    await ctx.close()
    # decoded = confirms within a frame (two on the 4x slower CPU, where calling decode() on every
    # image itself takes a frame); an image that isn't ready took 175-263 ms in the old build
    ok = not r.get("timeout") and not r["notRecolored"] and r["slowest"] <= (34 if throttle else 20) and not r["failed"]
    print(f"{label:34s} {'ok ' if ok else 'BAD'} {r}")
    return ok


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        res = [await run(b, "colour change -> drill", False, False),
               await run(b, "colour change -> drill, slow CPU", True, False),
               await run(b, "fresh load straight into a drill", False, True),
               await run(b, "fresh load, slow CPU", True, True),
               await run(b, "colour change -> Hot Shot", False, False, "#/shot/hot-shot"),
               await run(b, "colour change -> Hot Shot, slow CPU", True, False, "#/shot/hot-shot")]
        await b.close()
    print("VERDICT", "PASS" if all(res) else "FAIL")


asyncio.run(main())
