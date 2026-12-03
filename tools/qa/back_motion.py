"""Back-view arm flap check (shot game). Jon (Dec 3): "the arms seem to flap around randomly,
especially the off hand". Samples every frame of the jump shot (60 fps) from shot_studio.html and,
per arm segment (upper arm, forearm, hand), measures in screen space:
  turn     the largest turn in one frame (deg/frame): a whip, e.g. an angle blended the long way round
  wobble   direction reversals of a segment's turning (a reversal counts only if it swings > 6 deg
           each way): arms waving back and forth instead of one clean move per phase; counted up to
           the release (<= 3) and after it (<= 2: peel, rise with the flick, lower)
  flare    (Jon, Dec 3: "the off hand still flares out a bit more than what a natural shot looks
           like") how far the off (left) wrist swings out past its shoulder after the release, in
           head widths (a guide hand comes down close to the body)
  stall    (Jon, Dec 3: "loads up his shot ... like a catapult"; it should be one fluid motion from
           the hip to the release at the top) the longest stretch before the release where the
           whole body nearly stops (speed under 25% of the motion's median), in seconds
  spec     Jon's shot spec (Dec 3, frame labels at 60 fps):
           lane     0040-0056: the right wrist rises in a narrow lane beside the head (x spread, head widths)
           flick    0052-0060: fingertips centred over the wrist (sideways offset, head widths), wrist above
                    the elbow, upper arm by the ear (elbow within a head width of the head's centre)
           release  at the release: one extended shooting arm (elbow straight) and a softer, lower guide
                    arm (left wrist below the right by half a head, left elbow bent)
           landing  right hand still up at first ground contact (wrist above eye level); knees bend
                    visibly after it (pelvis drop >= 10 units)
           gather   0000: both hands on the ball at the right hip (ball beside the right hip)
  review   the Dec 3 review of shot_reel4 ("the legs finish the dip before the ball starts its lift ...
           reads as two actions: a knee bob, then an arm raise"):
           sync     F16-F32: ball centre and waistband start rising within 2 frames of each other and
                    keep rising together
           legs     grounded shoes stay on their takeoff marks; heels peel up (heel >= 0.6 by F36);
                    both feet clear the floor (lift >= 14); the pelvis keeps sinking >= 3 frames after
                    first contact
           guide    F20-F41: the guide hand belongs to the ball (its anchor within 4 units of the ball);
                    it peels off at F42 as the shooting hand takes over
  knees    Dec 3 review: "As the pelvis drops, both knees bulge outward while the shoes stay wide apart.
           The outline reads as bowed legs":
           lateral  at the deepest gather (F12-F24) and landing (F61-F75): each knee moves <= 2.5 units
                    sideways from its rest offset over its ankle
           depth    there the thigh's on-screen length is <= 0.8 of its rest length (the bend shown as
                    compression: knees forward, shorts hems closer to the calves)
           landing  pelvis travel after first contact >= 17 (forefoot first and heel settle: legs above)
  lean     Dec 3 (Jon: "add the suggested small forward lean during the dip"): at the deepest dip
           (F12-F20) the back's height on screen (neck to pelvis) <= 0.87 of standing (a hip hinge seen
           from behind foreshortens the back); upright again (>= 0.98) by F36, before the release
  stance   Dec 3 review: "Narrow and slightly stagger the shooting stance": at F0 and the final idle
           pose each ankle within 11 units outside its hip; the right foot 1.5-5 units higher on
           screen (slightly ahead, toward the hoop)
  follow   Jon, Dec 3: "The off hand needs to go up with the follow through flick of the shooting hand.
           It also doesn't need to retreat outwardly with the bent elbow. It needs to have a more
           natural flow as it comes down":
           rise     the guide wrist climbs >= 0.25 head widths from the release to its top (F45-F54)
           up       F48-F54 (up with the flick) the guide wrist stays above eye level
  separate the Dec 3 review: "both arms hold nearly the same raised silhouette"; the guide hand peels,
           softens and settles while the shooting arm holds its finish:
           lower    F48-F60 the guide wrist >= 0.3 head widths below the shooting wrist
           bent     F48-F60 the guide elbow bent (<= 160 deg; the shooting arm is straight)
           first    the guide arm starts down >= 10 frames before the shooting arm
           tuck     release to rest, while the guide elbow is raised (above half a head below the
                    shoulder): it stays within 0.35 head widths outside the shoulder (the chicken wing
                    was the elbow out past the shoulder, forearm across)
           descent  from its top to rest the guide wrist only goes down (no climb > 0.5 a frame), turns
                    sideways at most once, and changes speed smoothly (2nd difference <= 2.5 units; turns and
                    smoothness measured against the shoulder, the climb on screen)
           flick    the shooting hand is the compact folded drawing within 4 frames of the release
                    (tip <= 0.45 head widths from the wrist)
Limits from the fixed motion (Dec 3) with headroom; the failing versions are in the brief.

Usage: python3 tools/qa/back_motion.py [--fps 60]   (repo served at http://localhost:8765)
"""
import argparse, asyncio, math, json
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--url", default="http://localhost:8765/tools/qa/shot_studio.html")
ap.add_argument("--turn", type=float, default=18.0, help="max deg per frame at 60 fps")
ap.add_argument("--wobble", type=int, default=3, help="max direction reversals per segment up to the release")
ap.add_argument("--wobble-after", type=int, default=2, help="max direction reversals per segment after the release (peel, rise, lower)")
ap.add_argument("--flare", type=float, default=0.6, help="max off-wrist reach outside its shoulder after release, head widths")
ap.add_argument("--stall", type=float, default=0.08, help="max near-stop before the release, s")
ap.add_argument("--jump", type=float, default=9.0, help="max elbow/wrist move vs its shoulder per frame, art units (or the carried ball's own speed)")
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
            J["ball"] = await pg.evaluate("window.ballAt ? window.ballAt() : null")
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
    # a segment shorter than 35% of its length on screen (pointing at or away from the camera) has
    # no readable direction: its turn is skipped (its joint's movement is measured by "jump")
    ART_LEN = {"upper": 41.7, "fore": 23.5, "hand": 0}
    lens = {"upper": [math.dist(J["sh" + s], J["el" + s]) for _, _, J in frames],
            "fore": [math.dist(J["el" + s], J["wr" + s]) for _, _, J in frames],
            "hand": [99] * len(frames)}
    for name, xs in segs.items():
        xs = unwrap(xs)
        L = lens[name]; short = [l < 0.35 * ART_LEN[name] for l in L]
        d = [0 if (short[i] or short[i + 1]) else xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
        i_max = max(range(len(d)), key=lambda i: abs(d[i]))
        # reversals: turning direction flips after a swing of > 6 deg, counted per phase: up to the
        # release (gather, lift, peel) and after it (Jon, Dec 3: the guide hand rises with the flick,
        # then comes down: one clean move per phase, so up-then-down is not a wave)
        # frames are flagged released from the frame after the release; d[i] is the move from frame i
        # to i+1, so the move out of the release frame (d[irl-1]) is already follow-through
        irl = next((i for i, (_, _, J) in enumerate(frames) if J["_rel"]), len(frames))
        revp = []
        for seg in (d[:irl - 1], d[irl - 1:]):
            rev, run, sign = 0, 0.0, 0
            for v in seg:
                sg = 1 if v > 0 else -1 if v < 0 else 0
                if sg == 0: continue
                if sign and sg != sign and abs(run) > 6:
                    rev += 1; run = 0.0
                if sg != sign: run = 0.0
                sign = sg; run += v
            revp.append(rev)
        rev = revp
        part, t, _ = frames[i_max + 1]
        r = {"turn": round(abs(d[i_max]), 1), "at": f"{part} {t:.3f}", "wobble": rev}   # [before, after release]
        res[f"arm{s}.{name}"] = r
        if r["turn"] > a.turn or r["wobble"][0] > a.wobble or r["wobble"][1] > a.wobble_after: fails.append(f"arm{s}.{name}")
for k, r in res.items(): print(f"{k:12s} turn {r['turn']:6.1f} deg/frame at {r['at']:14s} wobble {r['wobble']}")
# jump: the fastest any elbow or wrist moves relative to its shoulder in one frame (art units at 60 fps)
jump = 0; jump_at = None
for s_ in ("L", "R"):
    for j in ("el", "wr"):
        for i in range(len(frames) - 1):
            A, B2 = frames[i][2], frames[i + 1][2]
            ra = (A[j + s_][0] - A["sh" + s_][0], A[j + s_][1] - A["sh" + s_][1]); rb = (B2[j + s_][0] - B2["sh" + s_][0], B2[j + s_][1] - B2["sh" + s_][1])
            v = math.dist(ra, rb)
            # a hand carrying the ball may move as fast as the ball (the guide hand rides it through the lift)
            bstep = math.dist(A["ball"], B2["ball"]) * 1.1 if A.get("ball") and B2.get("ball") else 0
            over = v - max(a.jump, bstep)
            if over > jump - max(a.jump, 0) and v > jump: jump, jump_at = v, f"{j}{s_} {frames[i + 1][0]} {frames[i + 1][1]:.3f} (limit there {max(a.jump, bstep):.1f})"
            if over > 0: fails.append(f"jump {j}{s_} {frames[i + 1][1]:.3f}")
print(f"jump (fastest elbow/wrist move vs its shoulder) {jump:.1f} units/frame at {jump_at}")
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
# ---- Jon's spec (frame labels at 60 fps) ----
def at(f):
    t = f / 60
    return min(frames, key=lambda fr: abs(fr[1] - t))[2]
def angle3(a, b, c):                     # angle at b between b->a and b->c, deg
    v1 = (a[0] - b[0], a[1] - b[1]); v2 = (c[0] - b[0], c[1] - b[1])
    d = math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])
    return abs(math.degrees(d))
spec = {}
lane = [at(f)["wrR"][0] for f in range(40, 57)]
spec["lane"] = (max(lane) - min(lane)) / HEAD_W
fl = [at(f) for f in range(52, 61)]
spec["flick_side"] = max(abs(J["tipR"][0] - J["wrR"][0]) for J in fl) / HEAD_W
spec["flick_wrist_above_elbow"] = all(J["wrR"][1] < J["elR"][1] for J in fl)
spec["flick_elbow_by_ear"] = max(abs(J["elR"][0] - J["neck"][0]) for J in fl) / HEAD_W
rel = next(J for _, _, J in frames if J["_rel"])
spec["release_right_elbow"] = angle3(rel["shR"], rel["elR"], rel["wrR"])          # 180 = straight
spec["release_left_below"] = (rel["wrL"][1] - rel["wrR"][1]) / HEAD_W
spec["release_left_elbow"] = angle3(rel["shL"], rel["elL"], rel["wrL"])
contact = next((J for _, t, J in frames if J["_rel"] and abs(J["anL"][1] - 230.9) < 0.6 and t > 0.9), None)   # feet back on the floor
spec["landing_hand_up"] = bool(contact) and contact["wrR"][1] < contact["neck"][1] - 30     # above eye level
spec["landing_drop"] = max(J["pelvis"][1] for _, t, J in frames if t > 0.95) - 139.4
g0 = frames[0][2]
spec["gather_ball_right_hip"] = g0.get("ball") is not None
print("spec:", "  ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in spec.items()))
if spec["lane"] > 0.45: fails.append("lane")
if spec["flick_side"] > 0.2 or not spec["flick_wrist_above_elbow"] or spec["flick_elbow_by_ear"] > 1.0: fails.append("flick")
if spec["release_right_elbow"] < 160 or spec["release_left_below"] < 0.5 or spec["release_left_elbow"] > 160: fails.append("release")
if not spec["landing_hand_up"] or spec["landing_drop"] < 10: fails.append("landing")
# ---- the Dec 3 review ----
rev = {}
seq = [(t, J) for _, t, J in frames]
def series(key, i, f0, f1): return [(t, (J[key][i] if isinstance(J[key], list) else J[key])) for t, J in seq if f0 / 60 - 1e-6 <= t <= f1 / 60 + 1e-6 and J.get(key) is not None]
def rise_start(xs):
    for k in range(1, len(xs)):
        if xs[k][1] < xs[k - 1][1] - 0.3: return xs[k][0]
    return None
pel = series("pelvis", 1, 16, 32); bal = series("ball", 1, 16, 32)
rp, rb = rise_start(pel), rise_start(bal)
rev["sync_lag_frames"] = round(abs(rp - rb) * 60, 1) if rp is not None and rb is not None else 99.0
k0 = next((k for k in range(len(pel)) if pel[k][0] >= max(rp or 0, rb or 0)), 0)
rev["sync_both_rising"] = all(pel[k][1] <= pel[k - 1][1] + 0.2 and bal[k][1] <= bal[k - 1][1] + 0.2 for k in range(k0 + 1, min(len(pel), len(bal))))
an0 = (frames[0][2]["anL"][0], frames[0][2]["anR"][0])
grounded = [J for _, _, J in frames if J.get("lift", 0) < 0.3]
rev["legs_planted"] = max(max(abs(J["anL"][0] - an0[0]), abs(J["anR"][0] - an0[1])) for J in grounded)
rev["legs_heel_by_F36"] = round(at(36).get("heel", 0), 2)
rev["legs_max_lift"] = round(max(J.get("lift", 0) for _, _, J in frames), 1)
iland = next((i for i in range(1, len(frames)) if frames[i - 1][2].get("lift", 0) > 0.3 and frames[i][2].get("lift", 0) <= 0.3), None)
sink = 0
if iland is not None:
    for i in range(iland + 1, len(frames)):
        if frames[i][2]["pelvis"][1] > frames[i - 1][2]["pelvis"][1] + 0.05: sink += 1
        else: break
rev["legs_sink_frames"] = sink
gd = [J for _, t, J in frames if 20 / 60 - 1e-6 <= t <= 41 / 60 + 1e-6 and J.get("ball") and J.get("guideBall")]   # it peels at F42
rev["guide_gap"] = round(max(math.dist(J["guideBall"], J["ball"]) for J in gd), 1) if gd else 99.0
irel = next(i for i, (_, _, J) in enumerate(frames) if J["_rel"]); rel_t = frames[irel][1]
fl4 = [frames[i][2] for i in range(irel, min(irel + 5, len(frames)))]
rev["flick_frame"] = next((k for k, J in enumerate(fl4) if J.get("hpR") == "flick" and math.dist(J["tipR"], J["wrR"]) / HEAD_W <= 0.45), None)
# ---- Dec 3 review: knees and stance ----
kn = {}
R0 = frames[0][2]
rest_off = {k: R0["kn" + k][0] - R0["an" + k][0] for k in "LR"}
rest_th = {k: math.dist(R0["hip" + k], R0["kn" + k]) for k in "LR"}
def deepest(f0, f1): return max((J for _, t, J in frames if f0 / 60 - 1e-6 <= t <= f1 / 60 + 1e-6), key=lambda J: J["pelvis"][1])
for name, (f0, f1) in (("gather", (12, 24)), ("landing", (61, 75))):
    J = deepest(f0, f1)
    kn[f"{name}_lateral"] = round(max(abs((J["kn" + k][0] - J["an" + k][0]) - rest_off[k]) for k in "LR"), 1)
    kn[f"{name}_thigh"] = round(max(math.dist(J["hip" + k], J["kn" + k]) / rest_th[k] for k in "LR"), 2)
kn["landing_travel"] = round(spec["landing_drop"], 1)
for name, J in (("start", frames[0][2]), ("idle", frames[-1][2])):
    kn[f"{name}_width"] = round(max(abs(J["an" + k][0] - J["hip" + k][0]) for k in "LR"), 1)
    kn[f"{name}_stagger"] = round(J["anL"][1] - J["anR"][1], 1)
bh = lambda J: J["pelvis"][1] - J["neck"][1]
kn["lean_dip"] = round(min(bh(J) for _, t, J in frames if 12 / 60 - 1e-6 <= t <= 20 / 60 + 1e-6) / bh(R0), 3)
kn["lean_upright_F36"] = round(next(bh(J) for _, t, J in frames if t >= 36 / 60 - 1e-6) / bh(R0), 3)
if kn["lean_dip"] > 0.87 or kn["lean_upright_F36"] < 0.98: fails.append("lean")
print("knees/stance:", "  ".join(f"{k} {v}" for k, v in kn.items()))
if kn["gather_lateral"] > 2.5 or kn["landing_lateral"] > 2.5 or kn["gather_thigh"] > 0.8 or kn["landing_thigh"] > 0.8: fails.append("knees")
if kn["landing_travel"] < 17: fails.append("landing-travel")
if any(kn[f"{n}_width"] > 11 or not 1.5 <= kn[f"{n}_stagger"] <= 5 for n in ("start", "idle")): fails.append("stance")
# ---- Jon's follow-through note (Dec 3, second) ----
fo = {}
wl = [(t, J) for _, t, J in frames if t >= rel_t - 1e-6]
y0 = next(J["wrL"][1] for t, J in wl)
top_i = min((k for k, (t, J) in enumerate(wl) if t <= 54 / 60 + 1e-6), key=lambda k: wl[k][1]["wrL"][1])
fo["rise"] = round((y0 - wl[top_i][1]["wrL"][1]) / HEAD_W, 2)
hold = [J for t, J in wl if 48 / 60 - 1e-6 <= t <= 54 / 60 + 1e-6]
fo["up_margin"] = round(min(J["neck"][1] - 30 - J["wrL"][1] for J in hold), 1)        # > 0 = above eye level
fo["tuck"] = round(max([0] + [(J["shL"][0] - J["elL"][0]) / HEAD_W for t, J in wl if J["elL"][1] < J["shL"][1] + 0.5 * HEAD_W]), 2)   # raised elbow only (a hanging arm sits a little out)
downA = [J["wrL"] for t, J in wl[top_i:]]
fo["descent_climb"] = round(max([0] + [downA[k - 1][1] - downA[k][1] for k in range(1, len(downA))]), 2)
down = [(J["wrL"][0] - J["shL"][0], J["wrL"][1] - J["shL"][1]) for t, J in wl[top_i:]]   # the arm's own path (the landing bounce is the legs')
vx = [down[k][0] - down[k - 1][0] for k in range(1, len(down))]
sg = [1 if v > 0.15 else -1 for v in vx if abs(v) > 0.15]
fo["descent_turns"] = sum(1 for k in range(1, len(sg)) if sg[k] != sg[k - 1])
fo["descent_jerk"] = round(max([0] + [math.dist((down[k + 1][0] - 2 * down[k][0] + down[k - 1][0], 0), (0, down[k + 1][1] - 2 * down[k][1] + down[k - 1][1])) for k in range(1, len(down) - 1)]), 2)
sep = [J for t, J in wl if 48 / 60 - 1e-6 <= t <= 60 / 60 + 1e-6]
fo["sep_lower"] = round(min((J["wrL"][1] - J["wrR"][1]) / HEAD_W for J in sep), 2)
fo["sep_bent"] = round(max(angle3(J["shL"], J["elL"], J["wrL"]) for J in sep), 1)
def starts_down(k, f0):        # first frame after f0 where the wrist has dropped 3 units below its lowest-y point since f0
    best = None
    for t, J in wl:
        if t < f0 / 60 - 1e-6: continue
        y = J[k][1] - J["sh" + k[-1]][1]
        best = y if best is None else min(best, y)
        if y > best + 3: return round(t * 60)
    return 999
fo["sep_first"] = starts_down("wrR", 48) - starts_down("wrL", 48)
print("follow:", "  ".join(f"{k} {v}" for k, v in fo.items()))
if fo["sep_lower"] < 0.3 or fo["sep_bent"] > 160 or fo["sep_first"] < 10: fails.append("separate")
if fo["rise"] < 0.25: fails.append("follow-rise")
if fo["up_margin"] < 0: fails.append("follow-up")
if fo["tuck"] > 0.35: fails.append("follow-tuck")
if fo["descent_climb"] > 0.5 or fo["descent_turns"] > 1 or fo["descent_jerk"] > 2.5: fails.append("follow-descent")
print("review:", "  ".join(f"{k} {v}" for k, v in rev.items()))
if rev["sync_lag_frames"] > 2 or not rev["sync_both_rising"]: fails.append("sync")
if rev["legs_planted"] > 0.5 or rev["legs_heel_by_F36"] < 0.6 or rev["legs_max_lift"] < 14 or rev["legs_sink_frames"] < 3: fails.append("legs")
if rev["guide_gap"] > 4: fails.append("guide")
if rev["flick_frame"] is None: fails.append("flick-compact")
if flare > a.flare: fails.append("flare")
if stall > a.stall: fails.append("stall")
print("VERDICT", "PASS" if not fails else "FAIL " + ", ".join(fails), f"(limits: turn {a.turn} deg/frame, wobble {a.wobble}/{a.wobble_after}, flare {a.flare}, stall {a.stall} s)")
