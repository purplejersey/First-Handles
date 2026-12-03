"""Back-view seam check (shot game): every frame of the jump shot, rendered over black and over
white, gives exact coverage per pixel. Any pixel inside the figure's outline that is see-through
is a seam fault: a slit along an old strap line, a notch at a shoulder, a gap at a joint (the
faults found by eye on Dec 3). Fails if a frame has a see-through spot bigger than the limit.

Usage: python3 tools/qa/back_check.py [--fps 30] [--out /tmp/back_check]
Needs the repo served at http://localhost:8765 (python3 -m http.server 8765).
"""
import argparse, asyncio, io, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--out", default="/tmp/back_check")
ap.add_argument("--url", default="http://localhost:8765/tools/qa/shot_studio.html")
ap.add_argument("--limit", type=int, default=6, help="largest see-through spot allowed, px at 2x")
ap.add_argument("--baseline", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "back_baseline.json"),
                help="per-frame worst spots accepted on Dec 3 (hairline specks on the jersey's soft side edge, logged in the brief)")
ap.add_argument("--write-baseline", action="store_true")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

def frames(fps):
    g = [("gather", i / fps) for i in range(int(0.84 * fps) + 1)]
    s = [("shot", i / fps) for i in range(int(1.0 * fps) + 1)]
    return g + s

async def main():
    report, worst, heat, base = [], (0, None), None, None
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 300, "height": 380}, device_scale_factor=2)
        await pg.goto(a.url); await pg.wait_for_function("window.ready === true", timeout=20000)
        # the ball is not the body: hide it (it overlaps the hands by design)
        await pg.add_style_tag(content=".ballpos{display:none !important}")
        plan = await pg.evaluate(f"playPlan({a.fps})")      # the frames the game plays
        for part, t, _rel in plan:
            await pg.evaluate(f"renderShot('{part}', {t})")
            shots = []
            for hexc in ("000000", "ffffff"):
                await pg.evaluate(f"setBg('{hexc}')")
                shots.append(np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.float32))
            blk, wht = shots
            cov = 1 - np.clip((wht - blk).mean(-1) / 255, 0, 1)          # 1 = solid, 0 = clear
            solid = cov > 0.95
            # inside = enclosed by solid body (a gentle closing: a strong one bridged natural notches like
            # the crotch and counted them); soft outer edges (3 px) are allowed; only truly see-through
            # pixels count (the real faults were fully clear: background showing through)
            outline = ndi.binary_fill_holes(ndi.binary_closing(solid, iterations=1))
            hole = outline & (cov < 0.3) & ~ndi.binary_dilation(~outline, iterations=3)
            # a seam fault is thin (a slit, a notch, a joint gap); a wide enclosed area is a real gap
            # between limbs (the space between a raised arm and the head), not a fault
            lab, k = ndi.label(hole)
            if k:
                width = ndi.maximum(ndi.distance_transform_edt(hole), lab, range(1, k + 1))
                thin = np.isin(lab, 1 + np.where(np.asarray(width) <= 3)[0])
                hole = hole & thin
                lab, k = ndi.label(hole)
            sizes = ndi.sum(hole, lab, range(1, k + 1)) if k else []
            big = int(max(sizes)) if k else 0
            report.append({"part": part, "t": round(t, 3), "largest": big, "spots": int(sum(1 for z in sizes if z > a.limit))})
            heat = hole.astype(np.int32) if heat is None else heat + hole
            if base is None: base = blk.copy()
            if big > worst[0]:
                worst = (big, (part, t))
                vis = (blk * 0.5).astype(np.uint8); vis[hole] = [255, 0, 255]
                Image.fromarray(vis).save(f"{a.out}/worst.png")
        await b.close()
    # every flagged spot across the motion, on the first frame: persistent faults stand out
    vis = (base * 0.5).astype(np.uint8); hm = heat > 0
    vis[hm] = np.stack([np.full(hm.sum(), 255), np.clip(255 - heat[hm] * 12, 0, 255), np.full(hm.sum(), 255)], -1).astype(np.uint8)
    Image.fromarray(vis).save(f"{a.out}/all_spots.png")
    json.dump(report, open(f"{a.out}/report.json", "w"), indent=1)
    if a.write_baseline:
        json.dump({f'{r["part"]}@{r["t"]}': r["largest"] for r in report}, open(a.baseline, "w"), indent=0)
        print("baseline written:", a.baseline)
    base = json.load(open(a.baseline)) if os.path.exists(a.baseline) else {}
    # a frame fails if it is over the limit AND worse than its accepted baseline (+4 px slack)
    fails = [r for r in report if r["largest"] > max(a.limit, base.get(f'{r["part"]}@{r["t"]}', 0) + 4)]
    print(f"frames {len(report)}  worst see-through spot {worst[0]} px at {worst[1]}  frames failing {len(fails)}")
    for r in fails[:12]: print("  ", r)
    print("VERDICT", "PASS" if not fails else "FAIL", f"(limit {a.limit} px or the accepted baseline; worst frame {a.out}/worst.png, all spots {a.out}/all_spots.png)")

asyncio.run(main())
