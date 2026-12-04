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
            (the hand's lowest point between 0.03 and 1.25 radii below the ball's top; was 0.1 for the
            six-pose sheet's draped fingers, Jon's review asks for the pads at the crown)
  release   the first frame the ball is free on the way down: a small, clear gap (1.5-8 units) that
            keeps growing the next frame
  open      on every free frame with the hand near the ball (within 2.5 radii) the fingers are out,
            not a fist: they reach >= 18 units from the wrist (the old cap hand: 10.7). Since Jon's
            review the middle fingers are grouped into one soft shape, so fingertips aren't counted
  receive   the rising ball meets the hand from below; then for at least 3 frames the hand travels up
            with it (wrist rising every frame, still in contact)
  turnover  no pause: never two frames in a row where both the wrist and the ball move < 0.2 units
            (across the loop seam too)
  size      the hand drawing keeps its scale: its width just past the wrist stays within 15% across
            the loop (the reach may shorten: perspective hides the far fingertips, Jon's review)
Dec 3, Jon's review of dribble_six_pose.mp4 (frames 0.72-1.24 s): "the wrist pinches inward and the
hand turns outward over the ball. The outline briefly reads as a zigzag. Then the fingers spring back
into the same splayed shape. This repeats every bounce." Cause: hand drawings hung at the wrist far
off their own painted forearm axis (h -80 then +125 across a drawing swap).
  wrist     the hand never turns more than 20 deg off the forearm (its painting's own forearm axis
            stays on the forearm), and the outline at the wrist is continuous: both edges move
            <= 2.5 units a frame and the wrist width changes <= 25% a frame (no pinch, no zigzag);
            edges on the outline as seen (the shorts cover the inside of the hand at the hip), width on
            the arm's own outline at the joint just above the wrist (the old pinch: 32 -> 21 u there)
  pop       the hand's shape, lined up at the wrist, overlaps the previous frame's by >= 75%
  twitch    no one-frame spike in the hand's on-screen angle or the forearm's: the change from one
            frame to the next never jumps by more than 4 deg against its neighbours (a near end-on
            forearm swung 3 -> -11 -> 0 deg at F28 and took the hand with it; the shape checks, lined
            up on the forearm, could not see it)
  touch     first and last contact: the pads at the crown (lowest hand point 0.05-0.6 radii
            below the ball's top), no sideways snap (ball <= 1 unit, wrist <= 2 units a frame
            sideways around both)
  travel    the hand covers much less height than the ball: wrist height range <= 0.35 of the ball's
  thumb     (Dec 4, Jon: "his hand is face thumb out ... exposing his palm") a right hand palm-down
            seen from behind has its thumb on the INSIDE: on every frame the thumb sits on the body
            side of the hand's axis (from the rig: the drawing's thumb point through its transform)
  press     ("dribbling straight down with his fingertips") at the top of the press the hand is laid
            over the ball, fingers going away from the camera: its reach on screen (wrist to pads) is
            <= 0.6 of its reach as the ball leaves the fingertips
  framing   the bounce lands ahead of the right foot and just outside it (contact point above the
            sole line, outside the right ankle); at hip-height contact part of the ball (10-50%) is
            behind the shorts, the rest showing; one layer order (ball, arm, shorts) in the markup

usage: python3 tools/qa/dribble_check.py [--out /tmp/dribble_check]   (repo served on 8765)
"""
import argparse, asyncio, io, math, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser(); ap.add_argument("--out", default="/tmp/dribble_check"); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
BALL_R, FPS, K = 19, 60, 2.0      # K: px per art unit (600 px wide view of 300 units)
JOINTS = ["neck", "shL", "elL", "wrL", "shR", "elR", "wrR", "pelvis", "hipL", "hipR", "knL", "knR", "anL", "anR"]
to_px = lambda X, Y: ((X + 150) * K, (Y + 110) * K)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 600, "height": 760})
        await pg.goto("http://localhost:8765/tools/qa/shot_studio.html?num=23"); await pg.wait_for_function("window.ready === true")
        await pg.evaluate("setBg('000000')")
        T = await pg.evaluate("import('/js/components/shotMotion.js').then(m => m.DRIBBLE_T)")
        FLOOR = await pg.evaluate("import('/js/components/shotMotion.js').then(m => m.DRIBBLE_FLOOR ?? 256)")   # the bounce depth (Dec 3: ahead of his feet)
        n = round(T * FPS)

        async def shot(hand=True, ball=True):
            await pg.evaluate(f"document.querySelector('[data-j=handR]').style.visibility = '{'visible' if hand else 'hidden'}'; document.querySelector('.ballpos').style.visibility = '{'visible' if ball else 'hidden'}'")
            return np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.int16)

        frames, masks, extra = [], [], []
        async def only(names):
            await pg.evaluate("(ns) => { document.querySelectorAll('[data-j]').forEach(e => e.style.visibility = ns.includes(e.dataset.j) ? 'visible' : 'hidden'); document.querySelector('.ballpos').style.visibility = 'hidden'; document.querySelectorAll('[data-slot=ball] ~ :not([data-j])').forEach(e => e.style.visibility = 'hidden'); }", names)
            m = np.asarray(Image.open(io.BytesIO(await pg.screenshot())).convert("RGB")).astype(np.int16).sum(-1) > 60
            await pg.evaluate("document.querySelectorAll('[data-j], .avb > *').forEach(e => e.style.visibility = 'visible'); document.querySelector('.ballpos').style.visibility = 'visible'")
            return m
        order = await pg.evaluate("(() => { const a = [...document.querySelectorAll('[data-slot=ball], [data-j=handR], [data-j=foreR], [data-j=hips], [data-j=torso]')]; return a.map(e => e.dataset.slot || e.dataset.j); })()")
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
                arm = await only(["foreR", "handR"]); body = await only(["hips", "torso"]); handonly = await only(["handR"])
                hl = await pg.evaluate(f"import('/js/components/shotMotion.js').then(m => import('/js/components/avatarBack.js').then(a => m.sampleKeys(m.DRIBBLE, {i}/FPS_, a.restPoseBack()).pose.armR.hl ?? 1))".replace("FPS_", str(FPS)))
                extra.append((arm, body, handonly, hl))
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
    notes.append(f"floor: bounce depth {FLOOR} (soles at 258)")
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
        ho = extra[i][2]; hys, hxs = np.nonzero(ho)
        gap = 0.0 if (hand & disc).any() else float(ndi.distance_transform_edt(~disc)[hand].min()) / K
        width = (hxs.max() - hxs.min()) / K if len(hxs) else 0
        low = (ys.max() - (by - r)) / K / BALL_R               # hand's lowest point below the ball's top, radii
        near = math.dist(j["wrR"], j["ball"]) <= 2.5 * BALL_R + 26
        # fingertips: the hand's far end from the wrist (the last 30% of its reach)
        wx, wy = to_px(*j["wrR"]); d = np.hypot(xs - wx, ys - wy); far = d >= d.min() + 0.7 * (d.max() - d.min())
        tip = np.zeros_like(hand); tip[ys[far], xs[far]] = True
        lab, k = ndi.label(tip); sizes = ndi.sum(tip, lab, range(1, k + 1)) if k else []
        tips = int(sum(1 for z in sizes if z >= 6))
        U = np.stack([hxs / K - 150, hys / K - 110], 1) - np.array(j["wrR"])
        dh = np.array([-math.sin(math.radians(j["handAngR"])), math.cos(math.radians(j["handAngR"]))]); nh = np.array([-dh[1], dh[0]])
        al, ac = U @ dh / extra[i][3], U @ nh; sel = (al >= 1.5) & (al <= 4)        # along the hand in its own length (foreshortening divided out)
        wristw = float(ac[sel].max() - ac[sel].min()) if sel.sum() > 3 else 0.0
        rows.append(dict(i=i, gap=gap, width=width, low=low, near=near, tips=tips, out=float(np.hypot(*U.T).max()), wristw=wristw))

    contact = [r for r in rows if r and r["gap"] <= 0.7]
    free = [r for r in rows if r and r["gap"] > 0.7]
    bad_contact = [r["i"] for r in contact if r["width"] < 0.5 * 2 * BALL_R or not (0.03 <= r["low"] <= 1.25)]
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
    bad_open = [r["i"] for r in free if r["near"] and r["out"] < 18]
    if bad_open: fails.append("open")
    notes.append(f"open: {sum(1 for r in free if r['near'])} free frames near the ball, shortest finger reach {min((r['out'] for r in free if r['near']), default=0):.1f} u (need 18); failing {bad_open[:8]}")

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
    ww = [r["wristw"] for r in rows if r and r["wristw"] > 0]
    if not ww or min(ww) / max(ww) < 0.85: fails.append("size")
    notes.append(f"size: width just past the wrist {min(ww):.1f}-{max(ww):.1f} u (min/max {min(ww) / max(ww):.2f}, need >= 0.85)")
    pass
    print(f"  per frame (i gap width low tips): " + " ".join(f"{r['i']}:{r['gap']:.0f}/{r['width']:.0f}/{r['low']:.1f}/{r['tips']}" for r in rows if r))
    # ---- the wrist (Dec 3 review): turn off the forearm, outline continuity, shape pops ----
    turns, edges, pops = [], [], []
    prev = None
    for i in range(n):
        j = F[i]; el, wr = np.array(j["elR"]), np.array(j["wrR"])
        fa = math.degrees(math.atan2(-(wr - el)[0], (wr - el)[1]))
        turns.append(((j["handAngR"] - fa + 180) % 360) - 180)
        arm, body = extra[i][0], extra[i][1]
        ax = (wr - el) / np.linalg.norm(wr - el); nx = np.array([-ax[1], ax[0]])
        def slices(m, at):
            ys, xs = np.nonzero(m); U = np.stack([xs / K - 150, ys / K - 110], 1) - wr; sa, ta = U @ ax, U @ nx
            out_ = {}
            for s0 in at:
                sel = np.abs(sa - s0) < 0.6
                out_[s0] = (float(ta[sel].min()), float(ta[sel].max())) if sel.sum() > 2 else None
            return out_
        # edges: the outline as seen (the shorts cover the inside of the hand at the hip); width: the
        # arm's own outline at the joint, just above the wrist (a pinch is the arm narrowing; the thumb
        # sits at the wrist in the mirrored drawing, Dec 4)
        sl = {**slices(arm & ~body, (0.0,)), **{("w", k): v for k, v in slices(arm, (-4.0, -2.0)).items()}}
        # the hand in its own frame (rotated by its angle about the wrist) for shape comparison
        hand = extra[i][2]; hy, hx = np.nonzero(hand); H = np.stack([hx / K - 150, hy / K - 110], 1) - wr
        r = math.radians(-j["handAngR"]); Hr = H @ np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]])
        grid = np.zeros((80, 80), bool); gi = np.clip(((Hr + 40) * 1).astype(int), 0, 79); grid[gi[:, 1], gi[:, 0]] = True
        grid = ndi.binary_closing(grid, iterations=1)
        if prev is not None:
            ps, pg_ = prev
            e = [abs(sl[k][q] - ps[k][q]) for k in (0.0,) for q in (0, 1) if sl[k] and ps[k]]
            w = [abs((sl[k][1] - sl[k][0]) / max(ps[k][1] - ps[k][0], 1e-6) - 1) for k in (("w", -4.0), ("w", -2.0)) if sl[k] and ps[k]]
            edges.append((i, max(e or [0]), max(w or [0])))
            pops.append((i, (grid & pg_).sum() / max((grid | pg_).sum(), 1)))
        prev = (sl, grid)
    def spikes(series):
        d = [((series[(i + 1) % n] - series[i] + 180) % 360) - 180 for i in range(n)]
        return [(i + 1) % n for i in range(n) if abs(d[i] - d[i - 1]) > 4]
    has = [F[i]["handAngR"] for i in range(n)]
    fas = [math.degrees(math.atan2(-(F[i]["wrR"][0] - F[i]["elR"][0]), F[i]["wrR"][1] - F[i]["elR"][1])) for i in range(n)]
    tw = sorted(set(spikes(has) + spikes(fas)))
    if tw: fails.append("twitch")
    dd = lambda S: max(abs(((S[(i + 1) % n] - S[i] + 180) % 360 - 180) - ((S[i] - S[i - 1] + 180) % 360 - 180)) for i in range(n))
    notes.append(f"twitch: largest frame-to-frame jump in turning speed: hand {dd(has):.1f} deg, forearm {dd(fas):.1f} deg (limit 4); spikes at {tw[:8]}")
    worst_turn = max(abs(t) for t in turns)
    bad_edge = [q for q in edges if q[1] > 2.5 or q[2] > 0.25]
    if worst_turn > 20 or bad_edge: fails.append("wrist")
    notes.append(f"wrist: largest turn off the forearm {worst_turn:.0f} deg (limit 20); worst edge move {max(q[1] for q in edges):.1f} u (limit 2.5), worst width change {max(q[2] for q in edges):.0%} (limit 25%); failing frames {[q[0] for q in bad_edge][:8]}")
    bad_pop = [(q[0], round(q[1], 2)) for q in pops if q[1] < 0.75]
    if bad_pop: fails.append("pop")
    notes.append(f"pop: lowest frame-to-frame hand overlap {min(q[1] for q in pops):.2f} (limit 0.75); failing {bad_pop[:8]}")
    # ---- first / last contact: pads at the crown, no sideways snap ----
    tbad = []
    for name, idx in (("first", rec[0] if len(rec) == 1 else None), ("last", (rel[0] - 1) % n if len(rel) == 1 else None)):
        if idx is None: tbad.append(name); continue
        r0 = rows[idx]; snap_b = max(abs(F[(idx + d) % n]["ball"][0] - F[(idx + d - 1) % n]["ball"][0]) for d in (0, 1))
        snap_w = max(abs(F[(idx + d) % n]["wrR"][0] - F[(idx + d - 1) % n]["wrR"][0]) for d in (0, 1))
        ok = r0 and r0["gap"] <= 0.7 and 0.05 <= r0["low"] <= 0.6 and snap_b <= 1.0 and snap_w <= 2.0
        notes.append(f"touch {name} (frame {idx}): pads {r0['low']:.2f} r below the crown, sideways ball {snap_b:.1f} u, wrist {snap_w:.1f} u")
        if not ok: tbad.append(name)
    if tbad: fails.append("touch")
    # ---- travel ----
    wy = [f["wrR"][1] for f in F]; by_ = [f["ball"][1] for f in F]
    tr = (max(wy) - min(wy)) / (max(by_) - min(by_))
    if tr > 0.35: fails.append("travel")
    notes.append(f"travel: wrist {max(wy) - min(wy):.1f} u vs ball {max(by_) - min(by_):.1f} u ({tr:.2f}, limit 0.35)")
    # ---- framing: bounce ahead of / outside the right foot; ball partly behind the shorts at hip contact ----
    hit = max(range(n), key=lambda i: F[i]["ball"][1])
    an = F[hit]["anR"]; sole = 258
    fb = F[hit]["ball"]
    ahead = fb[1] + BALL_R < sole - 3; outside = fb[0] > an[0]
    hip = min((i for i in range(n) if rows[i] and rows[i]["gap"] <= 0.7), key=lambda i: F[i]["ball"][1])
    hidden = float((masks[hip][1] & extra[hip][1]).sum() / max(masks[hip][1].sum(), 1))
    good_order = order.index("ball") < order.index("foreR") < order.index("handR") < order.index("hips") < order.index("torso") if all(k in order for k in ("ball", "foreR", "handR", "hips", "torso")) else False
    if not (ahead and outside and 0.10 <= hidden <= 0.50 and good_order): fails.append("framing")
    notes.append(f"framing: floor contact centre ({fb[0]:.1f}, {fb[1]:.1f}), ball bottom {fb[1] + BALL_R:.1f} vs sole {sole} (ahead: {ahead}), right ankle x {an[0]:.1f} (outside: {outside}); at hip contact (frame {hip}) {hidden:.0%} of the ball behind the shorts (10-50%); layer order {order}")
    # ---- thumb side and press foreshortening, from the rig and the drawing's own points ----
    import re as _re, json as _json
    hb = _json.loads(_re.search(r"HANDS_BACK_DERIVED = (\{.*\});", open("js/components/handsBackDerived.js").read(), _re.S).group(1))["dribble"]
    def to_screen(i, pt):
        j = F[i]; hl_ = extra[i][3]; r0 = math.radians(-hb["rest"])
        x0, y0 = pt[0] * math.cos(r0) - pt[1] * math.sin(r0), (pt[0] * math.sin(r0) + pt[1] * math.cos(r0)) * hl_
        r1 = math.radians(j["handAngR"]); return np.array([j["wrR"][0] + x0 * math.cos(r1) - y0 * math.sin(r1), j["wrR"][1] + x0 * math.sin(r1) + y0 * math.cos(r1)])
    bad_thumb = []
    for i in range(n):
        if F[i].get("hpR") != "dribble": continue
        wr = np.array(F[i]["wrR"]); d = np.array([-math.sin(math.radians(F[i]["handAngR"])), math.cos(math.radians(F[i]["handAngR"]))])
        v = to_screen(i, hb["thumb"]) - wr; cross = d[0] * v[1] - d[1] * v[0]
        if cross < 0.5: bad_thumb.append((i, round(float(cross), 1)))
    if bad_thumb: fails.append("thumb")
    notes.append(f"thumb: on the body side in {n - len(bad_thumb)}/{n} frames; failing {bad_thumb[:6]}")
    top_c = min((i for i in range(n) if rows[i] and rows[i]["gap"] <= 0.7), key=lambda i: F[i]["ball"][1])
    last_c = (rel[0] - 1) % n if len(rel) == 1 else top_c
    reach = lambda i: float(np.linalg.norm(to_screen(i, hb["pads"]) - np.array(F[i]["wrR"])))
    pr = reach(top_c) / max(reach(last_c), 1e-6)
    if pr > 0.6: fails.append("press")
    notes.append(f"press: reach at the top of the press (frame {top_c}) {reach(top_c):.1f} u = {pr:.2f} of the release's {reach(last_c):.1f} u (limit 0.6)")
    for s_ in notes: print("  " + s_)
    print("VERDICT", "PASS" if not fails else "FAIL: " + ", ".join(dict.fromkeys(fails)), f"(frames: {a.out})")


asyncio.run(main())
