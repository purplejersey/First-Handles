"""Dribble check for the back puppet (shotMotion.js DRIBBLE): a casual right-hand dribble at the spot
that loops and hands off to the jump shot. Measured from real pixels (the hand and the ball each
rendered shown and hidden) plus the rig's joints.

Dec 3, Jon: "add a dribble animation like he's casually dribbling at the foul line. If the animation
is rolling and we begin the shot meter, don't break the animation until the ball reaches the
starting shot position at the hip."
Dec 3, Jon's six-pose sheet (control, push, release, bounce, receive, turnover): "once the ball drops
away, the hand still looks like a closed fist ... little visible spread across the top of the ball
... little change in the finger shape. This makes the ball look as though it is bouncing beside the
player on its own."

  seam      the loop's last frame is its first: every joint and the ball within 0.5 units
  handoff   the dribble's top is the shot's first frame: every joint and the ball within 0.5 units
  floor     the ball's bottom reaches the floor (within 3 units) once per bounce, never below it
  steps     no joint moves more than 9 units between frames (60 fps); the ball up to 26
  contact   on every frame the hand touches the ball (gap <= 0.7 units): the hand spreads across it
            (width >= 0.5 of the ball's diameter: Jon's six-pose sheet measures 0.36-0.54 by a rough
            skin cut that misses fingers over the ball; the old cap hand was 0.38) and the finger pads
            drape onto its upper surface
            (the hand's lowest point between 0.1 and 1.25 radii below the ball's top)
  release   the first frame the ball is free on the way down: a small, clear gap (1.5-8 units) that
            keeps growing the next frame
  open      on every free frame with the hand near the ball (within 2.5 radii): the fingertips read
            as at least two separate shapes (a fist or a blunt stub reads as one)
  receive   the rising ball meets the hand from below; then for at least 3 frames the hand travels up
            with it (wrist rising every frame, still in contact)
  turnover  no pause: never two frames in a row where both the wrist and the ball move < 0.2 units
            (across the loop seam too)
  size      the hand stays the same size: wrist to fingertip reach within 15% of 26 units, no squash

usage: python3 tools/qa/dribble_check.py [--out /tmp/dribble_check]   (repo served on 8765)
"""
import argparse, asyncio, io, math, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="/tmp/dribble_check"); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
FLOOR, BALL_R, FPS, K = 258 - 2, 19, 60, 2.0      # K: px per art unit (600 px wide view of 300 units)
JOINTS = ["neck", "shL", "elL", "wrL", "shR", "elR", "wrR", "pelvis", "hipL", "hipR", "knL", "knR", "anL", "anR"]
to_px = lambda X, Y: ((X + 150) * K, (Y + 110) * K)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 600, "height": 760})
        await pg.goto("http://localhost:8765/tools/qa/shot_studio.html?num=23"); await pg.wait_for_function("window.ready === true")
        await pg.evaluate("setBg('000000')")
        T = await pg.evaluate("import('/js/components/shotMotion.js').then(m => m.DRIBBLE_T)")
        n = round(T * FPS)

        async def shot(hand=True, ball=True):
            await pg.evaluate(f"document.querySelector('[data-j=handR]').style.visibility = '{'visible' if hand else 'hidden'}'; document.querySelector('.ballpos').style.visibility = '{'visible' if ball else 'hidden'}'")
            return np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.int16)

        frames, masks = [], []
        for i in range(n + 1):
            await pg.evaluate(f"renderShot('dribble', {min(i / FPS, T - 1e-9) if i == n else i / FPS})")
            j = await pg.evaluate("joints()"); frames.append(j)
            if i < n:
                full, nohand, noball = await shot(), await shot(hand=False), await shot(ball=False)
                hand = np.abs(full - nohand).sum(-1) > 40
                ballm = np.abs(full - noball).sum(-1) > 40
                ballm |= ndi.binary_fill_holes(ballm)
                # the whole ball disc (hand pixels over it included) from the keyed centre
                yy, xx = np.mgrid[0:760, 0:600]; bx, by = to_px(*j["ball"])
                disc = (xx - bx) ** 2 + (yy - by) ** 2 <= (BALL_R * K) ** 2
                masks.append((hand, disc))
                if i in (0, 4, 8, 12, 16, 22, 26, 30):
                    vis = (full * 0.7).astype(np.uint8); vis[hand] = [255, 0, 255]
                    Image.fromarray(vis).crop((300, 280, 500, 620)).save(f"{a.out}/f{i:02d}.png")
        await pg.evaluate("renderShot('shot', 0)"); shot0 = await pg.evaluate("joints()")
        await b.close()

    fails, notes = [], []
    def diff(x, y):
        return max([math.dist(x[k], y[k]) for k in JOINTS if k in x and k in y] + [math.dist(x["ball"], y["ball"])])
    seam = diff(frames[0], frames[-1]); hand0 = diff(frames[0], shot0)
    if seam > 0.5: fails.append("seam")
    if hand0 > 0.5: fails.append("handoff")
    F = frames[:n]
    bottoms = [f["ball"][1] + BALL_R for f in F]
    hits = sum(1 for i in range(n) if bottoms[i] >= FLOOR - 3 and bottoms[i] >= bottoms[i - 1] and bottoms[i] >= bottoms[(i + 1) % n])
    below = max(bottoms) - FLOOR
    if hits != 1 or below > 0.5: fails.append("floor")
    step = max(math.dist(frames[i][k], frames[i - 1][k]) for i in range(1, n + 1) for k in JOINTS if k in frames[i])
    bstep = max(math.dist(frames[i]["ball"], frames[i - 1]["ball"]) for i in range(1, n + 1))
    if step > 9 or bstep > 26: fails.append("steps")
    print(f"seam {seam:.2f}  handoff {hand0:.2f}  floor hits {hits}, deepest {below:+.1f}  joint step {step:.1f}  ball step {bstep:.1f}")

    # per-frame hand/ball geometry (units)
    rows = []
    for i, (hand, disc) in enumerate(masks):
        j = F[i]; bx, by = to_px(*j["ball"]); r = BALL_R * K
        ys, xs = np.nonzero(hand)
        if not len(xs):
            rows.append(None); continue
        gap = 0.0 if (hand & disc).any() else float(ndi.distance_transform_edt(~disc)[hand].min()) / K
        width = (xs.max() - xs.min()) / K
        low = (ys.max() - (by - r)) / K / BALL_R               # hand's lowest point below the ball's top, radii
        near = math.dist(j["wrR"], j["ball"]) <= 2.5 * BALL_R + 26
        # fingertips: the hand's far end from the wrist (the last 30% of its reach)
        wx, wy = to_px(*j["wrR"]); d = np.hypot(xs - wx, ys - wy); far = d >= d.min() + 0.7 * (d.max() - d.min())
        tip = np.zeros_like(hand); tip[ys[far], xs[far]] = True
        lab, k = ndi.label(tip); sizes = ndi.sum(tip, lab, range(1, k + 1)) if k else []
        tips = int(sum(1 for z in sizes if z >= 6))
        reach = math.dist(j["wrR"], j["tipR"])
        rows.append(dict(i=i, gap=gap, width=width, low=low, near=near, tips=tips, reach=reach))

    contact = [r for r in rows if r and r["gap"] <= 0.7]
    free = [r for r in rows if r and r["gap"] > 0.7]
    bad_contact = [r["i"] for r in contact if r["width"] < 0.5 * 2 * BALL_R or not (0.1 <= r["low"] <= 1.25)]
    if not contact or bad_contact: fails.append("contact")
    notes.append(f"contact: {len(contact)} frames, narrowest {min((r['width'] for r in contact), default=0):.1f} u (need {1.0 * BALL_R:.1f}), pads {min((r['low'] for r in contact), default=0):.2f}-{max((r['low'] for r in contact), default=0):.2f} r below the top; failing {bad_contact[:8]}")

    # release: contact -> free while the ball goes down
    vy = [F[(i + 1) % n]["ball"][1] - F[i]["ball"][1] for i in range(n)]
    rel = [i for i in range(n) if rows[i] and rows[i - 1] and rows[i - 1]["gap"] <= 0.7 and rows[i]["gap"] > 0.7 and vy[i - 1] > 0]
    if len(rel) != 1: fails.append("release"); notes.append(f"release: {len(rel)} let-go frames {rel}")
    else:
        i = rel[0]; g0 = rows[i]["gap"]; g1 = rows[(i + 1) % n]["gap"] if rows[(i + 1) % n] else 99
        ok = 1.5 <= g0 <= 8 and g1 > g0
        if not ok: fails.append("release")
        notes.append(f"release: frame {i}, gap {g0:.1f} u then {g1:.1f} u (need 1.5-8, growing)")
    bad_open = [r["i"] for r in free if r["near"] and r["tips"] < 2]
    if bad_open: fails.append("open")
    notes.append(f"open: {sum(1 for r in free if r['near'])} free frames near the ball, fewest fingertip shapes {min((r['tips'] for r in free if r['near']), default=0)}; failing {bad_open[:8]}")

    # receive: free -> contact while the ball rises, then the hand rises with it for 3+ frames
    rec = [i for i in range(n) if rows[i] and rows[i - 1] and rows[i - 1]["gap"] > 0.7 and rows[i]["gap"] <= 0.7 and vy[i - 1] < 0]
    if len(rec) != 1: fails.append("receive"); notes.append(f"receive: {len(rec)} catch frames {rec}")
    else:
        i = rec[0]; yield_n = 0
        while yield_n < n and rows[(i + yield_n) % n] and rows[(i + yield_n) % n]["gap"] <= 0.7 and F[(i + yield_n + 1) % n]["wrR"][1] < F[(i + yield_n) % n]["wrR"][1] - 0.05:
            yield_n += 1
        if yield_n < 3: fails.append("receive")
        notes.append(f"receive: catch at frame {i}, hand travels up with the ball {yield_n} frames (need 3+)")

    still = [i for i in range(n) if all(max(math.dist(F[(k + 1) % n]["wrR"], F[k % n]["wrR"]), math.dist(F[(k + 1) % n]["ball"], F[k % n]["ball"])) < 0.2 for k in (i, i + 1))]
    if still: fails.append("turnover")
    notes.append(f"turnover: still pairs at {still[:6]}")
    reaches = [r["reach"] for r in rows if r]
    if min(reaches) < 0.85 * 26 or max(reaches) > 1.15 * 26: fails.append("size")
    notes.append(f"size: reach {min(reaches):.1f}-{max(reaches):.1f} u (need 22.1-29.9)")
    for s in notes: print("  " + s)
    print(f"  per frame (i gap width low tips): " + " ".join(f"{r['i']}:{r['gap']:.0f}/{r['width']:.0f}/{r['low']:.1f}/{r['tips']}" for r in rows if r))
    print("VERDICT", "PASS" if not fails else "FAIL: " + ", ".join(dict.fromkeys(fails)), f"(frames: {a.out})")


asyncio.run(main())
