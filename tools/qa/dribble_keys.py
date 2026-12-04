"""Generates shotMotion.js DRIBBLE (Dec 3, Jon's six-pose rear-view dribble sheet) from ball physics
and the back rig's arm geometry, so the ball rides the finger pads on contact and the arm is solved
from the hand (not hand-tuned angles). Prints the JS key list; paste it over DRIBBLE.

Poses (60 fps, loop of N frames, frame N = frame 0):
  1 control  F0       ball at the right hip under the contact hand (follow drawing), at rest
  2 push     F0-F7    elbow extends, the pads carry the ball down, accelerating; wrist follows forearm
  3 release  F8-F10   the ball leaves the fingertips (small gap, growing); the hand finishes and stops
  4 bounce   F11-F27  the open hand (release drawing) relaxes up to wait; the ball hits the floor once
  5 receive  F28-F31  the rising ball meets the open hand's pads; hand and ball travel up together
  6 turnover F32-F35  the hand closes over the ball (follow drawing); both slow to rest at the top

usage: python3 tools/qa/dribble_keys.py > /tmp/dribble_keys.js
"""
import math

N = 30
R = 19
SH = (22.63, 66.11)                  # right shoulder at drop 0 (joints() at rest)
UP, FO = 43.12, 24.21                # right upper arm, forearm (art units at length 1)
REST = {"follow": -169.03, "release": -138.65}
PADS = {"follow": (5.24, 25.31), "release": (27.02, -32.94)}   # avatarBack.js PADS
TOP, LOW, X0 = 133.0, 168.0, 37.0    # ball centre: at the hip (control/turnover), upper thigh (release/catch)
FLOORC = 258 - 2 - R                 # ball centre at floor contact (237)
PUSH, HIT, CATCH = 8, 15, 22         # release (first free frame), floor contact, catch (first contact)
# phases (frames): push F0-F7 on the pads (ball leaves at F8); fall F8-F15; rise F15-F22; receive and
# turnover F22-F30 (slowing to rest at the top: the next push starts from rest, no duplicate frame)


def rot(v, d):
    r = math.radians(d); return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))
def off(ha, hp):                     # wrist -> ball centre for a drawing at hand angle ha
    return rot(rot(PADS[hp], -REST[hp]), ha)
def ang(dx, dy):                     # rig angle convention: dirOf(a) = (-sin a, cos a)
    return math.degrees(math.atan2(-dx, dy))
def dirOf(a):
    r = math.radians(a); return (-math.sin(r), math.cos(r))
def lerp(a, b, k): return a + (b - a) * k
def ease(k): return k * k * (3 - 2 * k)
def track(f, pts):                   # piecewise eased value from [(frame, value)]
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f0 <= f <= f1: return lerp(v0, v1, ease((f - f0) / (f1 - f0)) if f1 > f0 else 1)
    return pts[-1][1]


# ---- ball (centre y): accelerate from rest on the pads, free fall, rebound, slow to rest on the pads ----
A = 2 * (LOW - TOP) / PUSH ** 2; vr = A * PUSH
g = 2 * (FLOORC - LOW - vr * (HIT - PUSH)) / (HIT - PUSH) ** 2
tu, ty = CATCH - HIT, N - CATCH
vc = (FLOORC - TOP - g * tu ** 2 / 2) / (tu + ty / 2)      # speed up at the catch
v = vc + g * tu; dcl = vc / ty; yc = TOP + vc * ty / 2
def ball_y(f):
    if f <= PUSH: return TOP + A * f * f / 2
    if f <= HIT: t = f - PUSH; return LOW + vr * t + g * t * t / 2
    if f <= CATCH: t = f - HIT; return FLOORC - v * t + g * t * t / 2
    return TOP + dcl / 2 * (N - f) ** 2
def ball_x(f):
    return X0 + 1.0 * math.sin(math.pi * min(f, CATCH) / CATCH)

# ---- body, upper arm, hand angle, drawing ----
drop = lambda f: track(f, [(0, 0), (7, 1.2), (10, 1.6), (HIT, 1.2), (CATCH, 0.5), (N, 0)])
ua = lambda f: track(f, [(0, -28), (7, -20), (10, -19.5), (17, -21), (CATCH, -21.5), (N, -28)])
ul = lambda f: track(f, [(0, .85), (7, .95), (10, .95), (CATCH, .94), (N, .85)])
# how far the hand has opened (0 = the contact hand's pads on the ball's top, 1 = only the fingertips):
# tied to the ball's travel, so the wrist keeps moving down through the push (the ball rolls off the
# opening fingers) and keeps rising through the receive (the hand closes as it rides the ball up)
def opened(f):
    if f < PUSH: return (ball_y(f) - TOP) / (ball_y(PUSH - 1) - TOP)
    if f >= CATCH: return (ball_y(f) - TOP) / (ball_y(CATCH) - TOP)
    return 1.0
def hand(f):
    """(drawing, hand angle): the contact hand while nearly closed, else the open hand (fanned wide
    over the ball when it first opens and when it wraps on the receive; fingers down at the release)."""
    if opened(f) < 0.1: return "follow", (lerp(180, 183, f / 2) if f < PUSH else lerp(176, 180, (f - 28) / 2))
    return "release", track(f, [(3, -30), (PUSH - 1, -8), (PUSH + 2, -13), (16, -4), (CATCH, -6), (27, -30)])
best = (0, 0)
contact = lambda f: f < PUSH or f >= CATCH
def offset(f):
    hp, ha = hand(f); k = opened(f)
    a = off(ha if hp == "follow" else (183 if f < PUSH else 176), "follow"); b = off(ha if hp == "release" else -30, "release")
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))
wr = {}
for f in range(N + 1):
    if contact(f):
        o = offset(f); wr[f] = (ball_x(f) - o[0], ball_y(f) - o[1])
# free frames: the hand finishes the push and stops (F8-F10), rises a touch to wait over the catch, waits
w7, wc = wr[PUSH - 1], wr[CATCH]
d7 = (w7[0] - wr[PUSH - 2][0], w7[1] - wr[PUSH - 2][1])          # the hand's speed as the ball leaves
stop = (w7[0] + d7[0] * 1.2, w7[1] + d7[1] * 1.2)
for f in range(PUSH, CATCH):
    if f <= PUSH + 2:
        k = (f - PUSH + 1) / 3; k = 1 - (1 - k) ** 2
        wr[f] = (lerp(w7[0], stop[0], k), lerp(w7[1], stop[1], k))
    elif f <= 18:
        k = ease((f - PUSH - 2) / (18 - PUSH - 2)); wr[f] = (lerp(stop[0], wc[0], k), lerp(stop[1], wc[1], k))
    else:                            # waits still above the rising ball
        wr[f] = wc

keys = []
for f in range(N + 1):
    d = drop(f); sh = (SH[0], SH[1] + d)
    u, l = ua(f), ul(f); du = dirOf(u); el = (sh[0] + du[0] * UP * l, sh[1] + du[1] * UP * l)
    w = wr[f]; fa = ang(w[0] - el[0], w[1] - el[1]); fl = math.dist(w, el) / FO
    hp, ha = hand(f); h = ha - fa
    by = ball_y(f) if not contact(f) else None
    keys.append(dict(f=f, drop=d, u=u, l=l, fa=fa, fl=fl, h=h, hp=hp, ball=(ball_x(f), ball_y(f)), hold=0,
                     snap=(f > 0 and hand(f)[0] != hand(f - 1)[0])))

print(f"// generated by tools/qa/dribble_keys.py: release v {vr:.2f}/frame, floor at F{HIT}, rebound {v:.2f}, catch y {yc:.1f} at {vc:.2f}/frame")
print(f"export const DRIBBLE_T = F({N}), DRIBBLE_HIT = F({HIT});")
print("export const DRIBBLE = [")
GUIDE = {0: "guide(11, 1, 9, 1, \"rest\", 0, 1)", 10: "guide(12, 1, 10, 1, \"rest\", 0, 1)", 21: "guide(13, 1, 12, 1, \"rest\", 0, 1)", N: "guide(11, 1, 9, 1, \"rest\", 0, 1)"}
for k in keys:
    extra = f", armL: {GUIDE[k['f']]}" if k["f"] in GUIDE else ""
    base = ", squash: 1, heel: 0, stance: -8" if k["f"] in (0, N) else ""
    hl = ""
    pose = f"{{ drop: {k['drop']:.2f}{base}{extra}, armR: arm({k['u']:.2f}, {k['l']:.3f}, {k['fa']:.2f}, {k['fl']:.3f}, {k['h']:.2f}, \"{k['hp']}\") }}"
    snap = ", snap: 1" if k["snap"] else ""
    print(f"  {{ t: F({k['f']}), pose: {pose}, hold: {k['hold']}, ball: [{k['ball'][0]:.2f}, {k['ball'][1]:.2f}]{snap} }},")
print("];")
print(f"// SHOT F0 must match: {keys[0]}")
import sys
print(f"fl range {min(k['fl'] for k in keys):.2f}-{max(k['fl'] for k in keys):.2f}, swap mismatch {best[0]:.2f}", file=sys.stderr)
