"""Dribble check for the back puppet (shotMotion.js DRIBBLE): a casual dribble at the spot that loops
and hands off to the jump shot.

Dec 3, Jon: "add a dribble animation like he's casually dribbling at the foul line. If the animation
is rolling and we begin the shot meter, don't break the animation until the ball reaches the
starting shot position at the hip."

  seam     the loop's last frame is its first: every joint and the ball within 0.5 units
  handoff  the dribble's top is the shot's first frame: every joint and the ball within 0.5 units
  floor    the ball's bottom reaches the floor (within 3 units) once per bounce, never below it
  hand     at the top the right wrist sits over the ball (within 8 units sideways, above its centre)
  palm     (Dec 3, Jon: "the hand looks crooked and like he's dribbling with the backside of it ...
           a simple perspective over the ball, only a finger or two visible") from real pixels, on
           every frame the hand is on the ball: the hand stands no taller than 0.8 of the ball's
           radius (foreshortened, seen over the ball, not a side-on open hand), never reaches below
           the ball's centre, and at least 70% of it sits within the ball's width
  steps    no joint moves more than 9 units between frames (60 fps); the ball only up to 26
           (it is thrown down) and only on the frames it is free

usage: python3 tools/qa/dribble_check.py
"""
import asyncio, io, math
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

FLOOR, BALL_R, FPS = 258 - 2, 19, 60          # the ball meets the floor a touch above his soles (in front of him)
JOINTS = ["neck", "shL", "elL", "wrL", "shR", "elR", "wrR", "pelvis", "hipL", "hipR", "knL", "knR", "anL", "anR"]


async def main():
    fails = []
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto("http://localhost:8765/tools/qa/shot_studio.html?num=23"); await pg.wait_for_function("window.ready === true")
        T = await pg.evaluate("import('/js/components/shotMotion.js').then(m => m.DRIBBLE_T)")
        n = round(T * FPS)
        frames, palms = [], []
        await pg.set_viewport_size({"width": 600, "height": 760})
        async def shot(hide):
            await pg.evaluate(f"document.querySelector('[data-j=handR]').style.visibility = '{'hidden' if hide else 'visible'}'")
            return np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.int16)
        for i in range(n + 1):
            await pg.evaluate(f"renderShot('dribble', {min(i / FPS, T - 1e-9) if i == n else i / FPS})")
            j = await pg.evaluate("joints()"); frames.append(j)
            if math.dist(j["wrR"], j["ball"]) <= BALL_R + 12:            # the hand is on the ball
                a, b2 = await shot(False), await shot(True)
                m = np.abs(a - b2).sum(-1) > 40; ys, xs = np.nonzero(m)
                k = 2.0                                              # px per art unit (600 px / 300 units)
                to = lambda X, Y: ((X + 150) * k, (Y + 110) * k)
                bx, by = to(*j["ball"]); r = BALL_R * k
                if len(xs):
                    palms.append((i, (ys.max() - ys.min()) / r, (ys.max() - by) / r, float(np.mean(np.abs(xs - bx) <= r))))
        await shot(False)
        await pg.evaluate("renderShot('shot', 0)"); shot0 = await pg.evaluate("joints()")
        await b.close()

    def diff(a, b_):
        return max([math.dist(a[k], b_[k]) for k in JOINTS if k in a and k in b_] + [math.dist(a["ball"], b_["ball"])])
    seam = diff(frames[0], frames[-1]); hand = diff(frames[0], shot0)
    bottoms = [f["ball"][1] + BALL_R for f in frames]
    hits = sum(1 for i in range(1, len(bottoms) - 1) if bottoms[i] >= FLOOR - 3 and bottoms[i] >= bottoms[i - 1] and bottoms[i] >= bottoms[i + 1])
    below = max(bottoms) - FLOOR
    top = frames[0]; dx = abs(top["wrR"][0] - top["ball"][0]); above = top["ball"][1] - top["wrR"][1]
    step = max(math.dist(frames[i][k], frames[i - 1][k]) for i in range(1, len(frames)) for k in JOINTS if k in frames[i])
    bstep = max(math.dist(frames[i]["ball"], frames[i - 1]["ball"]) for i in range(1, len(frames)))
    print(f"seam {seam:.2f}  handoff {hand:.2f}  floor hits {hits}, deepest {below:+.1f}  hand over ball dx {dx:.1f} above {above:.1f}  joint step {step:.1f}  ball step {bstep:.1f}")
    if seam > 0.5: fails.append("seam")
    if hand > 0.5: fails.append("handoff")
    if hits != 1 or below > 0.5: fails.append("floor")
    if dx > 8 or above <= 0: fails.append("hand")
    if step > 9 or bstep > 26: fails.append("steps")
    worst = max(palms, key=lambda q: q[1]) if palms else None
    bad = [q for q in palms if q[1] > 0.8 or q[2] > 0 or q[3] < 0.7]
    if worst: print(f"palm: {len(palms)} frames on the ball, tallest hand {worst[1]:.2f} r (frame {worst[0]}), lowest {max(q[2] for q in palms):+.2f} r from centre, least over the ball {min(q[3] for q in palms):.0%}")
    if bad or not palms: fails.append("palm"); print("   failing frames:", [(q[0], round(q[1], 2), round(q[2], 2), round(q[3], 2)) for q in bad[:8]])
    print("VERDICT", "PASS" if not fails else "FAIL: " + ", ".join(fails))


asyncio.run(main())
