"""Arm silhouette check for the back puppet's shot: no tabs, slivers or pointed bits.

Dec 3 review of shot_half6: "Small pointed skin-colored shapes appear at the outside of the left jersey
strap ... parts of both arms read as short tabs sticking out of the shoulders ... like a piece of
paper turning edge-on and flipping. The intended action is simply a child lowering his arms."

For every frame (the studio's playPlan at 60 fps) it renders the arms alone and the body without the
arms, and keeps the arm pixels the body does not cover: what the eye sees of each arm. Each visible
arm piece (connected area) must be either the arm (large) or nothing:
  sliver  a detached visible piece smaller than --min-area px (at 2x): a bit of arm poking out
  thin    a visible piece whose widest point is under --min-width px across: a tab seen edge-on
  A small piece where the frame before or after showed a full-size arm piece (>= --min-area) is the
  arm passing behind an edge (the last fingertips of a hand sinking behind his shoulder) and is fine;
  one with no full-size neighbour in time is a spike that appears and disappears, and fails.
  points  pointed or edge-on bits on the visible limb (upper arm, forearm; not the fingers): what a 3 px disc rolled inside it cannot reach
          (morphological opening); more than --max-points px on one arm in a frame fails
Pieces under 12 px, or under 1.5 px wide (sub-pixel at 1x), are anti-aliasing and ignored, and a piece touching the held ball is a hand on
the ball (the guide fingers above his head at the set point are meant to show). Also reports, per arm, how many frames a piece
shows for, so something that "appears and disappears" stands out.

usage: python3 tools/qa/arm_silhouette.py [--from 40] [--to 96] [--out /tmp/arm_sil]
"""
import argparse, asyncio, io, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://localhost:8765/tools/qa/shot_studio.html?num=")
ap.add_argument("--from", dest="f0", type=int, default=40)
ap.add_argument("--to", dest="f1", type=int, default=96)
ap.add_argument("--min-area", type=int, default=160, help="smallest visible arm piece allowed, px at 2x")
ap.add_argument("--min-width", type=float, default=3.5, help="narrowest a visible arm piece may be at its widest, px at 2x (half-width)")
ap.add_argument("--max-points", type=int, default=40, help="most px of pointed/edge-on bits on one arm per frame (at 2x)")
ap.add_argument("--out", default="/tmp/arm_sil")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

ARM = {s: [f"upper{s}", f"fore{s}", f"hand{s}", f"elbowDisc{s}", f"wristDisc{s}", f"shoulderDisc{s}"] for s in "LR"}
LIMB = {s: [k for k in ARM[s] if not k.startswith("hand")] for s in "LR"}     # fingers are thin by nature: points only on the limb


def css_only(keep):
    sel = ", ".join(f'.avb [data-j="{k}"]' for k in keep)
    return f'.avb [data-j] {{ visibility: hidden; }} {sel} {{ visibility: visible; }} .avb [data-j] [data-j] {{ visibility: inherit; }} .ballpos {{ display: none !important; }} [data-slot="ball"] {{ display: none; }}'


def css_hide(hide):
    return ", ".join(f'.avb [data-j="{k}"]' for k in hide) + " { visibility: hidden; } .ballpos { display: none !important; } [data-slot=\"ball\"] { display: none; }"


async def cover(pg):
    shots = []
    for h in ("000000", "ffffff"):
        await pg.evaluate(f"setBg('{h}')")
        shots.append(np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.float32))
    return 1 - np.clip((shots[1] - shots[0]).mean(-1) / 255, 0, 1), shots[0]


async def main():
    out = []; bigs = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 300, "height": 380}, device_scale_factor=2)
        await pg.goto(a.url); await pg.wait_for_function("window.ready === true", timeout=20000)
        plan = [x for x in await pg.evaluate("playPlan(60)") if a.f0 <= round(x[1] * 60) <= a.f1]
        for part, t, _ in plan:
            f = round(t * 60)
            await pg.evaluate(f"renderShot('{part}', {t})")
            st = await pg.add_style_tag(content=css_hide(ARM["L"] + ARM["R"])); body, _ = await cover(pg); await st.evaluate("e => e.remove()")
            body = body > 0.5
            # the held ball: a piece touching it is a hand on the ball (wanted through the set point)
            st = await pg.add_style_tag(content='.avb [data-j] { visibility: hidden; }'); ballm, _ = await cover(pg); await st.evaluate("e => e.remove()")
            ballz = ndi.binary_dilation(ballm > 0.5, iterations=4)
            rec = {"f": f}
            for s in "LR":
                st = await pg.add_style_tag(content=css_only(ARM[s])); arm, _ = await cover(pg); await st.evaluate("e => e.remove()")
                vis = (arm > 0.5) & ~body
                lab, k = ndi.label(vis)
                pieces = []
                if k:
                    areas = ndi.sum(vis, lab, range(1, k + 1)); dist = ndi.distance_transform_edt(vis)
                    widths = ndi.maximum(dist, lab, range(1, k + 1))
                    for i in range(k):
                        if areas[i] < 12 or widths[i] < 1.5: continue      # anti-aliasing: sub-pixel at 1x
                        ys, xs = np.where(lab == i + 1)
                        pieces.append({"area": int(areas[i]), "width": round(float(widths[i]), 1), "at": [int(xs.mean()), int(ys.mean())]})
                bad = [q for q in pieces if (q["area"] < a.min_area or q["width"] < a.min_width) and not ballz[lab == lab[q["at"][1], q["at"][0]]].any()]
                for q in bad: q["mask"] = ndi.binary_dilation(lab == lab[q["at"][1], q["at"][0]], iterations=6)
                keep = [i + 1 for i in range(k) if (lab == i + 1).sum() >= a.min_area]
                bigs[(f, s)] = np.isin(lab, keep) if keep else np.zeros_like(vis)
                st = await pg.add_style_tag(content=css_only(LIMB[s])); limb, _ = await cover(pg); await st.evaluate("e => e.remove()")
                lv = (limb > 0.5) & ~body
                yy, xx = np.mgrid[-3:4, -3:4]; disc = (xx * xx + yy * yy) <= 9
                big = ndi.binary_opening(lv, structure=disc)
                pts = lv & ~big
                pts = ndi.binary_opening(pts, iterations=1) | (pts & ndi.binary_erosion(pts))   # ignore 1-px edge noise
                npts = int(pts.sum())
                if npts > a.max_points:
                    ys, xs = np.where(pts); bad.append({"area": npts, "width": 0, "at": [int(xs.mean()), int(ys.mean())], "kind": "points"})
                rec[s] = {"pieces": len(pieces), "bad": bad, "points": npts}
                if bad:                                   # overlay: visible arm (dim), flagged bits (magenta)
                    if "img" not in rec:
                        st = await pg.add_style_tag(content=".ballpos { display: none !important; }"); _, full = await cover(pg); await st.evaluate("e => e.remove()")
                        rec["img"] = (full * 0.7).astype(np.uint8)
                    m = pts.copy()
                    for q in bad:
                        if q.get("kind") != "points": m |= (lab == lab[q["at"][1], q["at"][0]]) if lab[q["at"][1], q["at"][0]] else False
                    rec["img"][m] = [255, 0, 255]
            if "img" in rec:
                Image.fromarray(rec.pop("img")).crop((120, 80, 480, 520)).save(f"{a.out}/F{f:03d}.png")
            out.append(rec)
        await b.close()
    # passing behind an edge: a full-size piece of the same arm at that spot one frame before or after
    for r in out:
        for s in "LR":
            kept = []
            for q in r[s]["bad"]:
                m = q.pop("mask", None)
                if m is not None and any((r["f"] + d, s) in bigs and (bigs[(r["f"] + d, s)] & m).any() for d in (-1, 1)):
                    q["passing"] = True
                else:
                    kept.append(q)
            r[s]["passing"] = [q for q in r[s]["bad"] if q.get("passing")]
            r[s]["bad"] = kept
    json.dump(out, open(f"{a.out}/report.json", "w"), indent=1)
    pas = [(r["f"], s) for r in out for s in "LR" if r[s].get("passing")]
    if pas: print("passing behind an edge (fine):", ", ".join(f"F{f} {s}" for f, s in pas))
    fails = [(r["f"], s, q) for r in out for s in "LR" for q in r[s]["bad"]]
    for s in "LR":
        fr = [r["f"] for r in out if r[s]["bad"]]
        print(f"arm {s}: frames with a tab or sliver: {fr if fr else 'none'}")
    for f, s, q in fails[:30]:
        print(f"   F{f} {s} area {q['area']} px  widest {q['width']} px  at {q['at']}")
    print("VERDICT", "PASS" if not fails else f"FAIL ({len(fails)} pieces)", f"(limits: area >= {a.min_area} px, widest >= {a.min_width} px, at 2x; F{a.f0}-F{a.f1})")


asyncio.run(main())
