"""Arm follow-through for the bonus shot: writes each arm's keys from the end of its hold to rest in
js/components/shotMotion.js from a path, instead of hand-tuned angles.

Jon, Dec 3: "The off hand needs to go up with the follow through flick of the shooting hand. It also
doesn't need to retreat outwardly with the bent elbow. It needs to have a more natural flow as it
comes down." Dec 3 review: "The intended action is simply a child lowering his arms"; the two arms
should not share a silhouette (the guide arm settles first, the shooting arm holds its finish).

Both arms lower the way a raised arm comes down in front of the body, seen from behind: elbow and
hand drop along the shoulder line, the hand passes in front of his chest (behind the jersey from the
camera, forearm and hand foreshortened), the elbow passes the shoulder end-on (the rig crops a limb
pointing at the camera to a disc, so nothing flips), then the arm comes back into view along his
ribs and settles at his side. By position alone the forearm flipped while short and the hand spun,
so the forearm angle turns evenly in time; lengths come from the path.

The shooting arm is keyed as a forward swing above the shoulder (negative 2D length, the rig's
convention for an arm reaching toward the hoop) and as a hanging arm below it: its angle hardly
changes, the length runs through zero as the elbow passes the shoulder.

usage: python3 tools/motion/arm_follow.py
checks: tools/qa/back_motion.py ("follow", "separate"; playbook #33, #34)
"""
import math, os, re

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

ART = {"L": (43.46, 24.16), "R": (43.16, 24.16)}          # upper arm, forearm (art units, rest pose)
REST = {"L": (23, 1, 18, 1), "R": (-22, 1, -18.7, 1)}      # rest keys (ua, ul, fa, fl)


def seg_a(dx, dy): return math.degrees(math.atan2(-dx, dy))
def dir_of(a): r = math.radians(a); return (-math.sin(r), math.cos(r))
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def joints(side, ua, ul, fa, fl):
    up, fo = ART[side]
    el = tuple(v * up * ul for v in dir_of(ua))
    wr = tuple(el[i] + dir_of(fa)[i] * fo * fl for i in range(2))
    return el, wr


# per arm: when it starts down (its top pose is the key at t0), when it reaches rest, how far the hand
# and elbow swing in front of him (art units, toward his spine), the hand drawing while it is up
ARMS = {
    "L": dict(t0=54, t1=90, top=(165, .66, -166, 1), hand_up="guide", hand_in=22, elbow_in=7, inward=+1, turn=(8, 10)),
    "R": dict(t0=70, t1=94, top=(4, -.96, 180, 1), hand_up="flick", hand_in=20, elbow_in=7, inward=-1, turn=(2, 0)),
}


def keys_for(side, c):
    up, fo = ART[side]
    E0, W0 = joints(side, *c["top"])
    E1, W1 = joints(side, *REST[side])
    fa0, fa1 = c["top"][2], REST[side][2]
    t0, t1 = c["t0"], c["t1"]
    mid0, mid1 = t0 + (t1 - t0) // 4, t0 + 3 * (t1 - t0) // 4
    frames = sorted(set(list(range(t0 + 2, t1 + 1, 2)) + list(range(mid0, mid1 + 1)) + [t1, 96]))
    out, pua = [], c["top"][0]
    for f in frames:
        e = ease((f - t0) / (t1 - t0)); sw = math.sin(math.pi * e); inn = c["inward"]
        el = (E0[0] + (E1[0] - E0[0]) * e ** 2.5 + inn * c["elbow_in"] * sw, E0[1] + (E1[1] - E0[1]) * e)
        wr = (W0[0] + (W1[0] - W0[0]) * e ** 2.2 + inn * c["hand_in"] * sw ** 1.5, W0[1] + (W1[1] - W0[1]) * e)
        ul = max(.04, math.hypot(*el) / up)
        ua = seg_a(*el)
        if c["top"][1] < 0 and el[1] < 0:            # forward swing above the shoulder: flipped length
            ua += 180; ul = -ul
        ua = pua + ((ua - pua + 180) % 360 - 180); pua = ua
        fv = (wr[0] - el[0], wr[1] - el[1]); fs = 1 - .65 * sw ** 2
        fl = max(.08, fs * math.hypot(*fv) / fo)
        ta, tb = c["turn"]                          # the forearm's turn: from t0+ta to t1-tb
        u = max(0.0, min(1.0, (f - (t0 + ta)) / (t1 - tb - t0 - ta)))
        fa = fa0 + (fa1 - fa0) * (math.sin(u * math.pi / 2) if c.get("turn_early") else ease(u))   # turn_early: most of the turn first
        hl = max(.15, min(1, fl / .6, 1 - .85 * sw))   # mid-way the hand points at the hoop: foreshortened
        hp = c["hand_up"] if e < 0.30 else "rest"
        if f >= t1: ua, ul, fa, fl, hl = REST[side][0] + round((pua - REST[side][0]) / 360) * 360, 1, fa1, 1, 1
        out.append((f, f'arm({ua:.0f}, {ul:.2f}, {fa:.0f}, {fl:.2f}, 0, "{hp}", {hl:.2f})'))
    return out


def write(side, keys, t_from):
    p = "js/components/shotMotion.js"; L = open(p).read().split("\n"); a = f"arm{side}"
    only = re.compile(r"\s*\{ t: F\(\d+\), pose: \{ " + a + r": (guide|arm)\([^)]*\) \} \},")
    out = []
    for l in L:
        m = re.search(r"\{ t: F\((\d+)\)", l)
        if m and int(m.group(1)) > t_from and a + ":" in l:
            if only.fullmatch(l): continue
            l = re.sub(a + r": (guide|arm)\([^)]*\), ", "", l); l = re.sub(r", " + a + r": (guide|arm)\([^)]*\)", "", l)
        out.append(l)
    res, pend = [], keys[:]
    for l in out:
        m = re.search(r"\{ t: F\((\d+)\)", l)
        while m and pend and pend[0][0] < int(m.group(1)):
            f, k = pend.pop(0); res.append(f"  {{ t: F({f}), pose: {{ {a}: {k} }} }},")
        if m and pend and pend[0][0] == int(m.group(1)):
            f, k = pend.pop(0); l = l.replace("pose: { ", f"pose: {{ {a}: {k}, ", 1)
        res.append(l)
    open(p, "w").write("\n".join(res))


if __name__ == "__main__":
    for side, c in ARMS.items():
        ks = keys_for(side, c)
        write(side, ks, c["t0"])
        print(side, len(ks), "keys", ks[0][1], "...", ks[-1][1])
