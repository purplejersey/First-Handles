"""Generates shotMotion.js DRIBBLE and the start of SHOT (F0-F8 right arm, hidden-hand turns to F36)
from ball physics and the back rig's arm geometry. Prints JSON for tools/qa/dribble_install.py.

Dec 3, Jon's review of the six-pose loop (the wrist pinched and zigzagged every bounce):
  - ONE hand drawing (hand_dribble, derived from the painted open hand, same registration), hung
    within +-10 deg of its own painted forearm axis, so forearm, wrist and hand read as one limb.
    Views (receive, press over the crown, relaxed) = small turns plus foreshortening along the
    hand's length (hl); the wrist width can't change.
  - Reframed forward: the bounce lands ahead of the right foot and a touch outside it; at hip
    height the ball and the inside of the hand pass behind the right shorts seam (layer order is
    fixed: ball, arm, shorts).
  - Elbow close to the ribs with a soft bend; the elbow drives the reach.
  - Contact: the crown meets the middle fingers' pads from below at the upper thigh, hand and ball
    rise together to the hip, the push extends the elbow, the fingertips leave last, the ball
    accelerates away; in flight the hand relaxes near the thigh. The hand covers far less height
    than the ball.

Loop (60 fps, N frames, frame N = frame 0): F0 top of the contact (at the hip), F0-F6 push (last
contact F6), F7-F23 free (floor at HIT), F24 catch, F24-F30 rise together to the top.

usage: python3 tools/qa/dribble_keys.py > /tmp/dribble_keys.json && python3 tools/qa/dribble_install.py
"""
import json, math, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
N, PUSH_END, HIT, CATCH = 30, 6, 15, 24
R = 19
SH = (22.63, 66.11)                       # right shoulder at drop 0
UP, FO = 43.12, 24.21                     # right upper arm, forearm (art units at length 1)
derived = json.loads(re.search(r"HANDS_BACK_DERIVED = (\{.*\});", (ROOT / "js/components/handsBackDerived.js").read_text(), re.S).group(1))
HAND = derived["dribble"]; REST, PAD = HAND["rest"], HAND["pads"]
TOP, RELY, FLOOR_BOTTOM = 147.0, 165.0, 250.0  # ball centre at the hip / upper thigh; ball bottom at the bounce
FLOORC = FLOOR_BOTTOM - R                 # (sole line 258: 8 units up = ahead of the foot)
X_HIP, X_FLOOR = 30.5, 33.5               # partly behind the shorts seam at the hip; outside the ankle at the floor
OVERLAP = 0.8                             # pads sink this far into the crown on contact


def rot(v, d):
    r = math.radians(d); return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))
def pad_off(ha, hl):                      # wrist -> pads on screen (avatarBack handAnchor's transform)
    x0, y0 = rot(PAD, -REST); return rot((x0, y0 * hl), ha)
def ang(dx, dy): return math.degrees(math.atan2(-dx, dy))
def dirOf(a): r = math.radians(a); return (-math.sin(r), math.cos(r))
def lerp(a, b, k): return a + (b - a) * k
def ease(k): return k * k * (3 - 2 * k)
def track(f, pts):
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f0 <= f <= f1: return lerp(v0, v1, ease((f - f0) / (f1 - f0)) if f1 > f0 else 1)
    return pts[-1][1]

# ---- ball ----
A = 2 * (RELY - TOP) / PUSH_END ** 2; vr = A * PUSH_END            # from rest at the top, on the pads
tf = HIT - PUSH_END; g = 2 * (FLOORC - RELY - vr * tf) / tf ** 2
tu = CATCH - HIT; v0 = vr + g * tu                                 # symmetric rebound (catch at RELY, speed vr)
ty = N - CATCH; dcl = vr / ty
def ball_y(f):
    if f <= PUSH_END: return TOP + A * f * f / 2
    if f <= HIT: t = f - PUSH_END; return RELY + vr * t + g * t * t / 2
    if f <= CATCH: t = f - HIT; return FLOORC - v0 * t + g * t * t / 2
    return TOP + dcl / 2 * (N - f) ** 2
def ball_x(f):
    if PUSH_END < f < CATCH:                                       # out a touch toward the floor contact
        k = math.sin(math.pi * (f - PUSH_END) / (CATCH - PUSH_END)); return lerp(X_HIP, X_FLOOR, k)
    return X_HIP

# ---- body, upper arm, hand view ----
drop = lambda f: track(f, [(0, 0), (PUSH_END, 1.0), (10, 1.3), (HIT, 0.8), (CATCH, 0.3), (N, 0)])
ua = lambda f: track(f, [(0, -9), (PUSH_END, -7.5), (12, -8.5), (CATCH, -9.5), (N, -9)])     # elbow by the ribs
ul = lambda f: track(f, [(0, .86), (PUSH_END, .9), (12, .9), (CATCH, .88), (N, .86)])          # elbow a touch forward
# hand turn off the forearm (h) and its length on screen (hl): press over the crown at the top
# (foreshortened: the far fingertips hidden), extend through the push (fingertips leave last),
# relaxed in flight, ready to receive, receive (open), wrap over the crown rising to the top
VIEW_H = [(0, 8), (PUSH_END, -2), (10, -9), (17, -6), (21, 3), (CATCH, 4), (N, 8)]
VIEW_L = [(0, .5), (3, .64), (PUSH_END, 1.0), (10, .95), (17, .93), (21, 1.0), (CATCH, 1.0), (27, .72), (N, .5)]   # Dec 4: laid over the ball at the top (fingers away from the camera)
def track_lin(f, pts):
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f0 <= f <= f1: return lerp(v0, v1, (f - f0) / (f1 - f0) if f1 > f0 else 1)
    return pts[-1][1]
# the hand's length changes at an even rate through the push and the receive (an eased change bunched
# it into two frames: a shape pop, Dec 4)
h_at = lambda f: track(f, VIEW_H); hl_at = lambda f: track_lin(f, VIEW_L)
contact = lambda f: f <= PUSH_END or f >= CATCH


def solve_wrist(el, target_pad, h, hl):
    """Wrist such that the pads land on target_pad with the hand turned h off the forearm."""
    wr = (target_pad[0], target_pad[1] - 15)
    for _ in range(80):
        fa = ang(wr[0] - el[0], wr[1] - el[1]); o = pad_off(fa + h, hl)
        wr = (lerp(wr[0], target_pad[0] - o[0], .5), lerp(wr[1], target_pad[1] - o[1], .5))
    return wr


def elbow(f, sh_y=None, u=None, l=None):
    sh = (SH[0], (SH[1] + drop(f)) if sh_y is None else sh_y)
    u = ua(f) if u is None else u; l = ul(f) if l is None else l
    d = dirOf(u); return (sh[0] + d[0] * UP * l, sh[1] + d[1] * UP * l)


wr = {}
for f in range(N + 1):
    if contact(f):
        wr[f] = solve_wrist(elbow(f), (ball_x(f), ball_y(f) - R + OVERLAP), h_at(f), hl_at(f))
# Dec 3: where the forearm is nearly end-on (short on screen, the wrist almost over the elbow) its
# angle is ill-conditioned, and a hand turned relative to it twitched (F28: forearm 3 -> -11 -> 0 deg).
# So the hand gets an absolute, smooth angle: the forearm's smoothed trend plus the view turn; the
# wrist is solved from that, and the short forearm just follows.
cf = sorted(wr)
fa0 = {f: ang(wr[f][0] - elbow(f)[0], wr[f][1] - elbow(f)[1]) for f in cf}
seq = [f for f in list(range(CATCH, N)) + list(range(0, PUSH_END + 1))]         # the contact arc, in order
vals = [fa0[f] for f in seq]
med = [sorted(vals[max(0, i - 2):i + 3])[len(vals[max(0, i - 2):i + 3]) // 2] for i in range(len(vals))]
sm = [sum(med[max(0, i - 1):i + 2]) / len(med[max(0, i - 1):i + 2]) for i in range(len(med))]
FA_REF = dict(zip(seq, sm)); FA_REF[N] = FA_REF[0]
for f in cf:
    ha = FA_REF[f] + h_at(f); o = pad_off(ha, hl_at(f))
    wr[f] = (ball_x(f) - o[0], ball_y(f) - R + OVERLAP - o[1])
HA = {f: FA_REF[f] + h_at(f) for f in cf}
# Dec 4: one smooth hand-angle path around the whole loop (contact used an absolute angle, flight an
# angle relative to the forearm; they met with a kink at the release and the catch)
def free_ha(f):
    el = elbow(f); fa = ang(wr[f][0] - el[0], wr[f][1] - el[1]); return fa + h_at(f)
raw = [HA[f] if f in HA else None for f in range(N)]
# the free frames' wrists depend on the catch wrist; fill them first with the current solve
w6_, wc_ = wr[PUSH_END], wr[CATCH]
for f in range(N):
    if raw[f] is None:
        k = (f - PUSH_END) / (CATCH - PUSH_END); wr[f] = (lerp(w6_[0], wc_[0], k), lerp(w6_[1], wc_[1], k)); raw[f] = free_ha(f)
for _ in range(3):                                                    # circular smoothing
    raw = [(raw[(f - 2) % N] + 2 * raw[(f - 1) % N] + 3 * raw[f] + 2 * raw[(f + 1) % N] + raw[(f + 2) % N]) / 9 for f in range(N)]
HA_ALL = {f: raw[f % N] for f in range(N + 1)}
for f in cf:                                                          # contact wrists from the smoothed angle
    o = pad_off(HA_ALL[f], hl_at(f)); wr[f] = (ball_x(f) - o[0], ball_y(f) - R + OVERLAP - o[1])
HA = {f: HA_ALL[f] for f in cf}
# free: the hand finishes the push (decelerating), relaxes a touch lower by the thigh, comes back to
# the receiving spot (the catch wrist) and waits there for the rising ball
w6, wc = wr[PUSH_END], wr[CATCH]; d6 = (w6[0] - wr[PUSH_END - 1][0], w6[1] - wr[PUSH_END - 1][1])
relax = (w6[0] + d6[0] * 1.1 + 0.6, w6[1] + d6[1] * 1.1 + 1.0)
for f in range(PUSH_END + 1, CATCH):
    if f <= 10: k = (f - PUSH_END) / (10 - PUSH_END); k = 1 - (1 - k) ** 2; wr[f] = (lerp(w6[0], relax[0], k), lerp(w6[1], relax[1], k))
    elif f <= 20: k = ease((f - 10) / 10); wr[f] = (lerp(relax[0], wc[0], k), lerp(relax[1], wc[1], k))
    else: wr[f] = wc

def arm_of(el, sh, w, h, hl, hp="dribble"):
    u = ang(el[0] - sh[0], el[1] - sh[1]); l = math.dist(el, sh) / UP
    fa = ang(w[0] - el[0], w[1] - el[1]); fl = math.dist(w, el) / FO
    return dict(u=round(u, 2), l=round(l, 3), fa=round(fa, 2), fl=round(fl, 3), h=round(h, 2), hp=hp, hl=round(hl, 3))

keys = []
for f in range(N + 1):
    el = elbow(f); sh = (SH[0], SH[1] + drop(f))
    fa = ang(wr[f][0] - el[0], wr[f][1] - el[1])
    h = HA_ALL[f] - fa                                                # the hand's absolute, smooth angle
    keys.append(dict(f=f, drop=round(drop(f), 3), arm=arm_of(el, sh, wr[f], h, hl_at(f)), ball=[round(ball_x(f), 3), round(ball_y(f), 3)]))

# ---- the start of the jump shot: the hand rides the ball in to the gather (F2-F6), hides at F8 ----
SHOT_SH = {2: 67.71, 4: 71.57, 6: 76.42, 8: 80.98}                 # shoulder y (body channels unchanged)
B8 = (21.0, 136.0)
shot = {}
HA_TOP = HA[0]                                                    # the dribble top's hand angle, held while it rides in
def shot_ball(f):
    k = (1 - math.cos(math.pi * f / 8)) / 2; return (lerp(X_HIP, B8[0], k), lerp(TOP, B8[1], k))
for f in (2, 4, 6, 8):
    ball = shot_ball(f); u, l = lerp(-9, -12, f / 8), lerp(.86, .95, f / 8)
    el = elbow(0, SHOT_SH[f], u, l); sh = (SH[0], SHOT_SH[f])
    if f == 2:      # still pressing on the crown, the hand's angle held; the forearm keeps a smooth
                    # direction (between F0's and F4's) and only its length is solved, pads as close to the crown as it allows
        fa = lerp(keys[0]["arm"]["fa"], ang(lerp(elbow(0, SHOT_SH[4], -10.5, .905)[0], shot_ball(4)[0], .7) - elbow(0, SHOT_SH[4], -10.5, .905)[0],
                                            lerp(elbow(0, SHOT_SH[4], -10.5, .905)[1], shot_ball(4)[1], .7) - elbow(0, SHOT_SH[4], -10.5, .905)[1]), .5)
        d = dirOf(fa); o = pad_off(HA_TOP, .5); tgt = (ball[0] - o[0] - el[0], ball[1] - R + OVERLAP - o[1] - el[1])
        fl = max(0.12, (tgt[0] * d[0] + tgt[1] * d[1]) / FO); w = (el[0] + d[0] * FO * fl, el[1] + d[1] * FO * fl)
        pad = (w[0] + o[0], w[1] + o[1]); ball = (pad[0], pad[1] + R - OVERLAP) if math.dist(pad, (ball[0], ball[1] - R + OVERLAP)) < 3 else ball
        shot[f] = dict(arm=arm_of(el, sh, w, HA_TOP - fa, .5), ball=[round(ball[0], 3), round(ball[1], 3)])
        print(f"shot F2: pads {math.dist(pad, (shot_ball(2)[0], shot_ball(2)[1] - R + OVERLAP)):.1f} u from the crown (ball nudged onto them if < 3)", file=sys.stderr)
    else:           # the hand has slid over the crown to the front of the ball (hidden from behind); the
                    # forearm aims at the ball as it goes in behind the hip
        reach = {4: .4, 6: .58, 8: .7}[f]                             # the forearm lengthens in stages (no wrist jump)
        w = (lerp(el[0], ball[0], reach), lerp(el[1], ball[1], reach))
        fa = ang(w[0] - el[0], w[1] - el[1])
        shot[f] = dict(arm=arm_of(el, sh, w, 0, 1, "none"))
        if f < 8: shot[f]["ball"] = [round(ball[0], 3), round(ball[1], 3)]
    shot[f]["fa"] = fa
# hidden hand: its on-screen angle glides from the held angle to the set hand's 180 at F36 (no spin)
hidden_fa = {4: shot[4]["fa"], 6: shot[6]["fa"], 8: shot[8]["fa"], 16: 20, 20: 35, 26: 95, 32: 160}
hidden_h = {str(f): round(lerp(HA_TOP, 180, (f - 2) / 34) - fa, 2) for f, fa in hidden_fa.items()}
for f in (4, 6, 8): shot[f]["arm"]["h"] = hidden_h[str(f)]
for f in shot: shot[f].pop("fa")

fls = [k["arm"]["fl"] for k in keys]; hs = [k["arm"]["h"] for k in keys]
print(f"release {vr:.2f}/frame, g {g:.3f}, floor F{HIT}, forearm {min(fls):.2f}-{max(fls):.2f}, hand turn {min(hs):.0f}..{max(hs):.0f}", file=sys.stderr)
json.dump(dict(N=N, HIT=HIT, FLOOR=FLOOR_BOTTOM, keys=keys, shot={str(k): v for k, v in shot.items()}, hidden_h=hidden_h,
               note=f"generated by tools/qa/dribble_keys.py: one hand drawing (dribble) within 10 deg of the forearm; push F0-F{PUSH_END}, floor F{HIT}, catch F{CATCH}; release {vr:.2f}/frame"),
          sys.stdout, indent=1)
