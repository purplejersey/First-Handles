"""Ball handoff at release (shot game). The Dec 3 review: "keep one ball at separation. Its first
free-flight position should continue directly from the fingertips along the outgoing path, with no
pop or sudden size change." Renders the game scene (shot_preview.html) frame by frame around the
release and compares the held ball's last motion with the flying ball's first motion on screen:
  step   first free-flight step vs the held ball's last step (ratio; ~1 = no pop)
  turn   angle between those two steps (deg)
  size   radius change across the handoff (%)
Usage: python3 tools/qa/shot_handoff.py [--spot ftc]
"""
import argparse, asyncio, math
from playwright.async_api import async_playwright
ap = argparse.ArgumentParser(); ap.add_argument("--spot", default="ftc"); a = ap.parse_args()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 800, "height": 600})
        await pg.goto(f"http://localhost:8765/tools/qa/shot_preview.html?spot={a.spot}&result=make"); await pg.wait_for_function("window.ready === true", timeout=20000)
        rel = await pg.evaluate("window.releaseT()")
        pts = []
        for k in range(-3, 4):
            t = rel + k / 60 + (1e-4 if k > 0 else 0)
            await pg.evaluate(f"renderScene('shot', {t})")
            pts.append((k, await pg.evaluate("ballScreen()")))
        await b.close()
    held = [p for k, p in pts if k <= 0]; fly = [p for k, p in pts if k > 0]
    v0 = (held[-1][0] - held[-2][0], held[-1][1] - held[-2][1]); v1 = (fly[0][0] - held[-1][0], fly[0][1] - held[-1][1])
    s0, s1 = math.hypot(*v0), math.hypot(*v1)
    turn = abs(math.degrees(math.atan2(v0[0] * v1[1] - v0[1] * v1[0], v0[0] * v1[0] + v0[1] * v1[1])))
    size = abs(fly[0][2] - held[-1][2]) / held[-1][2] * 100
    ratio = s1 / s0 if s0 > 1e-6 else 99
    ok = 0.4 <= ratio <= 2.5 and turn <= 35 and size <= 6
    print(f"held step {s0:.2f}  first flight step {s1:.2f}  ratio {ratio:.2f}  turn {turn:.0f} deg  size change {size:.1f}%")
    print("VERDICT", "PASS" if ok else "FAIL", "(limits: step ratio 0.4-2.5, turn <= 35 deg, size <= 6%)")
asyncio.run(main())
