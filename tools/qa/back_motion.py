"""Back-view arm flap check (shot game). Jon (Dec 3): "the arms seem to flap around randomly,
especially the off hand". Samples every frame of the jump shot (60 fps) from shot_studio.html and,
per arm segment (upper arm, forearm, hand), measures in screen space:
  turn     the largest turn in one frame (deg/frame): a whip, e.g. an angle blended the long way round
  wobble   direction reversals of a segment's turning (a reversal counts only if it swings > 6 deg
           each way): arms waving back and forth instead of one clean move per phase
  flare    (Jon, Dec 3: "the off hand still flares out a bit more than what a natural shot looks
           like") how far the off (left) wrist swings out past its shoulder after the release, in
           head widths (a guide hand comes down close to the body)
  stall    (Jon, Dec 3: "loads up his shot ... like a catapult"; it should be one fluid motion from
           the hip to the release at the top) the longest stretch before the release where the
           whole body nearly stops (speed under 25% of the motion's median), in seconds
Limits from the fixed motion (Dec 3) with headroom; the failing versions are in the brief.

Usage: python3 tools/qa/back_motion.py [--fps 60]   (repo served at http://localhost:8765)
"""
import argparse, asyncio, math, json
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--url", default="http://localhost:8765/tools/qa/shot_studio.html")
ap.add_argument("--turn", type=float, default=18.0, help="max deg per frame at 60 fps")
ap.add_argument("--wobble", type=int, default=3, help="max direction reversals per segment over the shot")
ap.add_argument("--flare", type=float, default=0.6, help="max off-wrist reach outside its shoulder after release, head widths")
ap.add_argument("--stall", type=float, default=0.08, help="max near-stop before the release, s")
a = ap.parse_args()

def ang(p, q): return math.degrees(math.atan2(q[0] - p[0], q[1] - p[1]))

async def sample():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(a.url); await pg.wait_for_function("window.ready === true", timeout=20000)
        out = []
        # the sequence the game plays (studio's playPlan: [part, t, released?] per frame)
        plan = await pg.evaluate(f"playPlan({a.fps})")
        for part, t, rel in plan:
            await pg.evaluate(f"renderShot('{part}', {t})")
            J = await pg.evaluate("joints()"); J["_rel"] = rel
            out.append((part, t, J))
        await b.close()
    return out

def unwrap(xs):
    out = [xs[0]]
    for x in xs[1:]:
        d = (x - out[-1] + 180) % 360 - 180
        out.append(out[-1] + d)
    return out

frames = asyncio.run(sample())
res, fails = {}, []
for s in ("L", "R"):
    segs = {
        "upper": [ang(J["sh" + s], J["el" + s]) for _, _, J in frames],
        "fore": [ang(J["el" + s], J["wr" + s]) for _, _, J in frames],
        "hand": [-J["handAng" + s] for _, _, J in frames],
    }
    for name, xs in segs.items():
        xs = unwrap(xs)
        d = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
        i_max = max(range(len(d)), key=lambda i: abs(d[i]))
        # reversals: turning direction flips after a swing of > 6 deg
        rev, run, sign = 0, 0.0, 0
        for v in d:
            sg = 1 if v > 0 else -1 if v < 0 else 0
            if sg == 0: continue
            if sign and sg != sign and abs(run) > 6:
                rev += 1; run = 0.0
            if sg != sign: run = 0.0
            sign = sg; run += v
        part, t, _ = frames[i_max + 1]
        r = {"turn": round(abs(d[i_max]), 1), "at": f"{part} {t:.3f}", "wobble": rev}
        res[f"arm{s}.{name}"] = r
        if r["turn"] > a.turn or r["wobble"] > a.wobble: fails.append(f"arm{s}.{name}")
for k, r in res.items(): print(f"{k:12s} turn {r['turn']:6.1f} deg/frame at {r['at']:14s} wobble {r['wobble']}")
# flare: off wrist outside its shoulder after release, in head widths (head ~ 41 art units)
HEAD_W = 41.0
after = [J for _, _, J in frames if J["_rel"]]
flare = max((J["shL"][0] - J["wrL"][0]) / HEAD_W for J in after) if after else 0
# stall: whole-body speed (sum of joint moves per frame) before the release
keysJ = ["pelvis", "neck", "shL", "shR", "elL", "elR", "wrL", "wrR", "knL", "knR"]
before = [J for _, _, J in frames if not J["_rel"]]
sp = [sum(math.dist(before[i + 1][k], before[i][k]) for k in keysJ) for i in range(len(before) - 1)]
med = sorted(sp)[len(sp) // 2] if sp else 1
run = best = 0
for v in sp[3:]:                                    # the first frames ease out of rest: not a stall
    run = run + 1 if v < 0.25 * med else 0
    best = max(best, run)
stall = best / a.fps
print(f"flare (off wrist past shoulder after release) {flare:.2f} head widths   stall before release {stall:.2f} s")
if flare > a.flare: fails.append("flare")
if stall > a.stall: fails.append("stall")
print("VERDICT", "PASS" if not fails else "FAIL " + ", ".join(fails), f"(limits: turn {a.turn} deg/frame, wobble {a.wobble}, flare {a.flare}, stall {a.stall} s)")
