"""Hot Shot (bonus shot game) play-through: opens the game in Developer mode, plays rounds by holding
and letting go at chosen meter readings (real pointer events and timing), and checks the flow:
meter, results per release, score, pips, the next spot, results card, saved best and stars, the
Training tile, and no console errors. Screenshots at phone and laptop sizes to /tmp/shot_game/.

usage: python3 tools/test/shot_game.py   (serve the repo root on 8765)
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

OUT = "/tmp/shot_game"; os.makedirs(OUT, exist_ok=True)
BASE = "http://localhost:8765/"
STATE = {"profile": {"name": "Jordan", "number": "23", "primary": "purple", "secondary": "neon"}, "completions": {}, "dev": True}
SIZES = {"phone": (390, 664), "phone-small": (360, 600), "tablet": (1024, 768), "laptop": (1280, 800)}
fails = []


async def open_game(b, size):
    w, h = SIZES[size]
    pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2, has_touch=size.startswith("phone"))
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    await pg.add_init_script(f"localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(STATE))}); sessionStorage.setItem('firstHandles.titleSeen','1')")
    await pg.goto(BASE + "#/shot/hot-shot")
    await pg.wait_for_function("window.__shotGame && document.querySelector('.shot__svg image').getAttribute('href')", timeout=20000)
    await pg.wait_for_timeout(600)
    return pg, errs


async def shoot(pg, p, shots_dir=None, tag=""):
    """Hold for p of the meter, let go; wait for the result; returns the judged result."""
    box = await pg.locator(".shot__stage").bounding_box()
    x, y = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.6
    await pg.mouse.move(x, y); await pg.mouse.down()
    hold = p * 1000 * (await pg.evaluate("window.__shotGame.state().meterTime"))
    if shots_dir and p >= 1:  # a mid-hold screenshot stretches the hold, so only on the deliberately late shot
        await pg.wait_for_timeout(hold * 0.6); await pg.screenshot(path=f"{shots_dir}/{tag}_aim.png"); await pg.wait_for_timeout(hold * 0.4)
    else:
        await pg.wait_for_timeout(hold)
    await pg.mouse.up()
    st = await pg.evaluate("window.__shotGame.state()")
    # wait for the result flash
    await pg.wait_for_function("document.querySelector('.shot__flash').classList.contains('is-on')", timeout=8000)
    if shots_dir:
        await pg.wait_for_timeout(260); await pg.screenshot(path=f"{shots_dir}/{tag}_flash.png")
    return st["judged"]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # full round at phone size: a mix of releases
        pg, errs = await open_game(b, "phone")
        await pg.screenshot(path=f"{OUT}/phone_ready.png")
        plan = [0.82, 0.82, 0.5, 0.95, 0.72, 0.82, 1.2, 0.2, 0.82, 0.82]
        seen = []
        for i, pr in enumerate(plan):
            j = await shoot(pg, pr, OUT if i in (0, 2, 6) else None, f"phone_s{i}")
            seen.append((pr, j and j["result"], j and round(j["p"], 2), j and j["timing"]))
            # next shot: wait for ready (or results)
            await pg.wait_for_function("['ready','done'].includes(window.__shotGame.state().phase)", timeout=12000)
            if i == 1: await pg.wait_for_timeout(250); await pg.screenshot(path=f"{OUT}/phone_spot2.png")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/phone_results.png")
        st = await pg.evaluate("window.__shotGame.state()")
        saved = await pg.evaluate("JSON.parse(localStorage.getItem('firstHandles.v1')).bonus")
        score = await pg.locator(".shot__final b").inner_text()
        print("releases (meter -> result, judged p, timing):"); [print("  ", s) for s in seen]
        print("final", score, "saved", saved, "phase", st["phase"])
        if st["phase"] != "done": fails.append("round did not finish")
        if not saved or saved.get("hot-shot", {}).get("tiers", {}).get("rookie", {}).get("plays") != 1: fails.append("round not saved")
        if any(s[1] is None for s in seen): fails.append("a shot was not judged")
        # shoot again resets
        await pg.click('[data-act="again"]'); await pg.wait_for_timeout(300)
        st2 = await pg.evaluate("window.__shotGame.state()")
        if st2["idx"] != 0 or st2["makes"] != 0 or st2["phase"] != "ready": fails.append("shoot again did not reset")
        # tiers: all open in Developer mode; picking Pro moves the zone per spot; the round resets
        await pg.click('.shot__tier[data-tier="pro"]'); await pg.wait_for_timeout(300)
        st3 = await pg.evaluate("window.__shotGame.state()")
        if st3["tier"] != "pro" or st3["idx"] != 0: fails.append(f"tier pick failed {st3['tier']}")
        z = [round(st3["zone"]["target"], 3), round(st3["zone"]["green"], 3)]
        await pg.screenshot(path=f"{OUT}/phone_tiers.png")
        await shoot(pg, 0.5); locked = await pg.evaluate("document.querySelector('.shot__tiers').classList.contains('is-locked-in')")
        if not locked: fails.append("tiers not locked during a round")
        print("pro zone ftc", z)
        if errs: fails.append(f"console errors: {errs[:3]}")
        await pg.close()
        # unlocking without Developer mode: Rookie with 2 stars opens Pro
        st_nodev = {**STATE, "dev": False, "completions": {f"2-{i}": {"stars": 1, "count": 1} for i in range(1, 7)}}
        pg = await b.new_page(viewport={"width": 390, "height": 664}, device_scale_factor=2)
        await pg.add_init_script(f"localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(st_nodev))}); sessionStorage.setItem('firstHandles.titleSeen','1')")
        await pg.goto(BASE + "#/shot/hot-shot"); await pg.wait_for_function("window.__shotGame"); await pg.wait_for_timeout(500)
        pro_locked = await pg.evaluate("document.querySelector('.shot__tier[data-tier=\"pro\"]').classList.contains('is-locked')")
        for i in range(10):
            zz = await pg.evaluate("window.__shotGame.state().zone")
            await shoot(pg, zz["target"] if i < 7 else 0.2)
            await pg.wait_for_function("['ready','done'].includes(window.__shotGame.state().phase)", timeout=12000)
        await pg.wait_for_timeout(400); await pg.screenshot(path=f"{OUT}/phone_unlock.png")
        unlocked = await pg.locator('[data-act="tier"]').count()
        print("pro locked before:", pro_locked, " unlock button after:", unlocked)
        if not pro_locked or not unlocked: fails.append("Pro did not unlock from Rookie stars")
        await pg.close()
        # layouts: ready + one shot at each size; nothing scrolls, the stage fits
        for size in SIZES:
            pg, errs = await open_game(b, size)
            await pg.screenshot(path=f"{OUT}/{size}_ready.png")
            await shoot(pg, 0.86, OUT, size)
            dims = await pg.evaluate("({sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, w: innerWidth, h: innerHeight, st: document.querySelector('.shot__stage').getBoundingClientRect().bottom})")
            if dims["sh"] > dims["h"] + 1 or dims["sw"] > dims["w"] + 1: fails.append(f"{size}: page scrolls {dims}")
            if dims["st"] > dims["h"] + 1: fails.append(f"{size}: stage runs off screen {dims}")
            if errs: fails.append(f"{size}: console errors {errs[:2]}")
            await pg.close()
        # Training tile
        pg = await b.new_page(viewport={"width": 390, "height": 664}, device_scale_factor=2)
        await pg.add_init_script(f"localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(STATE))}); sessionStorage.setItem('firstHandles.titleSeen','1')")
        await pg.goto(BASE + "#/home"); await pg.wait_for_timeout(500)
        await pg.evaluate("location.hash = '#/levels'"); await pg.wait_for_timeout(800)
        tile = pg.locator(".tile--bonus")
        if await tile.count() != 1: fails.append("no bonus tile in Training")
        else:
            await tile.scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/training_tile.png")
        await pg.close()
        await b.close()
    print("VERDICT", "PASS" if not fails else "FAIL: " + "; ".join(fails))


asyncio.run(main())
