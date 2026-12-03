"""Motion-feel and render-quality checks (Dec 1). The measurable half of
docs/ANIMATION_QA.md; review.py runs it and adds the results to report.txt.

  python3 tools/qa/feel.py DRILL [--out DIR]       (local server on 8765)

Writes DIR/feel.json and prints one line per check: PASS / WARN / FAIL.

MOTION (from the rendered rig, 480 samples per loop, rig units = the 0-300 box;
a phone shows about 3 screen pixels per unit):
  pops        a joint's acceleration spikes outside a bounce (a jump or snap)
  jitter      a joint wobbles back and forth from frame to frame (sub-pixel shake)
  seam        the loop's end doesn't flow into its start
  robotic     a long stretch at constant speed (no ease in or out)
  bounce      the ball speeds up into the floor, squashes, leaves quickly
  catch       ball and hand move together when they meet and part (soft catch)
  body        the body bobs with every dribble, the head steadier than the torso
  hand_meets  real pixels: the hand touches the ball while holding it (no gap, no sinking)
  meet        the catching hand moves with the ball before it touches it (never late)
  arm_hidden  real pixels: the working arm(s) never slip under the jersey or shorts
RENDER (in the real app, at real device sizes):
  density     screen pixels vs. source pixels per piece (soft if stretched, shimmery if shrunk a lot)
  smoothing   image-rendering / shape-rendering left at smooth defaults
  cost        time to pose one frame with a 4x slower CPU (dropped frames risk)
  pacing      real frame gaps over 3 s in the app with a 4x slower CPU
"""
import argparse, asyncio, io, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from playwright.async_api import async_playwright

BASE = "http://localhost:8765"
STEP = {"one-hand-dribble": "1-1", "pound-knee": "1b-1", "pound-ankle": "1c-1", "crossover-high": "4a-1", "crossover-low": "4b-1", "float": "2-1", "pound-float": "3-1", "in-out": "4-1"}
JOINTS = ["torso", "head", "hips", "thighL", "thighR", "shinL", "shinR", "upperL", "foreL", "handL", "upperR", "foreR", "handR"]
# Device profiles Jon uses: phone upright + sideways, tablet, laptop, TV through the PC (1080p and 4K)
PROFILES = [("phone", 390, 664, 3), ("phone-side", 844, 390, 3), ("tablet", 1180, 820, 2),
            ("laptop", 1366, 768, 1), ("tv-1080p", 1920, 1080, 1), ("tv-4k", 1920, 1080, 2)]
PHONE_PX = 3.0      # screen px per rig unit on a phone, to state wobble in pixels


def verdict(ok, warn=False):
    return "PASS" if ok else ("WARN" if warn else "FAIL")


def motion_checks(T):
    rows, n = T["rows"], len(T["rows"])
    touch = np.array([r["touch"] for r in rows]) > 0
    contact = np.array([r["contact"] for r in rows])
    near_bounce = ndi.binary_dilation(touch, iterations=3, structure=np.ones(3, bool))
    # contact starts/ends are allowed to change speed (hand meets the ball)
    edges = np.zeros(n, bool)
    for i in range(n):
        if contact[i] != contact[i - 1]:
            for k in range(-3, 4):
                edges[(i + k) % n] = True
    P = {k: np.array([r[k] for r in rows], float) for k in JOINTS if rows[0][k] is not None}
    P["ball"] = np.array([r["ball"] for r in rows], float)
    res = {}

    # pops + jitter + seam (circular, so the loop seam is included)
    pops, jit, seam = {}, {}, {}
    for k, X in P.items():
        v = np.roll(X, -1, 0) - X
        a = np.roll(v, 1, 0) - v                                 # second difference per sample
        am = np.linalg.norm(a, axis=1)
        mask = ~near_bounce & ~edges if k in ("ball", "handL", "foreL") else ~near_bounce
        typical = np.percentile(am[mask], 90) + 1e-6
        loc = np.array([max(am[(i + j) % n] for j in (-4, -3, -2, 2, 3, 4)) for i in range(n)])
        per_frame = n / (T["cycle"] * 60)                       # samples per 60 fps frame
        a_px = am * per_frame ** 2 * PHONE_PX                    # acceleration in phone px per frame^2
        spike = (am > 6 * np.maximum(loc, typical)) & (a_px > 0.5) & mask
        pops[k] = [round(i / n, 3) for i in np.where(spike)[0]][:5]
        # jitter: acceleration flips sign two samples in a row with a visible size
        s = np.sign(a)
        flip = ((s * np.roll(s, -1, 0)) < 0).any(1) & ((s * np.roll(s, 1, 0)) < 0).any(1)
        big = am * PHONE_PX > 0.6                                # wobble of ~0.15 phone px or more
        jit[k] = round(float((flip & big & mask).sum()) / n, 3)
        seam[k] = round(float(am[0] / typical), 1)
    res["pops"] = {"value": {k: v for k, v in pops.items() if v}, "verdict": verdict(not any(pops.values()))}
    worst_j = max(jit.values())
    res["jitter"] = {"value": {k: v for k, v in jit.items() if v > 0.01}, "verdict": verdict(worst_j <= 0.03, worst_j <= 0.08)}
    res["seam"] = {"value": {k: v for k, v in seam.items() if v > 4}, "verdict": verdict(max(seam.values()) <= 6)}

    # robotic: longest run at steady speed while clearly moving
    rob = {}
    for k in ("ball", "handL", "torso", "head"):
        if k not in P: continue
        sp = np.linalg.norm(np.roll(P[k], -1, 0) - P[k], axis=1)
        mx = sp.max() + 1e-9
        # longest stretch whose speed stays within 3% of the fastest speed (circular)
        moving = (sp > 0.15 * mx) & ~near_bounce
        best, sp2, mv2 = 0, np.concatenate([sp, sp]), np.concatenate([moving, moving])
        j = 0
        for i in range(2 * n):
            if not mv2[i]: j = i + 1; continue
            while j < i and sp2[j:i + 1].max() - sp2[j:i + 1].min() > 0.03 * mx: j += 1
            best = max(best, i - j + 1)
        rob[k] = round(min(best, n) / n, 3)
    res["robotic"] = {"value": rob, "verdict": verdict(max(rob.values()) <= 0.10, max(rob.values()) <= 0.18)}

    # bounce weight
    by = P["ball"][:, 1]; vy = np.roll(by, -1) - by; spd = np.abs(vy)
    t_idx = np.where(touch)[0]
    bounce = {"squash_min_sy": round(min(r["sy"] for r in rows), 3), "floor_time": round(touch.mean(), 3)}
    ok = bounce["squash_min_sy"] <= 0.93 and bounce["floor_time"] <= 0.12
    if len(t_idx):
        starts = [i for i in t_idx if not touch[i - 1]]
        ratios, accel = [], []
        for i in starts:
            before = np.array([spd[(i - k) % n] for k in range(10, 1, -1)])   # skip the partial last step
            ratios.append(float(before[-2:].mean() / (spd.max() + 1e-9)))
            accel.append(bool(before[-1] >= before[0] * 0.98))
        bounce["into_floor_speed"] = round(min(ratios), 2)       # 1.0 = fastest moment of the loop
        bounce["speeding_up"] = all(accel)
        ok &= bounce["into_floor_speed"] >= 0.6 and bounce["speeding_up"]
    res["bounce"] = {"value": bounce, "verdict": verdict(ok)}

    # catch: relative speed of hand and ball where contact starts/ends
    if "handL" in P and contact.any() and not contact.all():
        hv = np.roll(P["handL"], -1, 0) - P["handL"]; bv = np.roll(P["ball"], -1, 0) - P["ball"]
        bmax = np.linalg.norm(bv, axis=1).max() + 1e-9
        rel = []
        for i in range(n):
            if contact[i] != contact[i - 1]:
                j = i if contact[i] else i - 1
                rel.append(round(float(np.linalg.norm(hv[j] - bv[j]) / bmax), 2))
        res["catch"] = {"value": rel, "verdict": verdict(max(rel) <= 0.35, max(rel) <= 0.6)}

    # meet (Dec 2, Jon on Crossovers: "the catching hand is catching and flowing
    # with the ball too late"): through the last quarter-bounce before it touches
    # the ball, the catching hand moves with the ball, never against it
    if "handL" in P and contact.any() and not contact.all():
        h, bl = P["handL"], P["ball"]; per_b = n / T["bounces"]; worst = 1.0
        for i in range(n):
            if contact[i] and not contact[i - 1]:
                for k in range(int(0.04 * per_b), int(0.25 * per_b) + 1):
                    j = (i - k) % n
                    vh, vb = h[(j + 1) % n] - h[j], bl[(j + 1) % n] - bl[j]
                    if np.linalg.norm(vb) < 1e-6: continue
                    worst = min(worst, float(np.dot(vh, vb) / (np.linalg.norm(vh) * np.linalg.norm(vb) + 1e-9)))
        res["meet"] = {"value": {"worst_direction_match": round(worst, 2)}, "verdict": verdict(worst >= 0.0, worst >= -0.3)}

    # body reacts to the ball: torso bob at the dribble's beat, head steadier
    ty = P["torso"][:, 1]; hy = P["head"][:, 1]
    amp_t, amp_h = float(np.ptp(ty)), float(np.ptp(hy))
    # count the bobs (low points of the torso, circular), so combos with uneven
    # dribbles (pound, pound, float) count right; a frequency peak doesn't
    from scipy.signal import find_peaks
    k = int(np.argmin(ty))
    roll = np.roll(ty, -k)
    beat = len(find_peaks(np.concatenate([[roll[-1]], roll, [roll[0]]]), prominence=0.3 * amp_t)[0])
    free = float(np.ptp(np.linalg.norm(P["handR"] - P["handR"].mean(0), axis=1))) if "handR" in P else 0
    body = {"torso_bob": round(amp_t, 2), "head_bob": round(amp_h, 2), "beat_per_loop": beat, "bounces_per_loop": T["bounces"], "free_hand_move": round(free, 2)}
    ok = amp_t >= 0.8 and amp_h <= amp_t * 1.05 and beat == T["bounces"]
    res["body"] = {"value": body, "verdict": verdict(ok, amp_t >= 0.5)}
    return res


async def hand_meets(pg, T):
    """Pixel check: render only the ball, then only the hand, at frames where the
    hand holds the ball; measure the gap and how far the hand sinks into the ball."""
    rows = T["rows"]; n = len(rows)
    idx = [i for i in range(0, n, 12) if rows[i]["contact"]]
    clip = {"x": 300, "y": 110, "width": 600, "height": 720}
    gaps, sinks = [], []
    for i in idx[:12]:
        await pg.evaluate(f"renderAt({i / n}, 0)")
        shots = {}
        for what in ("ball", "hand"):
            await pg.evaluate(f"isolate('{what}')")
            im = np.array(Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB")).astype(int)
            shots[what] = np.abs(im - np.array([255, 0, 255])).sum(2) > 120
        await pg.evaluate("isolate('all')")
        ball, hand = shots["ball"], shots["hand"]
        if not ball.any() or not hand.any():
            continue
        d_to_ball = ndi.distance_transform_edt(~ball)
        gap = float(d_to_ball[hand].min()) / 2          # CSS px at DPR 2
        inside = ndi.distance_transform_edt(ball)
        sink = float(inside[hand].max()) / 2
        r_px = np.sqrt(ball.sum() / np.pi) / 2
        gaps.append(round(gap, 1)); sinks.append(round(sink / r_px, 2))
    if not gaps:
        return {"value": "no holding frames", "verdict": "PASS"}
    ok = max(gaps) <= 1.5 and max(sinks) <= 0.45
    return {"value": {"gap_px_max": max(gaps), "sink_of_radius_max": max(sinks), "frames": len(gaps)},
            "verdict": verdict(ok, max(gaps) <= 3)}


DEBUG_DIR = os.environ.get("ARM_DEBUG_DIR")
ARM_GROUPS = ["elbowL", "elbowR", "wristL", "wristR", "upperL", "upperR", "upperFrontL", "upperFrontR", "foreL", "foreR", "handL", "handR"]


async def arm_hidden(pg, n=16):
    """Dec 2 (Jon: "the arms are slipping under the jersey and shorts"): arm pixels
    covered by the jersey, shorts or legs. Renders each frame three ways (all, no
    arms, arms only); an arm pixel that doesn't change the picture is covered.
    The top of each shoulder (under the strap, on purpose) is left out."""
    clip = {"x": 300, "y": 110, "width": 600, "height": 720}
    # only the arms that handle the ball (one-hand drills: the left arm; the
    # still arm sits inside its armhole as painted). Two-hand drills: both.
    two = await pg.evaluate("!!document.querySelector('[data-j=handR] [data-pose]')")
    groups = ARM_GROUPS if two else [g for g in ARM_GROUPS if g.endswith("L")]
    sel = ", ".join(f"[data-j={g}]" for g in groups)
    worst, at, shorts_worst = 0, 0, 0
    for i in range(n):
        ph = i / n
        await pg.evaluate(f"renderAt({ph}, 0)")
        # paint the arms flat green, then: arm pixels (arms alone) that don't come
        # out green with everything drawn are covered by something
        shots = {}
        for mode in ("all", "arms"):
            await pg.evaluate("""([mode, sel]) => {
              const svg = document.querySelector('.anim__svg');
              if (!document.getElementById('qa-green')) svg.insertAdjacentHTML('afterbegin',
                '<defs><filter id="qa-green" x="-10%" y="-10%" width="120%" height="120%"><feFlood flood-color="#00ff00"/><feComposite in2="SourceAlpha" operator="in"/><feComponentTransfer><feFuncA type="linear" slope="40"/></feComponentTransfer></filter></defs>');
              const rig = document.querySelector('.anim__rig'), arms = [...document.querySelectorAll(sel)];
              const ball = document.querySelector('.anim__ball');
              rig.style.visibility = mode === 'arms' ? 'hidden' : '';
              arms.forEach(a => { a.style.visibility = mode === 'arms' ? 'visible' : ''; a.style.filter = 'url(#qa-green)'; });
              if (ball) ball.style.visibility = 'hidden';
            }""", [mode, sel])
            shots[mode] = np.array(Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB")).astype(int)
        await pg.evaluate("""(sel) => { document.querySelector('.anim__rig').style.visibility = ''; document.querySelectorAll(sel).forEach(a => { a.style.visibility = ''; a.style.filter = ''; }); const b = document.querySelector('.anim__ball'); if (b) b.style.visibility = ''; }""", sel)
        green = lambda im: (im[..., 1] > 200) & (im[..., 0] < 60) & (im[..., 2] < 60)
        arm = ndi.binary_erosion(green(shots["arms"]), iterations=2)
        same = ~green(shots["all"])
        # leave out the top of each shoulder (strap and armhole cover it by design)
        js = await pg.evaluate(f"joints({ph})")
        keep = np.ones(arm.shape, bool)
        for k in (("shoulder", "shoulder R") if two else ("shoulder",)):
            if k in js:
                x, y = js[k]; X, Y = int((x - clip["x"]) * 2), int((y - clip["y"]) * 2)
                keep[max(Y - 80, 0):Y + 34, max(X - 70, 0):X + 70] = False
        hidden = arm & same & keep
        hidden = ndi.binary_opening(hidden, iterations=1)               # ignore edge noise
        # split at the top of the shorts legs: below = under the shorts or legs
        # (never right in this front view), above = under the jersey
        hem = await pg.evaluate("Math.min(...['thighL','thighR'].map(k => document.querySelector(`[data-j=${k}]`).getBoundingClientRect().top))")
        H = int((hem - clip["y"]) * 2)
        under_shorts = int(hidden[max(H, 0):].sum() / 4)
        c = int(hidden.sum() / 4)                                       # CSS px
        shorts_worst = max(shorts_worst, under_shorts)
        if c > worst:
            worst, at = c, ph
            if DEBUG_DIR:
                vis = shots["all"].copy(); vis[hidden] = [255, 0, 0]
                Image.fromarray(vis.astype("uint8")).save(os.path.join(DEBUG_DIR, "arm_hidden.png"))
    # calibrated Dec 2: approved drills 0-70 covered / 0-19 under the shorts;
    # Jon's rejected Low crossover 1158 / 474
    ok = shorts_worst <= 40 and worst <= 200
    return {"value": {"under_shorts_px_max": shorts_worst, "covered_arm_px_max": worst, "at": round(at, 3)},
            "verdict": verdict(ok, shorts_worst <= 80 and worst <= 400)}


async def render_checks(b, drill):
    res = {}
    # density + smoothing in the real app at each device size
    dens = {}
    smooth_bad = set()
    for name, w, h, dpr in PROFILES:
        ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr)
        await ctx.add_init_script("localStorage.setItem('firstHandles.v1', JSON.stringify({profile:{name:'T',number:'23',primary:'purple',secondary:'gold'},completions:{},dev:true})); sessionStorage.setItem('firstHandles.titleSeen','1');")
        pg = await ctx.new_page()
        await pg.goto(f"{BASE}/#/drill/{STEP.get(drill, '1-1')}")
        await pg.wait_for_selector(".anim__rig image")
        await pg.wait_for_timeout(1200)
        info = await pg.evaluate("""() => {
          const svg = document.querySelector('.anim__svg'), m = svg.getScreenCTM();
          const imgs = [...document.querySelectorAll('.anim__rig image')].filter(i => i.getAttribute('width') && !i.closest('[data-ball-inner]') && i.getBoundingClientRect().width > 0);
          const bi = document.querySelector('[data-ball-inner]');
          const bad = [...document.querySelectorAll('.anim__svg, .anim__svg image')].map(e => getComputedStyle(e))
             .filter(s => /pixel|crisp|optimizeSpeed/i.test(s.imageRendering)).length;
          return { unit: Math.hypot(m.a, m.b), imgs: imgs.map(i => ({src: i.getAttribute('href'), w: +i.getAttribute('width')})), bad,
                   ball: bi ? +bi.getAttribute('width') : 0, cell: bi ? +bi.getAttribute('viewBox').split(' ')[2] : 1,
                   shape: getComputedStyle(svg).shapeRendering };
        }""")
        if info["bad"] or info["shape"] not in ("auto", "geometricPrecision"):
            smooth_bad.add(name)
        dev_per_unit = info["unit"] * dpr
        worst_up, worst_down = (0, ""), (9, "")
        if info["ball"]:                                   # ball sprite: one cell across the ball
            worst_up = (dev_per_unit / (info["cell"] / info["ball"]), "ball_spin cell")
        for im in info["imgs"]:
            src = im["src"]
            nat = await pg.evaluate("(s) => new Promise(r => { const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = s; })", src)
            if not nat: continue
            key = src.split("/")[-1][:24] if src.startswith("http") else "recolored " + str(round(im["w"], 1))
            ratio = dev_per_unit / (nat / im["w"])          # >1 stretched (soft), <1 shrunk
            if ratio > worst_up[0]: worst_up = (ratio, key)
            if ratio < worst_down[0]: worst_down = (ratio, key)
        dens[name] = {"screen_px_per_unit": round(dev_per_unit, 2), "most_stretched": [round(worst_up[0], 2), worst_up[1]],
                      "most_shrunk": [round(worst_down[0], 2), worst_down[1]]}
        await ctx.close()
    up = max(v["most_stretched"][0] for v in dens.values())
    down = min(v["most_shrunk"][0] for v in dens.values())
    res["density"] = {"value": dens, "verdict": verdict(up <= 1.25 and down >= 0.3, up <= 1.6 and down >= 0.2)}
    res["smoothing"] = {"value": sorted(smooth_bad) or "smooth defaults everywhere", "verdict": verdict(not smooth_bad)}

    # cost + pacing with a 4x slower CPU
    ctx = await b.new_context(viewport={"width": 390, "height": 664}, device_scale_factor=3)
    await ctx.add_init_script("localStorage.setItem('firstHandles.v1', JSON.stringify({profile:{name:'T',number:'23',primary:'purple',secondary:'gold'},completions:{},dev:true})); sessionStorage.setItem('firstHandles.titleSeen','1');")
    pg = await ctx.new_page()
    cdp = await ctx.new_cdp_session(pg)
    await pg.goto(f"{BASE}/tools/qa/harness.html?drill={drill}&court=1")
    await pg.wait_for_function("window.ready === true", timeout=20000)
    await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    cost = await pg.evaluate("renderCost(200)")
    await pg.goto(f"{BASE}/#/drill/{STEP.get(drill, '1-1')}")
    await pg.wait_for_selector(".anim__rig image"); await pg.wait_for_timeout(800)
    gaps = await pg.evaluate("""() => new Promise(r => { const t = []; const f = (x) => { t.push(x); if (t.length < 180) requestAnimationFrame(f); else r(t.slice(1).map((v, i) => v - t[i])); }; requestAnimationFrame(f); })""")
    await ctx.close()
    g = np.array(gaps); med = float(np.median(g))
    long = float((g > 1.5 * med + 4).mean())
    res["cost"] = {"value": {"ms_per_frame_4x_slower_cpu": round(cost, 2)}, "verdict": verdict(cost <= 6, cost <= 10)}
    res["pacing"] = {"value": {"median_gap_ms": round(med, 1), "long_frames": round(long, 3)},
                     "verdict": verdict(long <= 0.05, long <= 0.12)}
    return res



SPUR_JOINTS = {"knee": (("shinL", "shinR"), 60), "elbow": (("foreL", "foreR"), 30), "wrist": (("handL", "handR"), 30)}   # search radius, CSS px in the harness (knee ~100 px wide there)
# each joint is measured with only its own pieces drawn, so a hand on the knee or
# the shorts' hem never counts as a flaw
SPUR_PARTS = {"knee": ["thighL", "thighR", "shinL", "shinR"],
              "elbow": ["upperL", "upperR", "foreL", "foreR", "elbowL", "elbowR", "elbowDiscL", "elbowDiscR", "upperFrontL", "upperFrontR"],
              "wrist": ["wristL", "wristR", "foreL", "foreR", "handL", "handR", "thumbL", "thumbR"]}

async def alpha_frame(pg, clip):
    """Exact coverage of what's drawn (0..1 per pixel): render over black and over white."""
    shots = []
    for bg in ("000000", "ffffff"):
        await pg.evaluate(f"setBg('{bg}')")
        shots.append(np.array(Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB")).astype(float))
    return 1 - (shots[1] - shots[0]).mean(axis=2) / 255

async def show_only(pg, parts):
    await pg.evaluate("""(parts) => {
      const rig = document.querySelector('.anim__rig'); const ball = document.querySelector('.anim__ball');
      if (!parts) { rig.style.visibility = ''; rig.querySelectorAll('[data-j]').forEach(e => e.style.visibility = ''); if (ball) ball.style.visibility = ''; return; }
      rig.style.visibility = 'hidden'; if (ball) ball.style.visibility = 'hidden';
      rig.querySelectorAll('[data-j]').forEach(e => e.style.visibility = parts.includes(e.dataset.j) ? 'visible' : '');
    }""", parts)

async def spurs(pg, n=24, sigma=3.0, debug=None):
    """Dec 2 (Jon: "a tiny point pops out on the outer knee" and "where the
    inner wrist bends, the wrist separates and isn't smoothed out"). For each
    joint (knees, elbows, wrists), draws only that joint's pieces, measures
    exact coverage (over black and white) and compares the outline with a
    smoothed copy (Gaussian, sigma px at 2x):
      point = how far the outline sticks out past the smoothed one (px)
      notch = area of dents / see-through wedges cut into it (px)
      seam  = area of see-through lines inside the limb (px)
    within a radius of the joint. Worst over the loop, with its phase."""
    clip = {"x": 300, "y": 110, "width": 600, "height": 720}
    M = ("point", "notch", "seam")
    worst = {k: {m: (0, 0.0) for m in M} for k in SPUR_JOINTS}
    keys = sorted({k for v, _ in SPUR_JOINTS.values() for k in v} | {"foreL", "foreR"})
    yy = xx = None
    for i in range(n):
        ph = i / n
        await pg.evaluate(f"renderAt({ph}, 0)")
        pts = await pg.evaluate("""(ks) => Object.fromEntries(ks.map(k => { const el = document.querySelector(`[data-j=${k}]`);
            const m = el && el.getScreenCTM(); return [k, m ? [m.e, m.f] : null]; }))""", keys)
        for kind, (ks, reach) in SPUR_JOINTS.items():
            await show_only(pg, SPUR_PARTS[kind])
            A = await alpha_frame(pg, clip)
            body = A > 0.5
            smooth = ndi.gaussian_filter(body.astype(float), sigma) > 0.5
            out_dist = ndi.distance_transform_edt(~smooth)
            point = body & ~smooth
            notch = ndi.binary_opening(smooth & (A < 0.8), iterations=1)
            seam = ndi.binary_opening((ndi.distance_transform_edt(body) > 4) & (A < 0.94), iterations=1)
            if yy is None: yy, xx = np.ogrid[:A.shape[0], :A.shape[1]]
            for k in ks:
                if pts.get(k) is None: continue
                X, Y, R = (pts[k][0] - clip["x"]) * 2, (pts[k][1] - clip["y"]) * 2, reach * 2
                near = (xx - X) ** 2 + (yy - Y) ** 2 <= R * R
                if kind == "wrist" and pts.get("fore" + k[-1]):
                    # only the forearm side of the wrist (up to 4 CSS px past it): the
                    # crease where the thumb meets the hand is anatomy, not a flaw
                    EX, EY = (pts["fore" + k[-1]][0] - clip["x"]) * 2, (pts["fore" + k[-1]][1] - clip["y"]) * 2
                    ux, uy = X - EX, Y - EY; L = max((ux * ux + uy * uy) ** 0.5, 1e-6)
                    near &= ((xx - X) * ux + (yy - Y) * uy) / L <= 8
                vals = {"point": float(out_dist[point & near].max()) if (point & near).any() else 0.0,
                        "notch": int((notch & near).sum()), "seam": int((seam & near).sum())}
                for m in M:
                    if vals[m] > worst[kind][m][0]: worst[kind][m] = (vals[m], ph)
            if debug and abs(ph - debug[0]) < 1e-6:
                out = np.dstack([A * 230 + 25] * 3); out[point & (out_dist > 1.5)] = [0, 255, 0]; out[notch] = [0, 200, 255]; out[seam] = [255, 60, 60]
                Image.fromarray(out.astype("uint8")).save(debug[1].replace(".png", f"_{kind}.png"))
        await show_only(pg, None)
    value = {k: {m: {"px": round(v[m][0], 1), "at": round(v[m][1], 3)} for m in M} for k, v in worst.items()}
    lim = lambda k, m: SPUR_POINT[k] if m == "point" else SPUR_LIMIT[m]
    bad = [(k, m) for k, v in worst.items() for m in M if v[m][0] > lim(k, m)[1]]
    warn = [(k, m) for k, v in worst.items() for m in M if v[m][0] > lim(k, m)[0]]
    return {"value": value, "verdict": verdict(not warn, not bad)}

# (pass, warn) in 2x px, calibrated Dec 2 (ANIMATION_QA.md #25): knee points were
# 2.2-3.0 before the fix and 1.0 after; wrist splinters 3.2-4.1 before, 1.0-2.2 after
# (the 2.0-2.2 left are finger creases / a 2 px blip); wedges 40-209 before, 5-31
# after; see-through seams 52-216 before, 0 after.
SPUR_LIMIT = {"point": (1.5, 2.0), "notch": (40, 90), "seam": (20, 60)}
SPUR_POINT = {"knee": (1.5, 2.0), "elbow": (1.5, 2.5), "wrist": (2.5, 3.0)}


async def shoulder_drop(pg, n=16, debug=None):
    """Dec 2 (Jon: "the shoulders poke out above the jersey during the low leaning
    drills"). A real shoulder slopes down from the jersey strap into the arm. Per
    side and frame: how far the top of the visible upper arm sits below the top
    of the jersey strap beside it (CSS px; bigger = shoulder slopes away, near 0
    or below = it sits level with the strap like a shelf). Value: the lowest drop
    over the loop per side, and its phase."""
    clip = {"x": 300, "y": 110, "width": 600, "height": 720}
    worst = {"L": (1e9, 0.0), "R": (1e9, 0.0)}
    for i in range(n):
        ph = i / n
        await pg.evaluate(f"renderAt({ph}, 0)")
        sh = await pg.evaluate("""() => Object.fromEntries(['upperL','upperR'].map(k => { const m = document.querySelector(`[data-j=${k}]`).getScreenCTM(); return [k, [m.e, m.f]]; }))""")
        await show_only(pg, ["torso"]); T = await alpha_frame(pg, clip) > 0.5
        await show_only(pg, ["upperL", "upperR", "upperFrontL", "upperFrontR", "elbowL", "elbowR"]); U = await alpha_frame(pg, clip) > 0.5
        await show_only(pg, None)
        arm = U & ~T
        for side in ("L", "R"):
            X, Y = (sh["upper" + side][0] - clip["x"]) * 2, (sh["upper" + side][1] - clip["y"]) * 2
            x0, x1 = int(max(X - 70, 0)), int(min(X + 70, arm.shape[1]))
            y0, y1 = int(max(Y - 90, 0)), int(min(Y + 50, arm.shape[0]))
            a = arm[y0:y1, x0:x1]; t = T[y0:y1, x0:x1]
            if not a.any() or not t.any(): continue
            arm_top = y0 + np.where(a.any(1))[0].min()
            # strap top: the torso's highest pixel in the columns where the arm is
            cols = np.where(a.any(0))[0]
            tc = t[:, cols]
            if not tc.any(): continue
            strap_top = y0 + np.where(tc.any(1))[0].min()
            drop = (arm_top - strap_top) / 2
            if drop < worst[side][0]: worst[side] = (drop, ph)
    value = {s: {"drop_px": round(v[0], 1), "at": round(v[1], 3)} for s, v in worst.items()}
    low = min(v[0] for v in worst.values())
    return {"value": value, "verdict": verdict(low >= SHOULDER_DROP[0], low >= SHOULDER_DROP[1])}

SHOULDER_DROP = (2.0, 0.0)    # (pass, warn) CSS px: approved drills 2.5-6, the rejected deep stances -4 to -1.5 (ANIMATION_QA.md #26)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


async def main_async(drill, out):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=2)
        await pg.goto(f"{BASE}/tools/qa/harness.html?drill={drill}&hand=left")
        await pg.wait_for_function("window.ready === true", timeout=20000)
        T = await pg.evaluate("track(480)")
        res = motion_checks(T)
        res["hand_meets"] = await hand_meets(pg, T)
        await pg.evaluate("setBg('ff00ff')")
        res["arm_hidden"] = await arm_hidden(pg)
        res["spurs"] = await spurs(pg)
        res["shoulders"] = await shoulder_drop(pg)
        import bounds as _bounds   # layer bounds map (docs/LAYER_BOUNDS.md)
        v, detail = _bounds.verdict_of(await _bounds.measure(pg, [i / 16 for i in range(16)]))
        res["bounds"] = {"value": detail, "verdict": v}
        hv, hdetail = _bounds.head_verdict(await _bounds.head_slot(pg, [i / 8 for i in range(8)]))
        res["head_slot"] = {"value": hdetail, "verdict": hv}
        await pg.close()
        res.update(await render_checks(b, drill))
        await b.close()
    json.dump(res, open(os.path.join(out, "feel.json"), "w"), indent=1)
    worst = "PASS"
    for k, v in res.items():
        print(f"FEEL {k:11s} {v['verdict']:4s} {json.dumps(v['value'])}")
        if v["verdict"] == "FAIL": worst = "FAIL"
        elif v["verdict"] == "WARN" and worst == "PASS": worst = "WARN"
    print(f"FEEL VERDICT: {worst}")
    return worst


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("drill"); ap.add_argument("--out")
    a = ap.parse_args(); out = a.out or f"/tmp/review_{a.drill}"; os.makedirs(out, exist_ok=True)
    w = asyncio.run(main_async(a.drill, out))
    sys.exit(1 if w == "FAIL" else 0)


if __name__ == "__main__":
    main()
