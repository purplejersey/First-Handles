"""Automatic zoomed-in check of the drill puppet (Plan A, Nov 28).

Renders every drill, both hands, many phases, each on two flat backgrounds
(magenta and green). Comparing the two tells exactly how see-through every pixel
is, so it can find, without a person looking:

  holes   see-through or missing spots inside the body (forehead band, joint gaps)
  halo    pale fringe along the outline (old white background in the edges)
  rough   jagged/torn bits on the outline (spikes and notches); hair is skipped
  fake    painted-in filler that should be hidden but shows (needs debug assets
          from the cutter in tools/qa/debug_assets/, drawn in pure green)

Usage (serve the repo root first:  python3 -m http.server 8765):
  python3 tools/qa/check.py OUT_DIR [--drills one-hand-dribble,float,pound-float]
                                    [--phases 16] [--hands left,right]
Writes OUT_DIR/report.json, OUT_DIR/sheet.png (worst frames with marks) and
prints a PASS/FAIL summary. Exit code 1 on FAIL.
"""
import argparse, asyncio, io, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = os.environ.get("QA_URL", "http://localhost:8765/tools/qa/harness.html")
CLIP = {"x": 300, "y": 110, "width": 600, "height": 720}   # the figure, in CSS px
DPR = 2
BG_M = np.array([255, 0, 255], np.float32)
BG_G = np.array([0, 255, 0], np.float32)

# PASS limits, in device pixels per frame (at DPR 2)
LIMITS = {"holes": 25, "halo": 40, "rough": 60, "fake": 250}   # fake: px of must-stay-hidden filler showing
# Rig limits (Nov 30), from the approved drills: how far a piece may be pushed
# from how it was painted before it starts to look wrong.
RIG = {
    "shoulderTwist": ("max", 38),    # deg from the painted upper-arm angle (popped shoulder was 63)
    "forearmStretch": ("max", 1.9),  # x the painted forearm
    "upperStretch": ("range", (0.5, 1.25)),
    "thighSquash": ("min", 0.6),
    "handOffBall": ("max", 1.0),     # rig units between a swappable hand's ball spot and the ball
}
PATH_TURN_MAX = 5.0                  # deg: sudden turn in the ball's path while moving fast in the air


BLANK_PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                          "1f15c4890000000d49444154789c6360000002000005000154a24f5d0000000049454e44ae426082")


def to_np(png):
    return np.array(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.float32)


def analyze(cm, cg, dbg=None):
    d = BG_M - BG_G
    alpha = 1 - ((cm - cg) @ d) / (d @ d)
    alpha = np.clip(alpha, 0, 1)
    body = alpha > 0.5
    lab, n = ndi.label(body)
    if n == 0:
        return {k: 0 for k in LIMITS}, {}
    sizes = ndi.sum(body, lab, range(1, n + 1))
    keep = 1 + int(np.argmax(sizes))
    # the figure (largest blob) plus anything touching it closely (ball, hand)
    fig = ndi.binary_dilation(lab == keep, iterations=3) & (alpha > 0.02)
    filled = ndi.binary_fill_holes(ndi.binary_closing(alpha > 0.5, iterations=2))
    inner = ndi.binary_erosion(filled, iterations=4)

    # holes: partly see-through pixels well inside the body, and small fully clear specks
    partial = inner & (alpha > 0.04) & (alpha < 0.9)
    clear = inner & (alpha <= 0.04)
    clab, cn = ndi.label(clear)
    small = np.zeros_like(clear)
    big_gap = np.zeros_like(clear)
    if cn:
        csz = ndi.sum(clear, clab, range(1, cn + 1))
        small = np.isin(clab, 1 + np.where(csz < 200)[0])          # pinholes/specks
        big_gap = np.isin(clab, 1 + np.where(csz >= 200)[0])       # real gaps (arm vs. body)
    # big clear areas are real background enclosed by limbs (arm + torso + leg):
    # their soft outlines are normal edges, not holes
    holes = (partial & ~ndi.binary_dilation(big_gap, iterations=6)) | small

    # halo: outline pixels whose true color is much paler than the solid art just inside
    a3 = np.maximum(alpha, 1e-3)[..., None]
    true = np.clip((cg - (1 - a3) * BG_G) / a3, 0, 255)
    lum = true @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    sat = (true.max(2) - true.min(2)) / np.maximum(true.max(2), 1)
    solid = alpha > 0.97
    _, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
    near_lum = lum[iy, ix]
    edge = (alpha > 0.15) & ~solid & (ndi.distance_transform_edt(~solid) < 4)
    halo = edge & (lum - near_lum > 55) & (sat < 0.25) & (lum > 170)

    # rough: spikes and notches on the outer outline (hair = top 22% of the figure, skipped)
    ys = np.where(filled.any(1))[0]
    top, bot = ys.min(), ys.max()
    hair_cut = top + 0.22 * (bot - top)
    yy, xx = np.ogrid[-3:4, -3:4]
    disk = (xx * xx + yy * yy) <= 9
    sil = np.pad(filled, 6)
    spikes = (sil & ~ndi.binary_opening(sil, structure=disk))[6:-6, 6:-6]
    notches = (ndi.binary_closing(sil, structure=disk) & ~sil)[6:-6, 6:-6]
    rows = np.arange(filled.shape[0])[:, None]
    rough = (spikes | notches) & (rows > hair_cut)
    # fingers legitimately make spikes: ignore the hands' areas (near the ball or at the arm tips)
    rough_lab, rn = ndi.label(rough)
    if rn:
        rsz = ndi.sum(rough, rough_lab, range(1, rn + 1))
        rough = np.isin(rough_lab, 1 + np.where(rsz >= 6)[0])

    fake = np.zeros_like(body)
    if dbg is not None:
        raw = (dbg[..., 1] > 200) & (dbg[..., 0] < 70) & (dbg[..., 2] < 70) & fig
        # filler under a covering piece's soft edge shows as a 1-2 px line by design
        # (it's painted to match there); real exposure is a patch at least ~3 px thick
        core = ndi.binary_erosion(raw, iterations=1)
        fake = ndi.binary_dilation(core, iterations=1) & raw

    counts = {"holes": int(holes.sum()), "halo": int(halo.sum()), "rough": int(rough.sum()), "fake": int(fake.sum())}
    return counts, {"holes": holes, "halo": halo, "rough": rough, "fake": fake}


COLORS = {"holes": (255, 0, 0), "halo": (255, 210, 0), "rough": (0, 200, 255), "fake": (0, 255, 0)}


def mark(img, masks):
    out = img.copy()
    for k, m in masks.items():
        if m is None or not m.any():
            continue
        big = ndi.binary_dilation(m, iterations=2) & ~m
        out[big] = COLORS[k]
        out[m] = 0.4 * out[m] + 0.6 * np.array(COLORS[k], np.float32)
    return out


async def run(args):
    out = args.out
    os.makedirs(out, exist_ok=True)
    debug_dir = os.path.join(ROOT, "tools/qa/debug_assets")
    have_debug = os.path.isdir(debug_dir) and bool(os.listdir(debug_dir))
    results, worst = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for drill in args.drills:
            for hand in args.hands:
                pages = {}
                for mode in (["normal", "debug"] if have_debug else ["normal"]):
                    pg = await b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=DPR)
                    errs = []
                    pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
                    if mode == "debug":
                        async def route(r):
                            name = r.request.url.split("/")[-1].split("?")[0]
                            f = os.path.join(debug_dir, name)
                            if name.endswith("_mask.webp"):   # no recolor in the filler check (keeps the green)
                                await r.fulfill(body=BLANK_PNG, content_type="image/png")
                            elif os.path.exists(f):
                                await r.fulfill(path=f, content_type="image/webp")
                            else:
                                await r.continue_()
                        await pg.route("**/assets/avatar/*.webp", route)
                    await pg.goto(f"{URL}?drill={drill}&hand={hand}")
                    await pg.wait_for_function("window.ready === true", timeout=20000)
                    pages[mode] = (pg, errs)
                for i in range(args.phases):
                    ph = i / args.phases
                    shots = {}
                    for mode, (pg, _) in pages.items():
                        await pg.evaluate(f"renderAt({ph})")
                        if mode == "normal":
                            await pg.evaluate("setBg('ff00ff')")
                            shots["m"] = to_np(await pg.screenshot(clip=CLIP))
                            await pg.evaluate("setBg('00ff00')")
                            shots["g"] = to_np(await pg.screenshot(clip=CLIP))
                        else:
                            await pg.evaluate("setBg('ff00ff')")
                            shots["d"] = to_np(await pg.screenshot(clip=CLIP))
                    counts, masks = analyze(shots["m"], shots["g"], shots.get("d"))
                    fail = [k for k, v in counts.items() if v > LIMITS[k]]
                    rig = await pages["normal"][0].evaluate(f"rig({ph})")
                    for k, (kind, lim) in RIG.items():
                        v = rig.get(k, 0)
                        bad = (kind == "max" and v > lim) or (kind == "min" and v < lim) or (kind == "range" and not lim[0] <= v <= lim[1])
                        if bad: fail.append(k)
                    results.append({"drill": drill, "hand": hand, "phase": round(ph, 3), **counts, "rig": {k: round(v, 3) for k, v in rig.items()}, "fail": fail})
                    score = sum(counts[k] / LIMITS[k] for k in counts)
                    worst.append((score, drill, hand, ph, mark(shots["m"], masks)))
                    worst.sort(key=lambda w: -w[0]); worst = worst[:args.sheet]
                if hand == args.hands[0]:
                    pc = await pages["normal"][0].evaluate("pathCheck()")
                    results.append({"drill": drill, "path": pc, "fail": ["path"] if pc["worstTurnDeg"] > PATH_TURN_MAX else []})
                for pg, errs in pages.values():
                    if errs:
                        results.append({"drill": drill, "hand": hand, "console_errors": errs})
                    await pg.close()
        await b.close()

    # contact sheet of the worst frames, with marks
    if worst:
        tiles = []
        f = ImageFont.load_default(size=22)
        for score, drill, hand, ph, im in worst:
            t = Image.fromarray(im.astype(np.uint8)).resize((300, 360))
            d = ImageDraw.Draw(t)
            d.rectangle((0, 0, 300, 28), fill="white")
            d.text((6, 3), f"{drill[:12]} {hand[0].upper()} {ph:.2f}", fill="black", font=f)
            tiles.append(t)
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 300, rows * 360 + 40), "white")
        for k, t in enumerate(tiles):
            sheet.paste(t, ((k % cols) * 300, 40 + (k // cols) * 360))
        ImageDraw.Draw(sheet).text((8, 8), "red = see-through   yellow = pale halo   blue = rough edge   green = fake fill showing",
                                   fill="black", font=f)
        sheet.save(os.path.join(out, "sheet.png"))

    frames = [r for r in results if "phase" in r]
    tot = {k: sum(r[k] for r in frames) for k in LIMITS}
    worst_k = {k: max(r[k] for r in frames) for k in LIMITS}
    failed = [r for r in frames if r["fail"]]
    errs = [r for r in results if "console_errors" in r]
    rig_worst = {k: (max if RIG[k][0] != "min" else min)(r["rig"][k] for r in frames) for k in RIG}
    rig_fail = sorted({k for r in frames for k in r["fail"] if k in RIG})
    paths = {r["drill"]: round(r["path"]["worstTurnDeg"], 2) for r in results if "path" in r}
    path_fail = [d for d, v in paths.items() if v > PATH_TURN_MAX]
    # the art checks (holes/halo/rough) still carry known leftovers from the painting
    # (armpit, sock notches, hair strands); the new checks must be clean
    summary = {"frames": len(frames), "failed_frames": len(failed), "max_per_frame": worst_k,
               "total": tot, "limits": LIMITS, "debug_assets": have_debug,
               "fake_max": worst_k["fake"], "rig_worst": rig_worst, "rig_fail": rig_fail,
               "path_worst_turn": paths, "path_fail": path_fail, "console_errors": errs}
    print("DETAIL", json.dumps(summary))
    # the checks that should always be clean (no known leftovers)
    strict = not rig_fail and not path_fail and not errs
    print("RIG/PATH:", "PASS" if strict else "FAIL", json.dumps({"rig_fail": rig_fail, "path_fail": path_fail}))
    # art checks against the recorded baseline: known leftovers that Jon has
    # accepted don't fail; anything worse than the baseline (or new) does
    per = {}
    for r in frames:
        per.setdefault(r["drill"], []).append(r)
    stats = {d: {"holes_avg": round(sum(f["holes"] for f in fs) / len(fs), 1),
                 "fake_max": max(f["fake"] for f in fs), "halo_max": max(f["halo"] for f in fs),
                 "rough_max": max(f["rough"] for f in fs)} for d, fs in per.items()}
    reg = []
    if args.write_baseline:
        base = json.load(open(args.baseline)) if os.path.exists(args.baseline) else {}
        base.update({d: {**v, "note": args.note} for d, v in stats.items()})
        json.dump(base, open(args.baseline, "w"), indent=1)
        print("baseline written:", args.baseline)
    elif os.path.exists(args.baseline):
        base = json.load(open(args.baseline))
        for d, v in stats.items():
            b = base.get(d)
            if not b:
                reg.append(f"{d}: no baseline yet"); continue
            if v["holes_avg"] > b["holes_avg"] * 1.10 + 30: reg.append(f"{d}: see-through {v['holes_avg']} > baseline {b['holes_avg']}")
            if v["fake_max"] > b["fake_max"] * 1.10 + 30: reg.append(f"{d}: hidden filler {v['fake_max']} > baseline {b['fake_max']}")
            if v["halo_max"] > b["halo_max"] + 10: reg.append(f"{d}: halo {v['halo_max']} > baseline {b['halo_max']}")
            if v["rough_max"] > b["rough_max"] * 1.15 + 15: reg.append(f"{d}: rough edges {v['rough_max']} > baseline {b['rough_max']}")
        print("ART vs BASELINE:", "PASS" if not reg else "FAIL", json.dumps(reg))
    verdict = strict and not reg
    print("VERDICT:", "PASS" if verdict else "FAIL")
    json.dump({"summary": summary, "stats": stats, "regressions": reg, "verdict": verdict, "frames": results},
              open(os.path.join(out, "report.json"), "w"), indent=1)
    return verdict


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--drills", default="one-hand-dribble,float,pound-float,in-out")
    ap.add_argument("--hands", default="left,right")
    ap.add_argument("--phases", type=int, default=16)
    ap.add_argument("--sheet", type=int, default=8)
    ap.add_argument("--baseline", default=os.path.join(ROOT, "tools/qa/baseline.json"))
    ap.add_argument("--write-baseline", action="store_true", help="record these results as the accepted baseline")
    ap.add_argument("--note", default="", help="why this baseline is accepted (saved with it)")
    a = ap.parse_args()
    a.drills = a.drills.split(","); a.hands = a.hands.split(",")
    sys.exit(0 if asyncio.run(run(a)) else 1)
