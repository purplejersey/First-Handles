"""Guide (off) arm follow-through for the bonus shot: writes the armL keys from F60 to F96 in
js/components/shotMotion.js from a path, instead of hand-tuned angles.

Jon, Dec 3: "The off hand needs to go up with the follow through flick of the shooting hand. It also
doesn't need to retreat outwardly with the bent elbow. It needs to have a more natural flow as it
comes down." The hand rises with the flick and holds beside his head (keys F45-F56, by hand); from
F56 it comes down the way a raised arm lowers in front of the body: elbow and hand drop along the
shoulder line, pass in front of his chest (behind the jersey from the camera, forearm and hand
foreshortened), then settle at his side. Angles from a path flipped the forearm while it was short
(the hand spun), so the forearm angle turns evenly in time; lengths come from the path.

usage: python3 tools/motion/guide_follow.py [hand_in elbow_in]   (defaults 10 7; art units)
checks: tools/qa/back_motion.py ("follow", playbook #33)
"""
import re, math, sys, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
UP, FO = 43.46, 24.16
def segA(dx, dy): return math.degrees(math.atan2(-dx, dy))
def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
IN = float(sys.argv[1]) if len(sys.argv) > 1 else 10
EIN = float(sys.argv[2]) if len(sys.argv) > 2 else 7
E0, E1, W0, W1 = (0.0, -31.3), (-17.0, 40.0), (0.0, -55.5), (-24.4, 63.0)
keys = []; pua, pfa = 180.0, -180.0
for f in [60, 64] + list(range(66, 81)) + [84, 88, 92, 96]:
    e = ease((f - 56) / 36); sw = math.sin(math.pi * e)
    wr = (W0[0] + (W1[0] - W0[0]) * e ** 2.2 + IN * sw ** 1.5, W0[1] + (W1[1] - W0[1]) * e)   # mid-way the hand passes in front of his chest
    el = (E0[0] + (E1[0] - E0[0]) * e ** 2.5 + EIN * sw, E0[1] + (E1[1] - E0[1]) * e)   # mid-way the elbow is in front of him: behind the jersey from here
    ua = segA(*el); ul = max(.06, math.hypot(*el) / UP)
    fv = (wr[0] - el[0], wr[1] - el[1]); fs = 1 - .65 * sw ** 2    # mid-way the forearm points at the hoop: short from behind
    fl = max(.08, fs * math.hypot(*fv) / FO)
    fa = -180 + 198 * ease((f - 62) / 24)    # the forearm turns evenly from up to hanging (by position it flipped while short)
    ua = pua + ((ua - pua + 180) % 360 - 180); pua = ua
    hl = max(.3, min(1, fl / .6))
    hp = "guide" if e < 0.42 else "rest"
    keys.append((f, f'arm({ua:.0f}, {ul:.2f}, {fa:.0f}, {fl:.2f}, 0, "{hp}", {hl:.2f})'))
    print(f, [round(v, 1) for v in el], [round(v, 1) for v in wr], keys[-1][1])
p = 'js/components/shotMotion.js'; L = open(p).read().split('\n'); out = []
for l in L:
    m = re.search(r'\{ t: F\((\d+)\)', l)
    if m and int(m.group(1)) >= 58 and 'armL:' in l:
        if re.fullmatch(r'\s*\{ t: F\(\d+\), pose: \{ armL: (guide|arm)\([^)]*\) \} \},', l): continue
        l = re.sub(r'armL: (guide|arm)\([^)]*\), ', '', l); l = re.sub(r', armL: (guide|arm)\([^)]*\)', '', l)
    out.append(l)
res = []; pend = keys[:]
for l in out:
    m = re.search(r'\{ t: F\((\d+)\)', l)
    while m and pend and pend[0][0] < int(m.group(1)):
        f, a = pend.pop(0); res.append(f'  {{ t: F({f}), pose: {{ armL: {a} }} }},')
    if m and pend and pend[0][0] == int(m.group(1)):
        f, a = pend.pop(0); l = l.replace('pose: { ', f'pose: {{ armL: {a}, ', 1)
    res.append(l)
open(p, 'w').write('\n'.join(res))
