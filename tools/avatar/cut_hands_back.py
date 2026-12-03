"""Cut the shot-game hands (from behind) from art/source/back/hands_v2.png.

Each hand is a swappable piece hung on the wrist, like the arm pieces from cut_back.py:
  set      his right hand under the ball at the set point      (panel 2)
  guide    his left hand on the side of the ball                (panel 3)
  release  his right fingertips pushing the ball off            (panel 4)
  follow   his right wrist flexed in the follow-through         (panel 5)
The painted ball is removed (the ball is code: any ball style); only skin is kept. Each hand
is scaled so its painted ball matches the game ball (BALL_R 19), and stores where that ball
sat relative to the wrist, so the ball (any style) lines up with the fingers.

Output: assets/avatar/back/hand_<name>.webp and js/components/handsBack.js (generated).
Usage:  python3 tools/avatar/cut_hands_back.py
"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "art/source/back/hands_v2.png"
OUT = ROOT / "assets/avatar/back"
JS = ROOT / "js/components/handsBack.js"
BALL_R = 19.0

# panel (1-6, 3 x 2 grid of 512 px), wrist point and elbow->wrist direction read off the panel
HANDS = {
    # circle = the painted ball (centre x, y, radius), measured off the panel like the joints
    "set":     {"panel": 2, "wrist": (185, 390), "dir": (0.49, -0.87), "side": "R", "circle": (258, 196, 142)},
    "guide":   {"panel": 3, "wrist": (125, 315), "dir": (0.60, -0.80), "side": "L", "circle": (285, 218, 136)},
    "release": {"panel": 4, "wrist": (205, 450), "dir": (0.66, -0.75), "side": "R", "circle": (271, 152, 131)},
    "follow":  {"panel": 5, "wrist": (215, 165), "dir": (0.19, -0.98), "side": "R", "handside": (22, 42)},
}
TAIL = (-14, -6)          # forearm kept behind the wrist, fading out (px along the forearm), as the rest hands

def seg_angle(dx, dy): return math.degrees(math.atan2(-dx, dy))
def ramp(t, a, b): return np.clip((t - a) / (b - a), 0, 1)

im = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
pw, ph = im.shape[1] // 3, im.shape[0] // 2
out, scales = {}, []
for name, h in HANDS.items():
    r, c = divmod(h["panel"] - 1, 3)
    p = im[r * ph:(r + 1) * ph, c * pw:(c + 1) * pw]
    R, G, B = p[..., 0], p[..., 1], p[..., 2]
    bg = np.median(p[60:120, 380:500].reshape(-1, 3), 0)
    d = np.abs(p - bg).sum(-1)
    fig = d > 40
    yy, xx = np.mgrid[:p.shape[0], :p.shape[1]]
    # the ball is a circle (measured): outside it everything is hand; inside it only the fingers'
    # lighter skin lying over the ball counts (shaded palm skin is as orange as the leather)
    ball = np.zeros_like(fig)
    if h.get("circle"):
        cx, cy, rad = h["circle"]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        ball = dist <= rad + 6
        rimzone = dist <= rad + 14
    else:
        rimzone = np.zeros_like(fig)
    leatherc = (G < 0.55 * R) | ((R < 100) & (G < 80))       # orange leather and its black seams
    skinc = (B > 0.28 * R) & (G > 0.5 * R) & (R > 130)       # fingers over the ball, shaded or lit (leather has almost no blue)
    skin = fig & (R > 110) & (R - B > 30) & ((~ball) | skinc) & ~(rimzone & leatherc)
    lab, k = ndi.label(skin)
    wx, wy = h["wrist"]
    skin = lab == lab[wy, wx]
    holes = ndi.binary_fill_holes(skin) & ~skin                 # fill only specks, never a gap between fingers
    hl, hk = ndi.label(holes)
    if hk: skin |= np.isin(hl, 1 + np.where(ndi.sum(holes, hl, range(1, hk + 1)) < 60)[0])
    ux, uy = h["dir"]; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
    t = (xx - wx) * ux + (yy - wy) * uy                                   # + = past the wrist (hand side)
    # soft edge: coverage from the distance to the grey (outer edge) and a plain 1 px soften where
    # a finger meets the removed ball (the game ball sits right behind it, so no halo is left)
    edge = skin & ~ndi.binary_erosion(skin, iterations=2)
    alpha = skin.astype(np.float32)
    outer = edge & ~ndi.binary_dilation(ball, iterations=3)
    alpha[outer] = np.clip((d[outer] - 18) / 80.0, 0, 1)
    tail = ramp(t, *TAIL)
    if h.get("handside"):                    # the follow-through hand droops back past the wrist line:
        o = (xx - wx) * (-uy) + (yy - wy) * ux   # keep everything beyond the forearm's side edge, softly
        # near the wrist, or well clear of the forearm (the drooping fingers), never down the forearm's edge
        tail = np.maximum(tail, ramp(o, *h["handside"]) * np.maximum(ramp(t, -70, -50), ramp(o, 40, 52)))
    alpha *= tail
    # edge colour from just inside (no grey or orange fringe)
    inner = ndi.binary_erosion(skin, iterations=3)
    _, (iy, ix) = ndi.distance_transform_edt(~inner, return_indices=True)
    rgb = p.copy(); band = skin & ~inner
    rgb[band] = p[band] * 0.25 + p[iy[band], ix[band]] * 0.75
    # scale from the painted ball (the follow-through has none: use the others' average)
    if h.get("circle"):
        cx, cy, rad = h["circle"]
        diam, bc = 2 * rad, (cx, cy)
        scale = 2 * BALL_R / diam; scales.append(scale)
    else:
        diam, bc, scale = None, None, None
    h.update(rgba=np.dstack([rgb, alpha * 255]), alpha=alpha, bc=bc, scale=scale)

# flick: the follow-through seen from behind. The wrist folds toward the hoop (into the screen), so
# only the back of the hand shows, foreshortened, with a short rounded knuckle edge; the fingers hang
# forward out of sight (the spread fingers stayed visible after the release, Dec 3). Cut from the
# release drawing: wrist to knuckles, thumb tucked, then drawn at 70% height (folded) and the knuckle
# edge shaded a touch darker. Finger and hand lengths are never stretched by the rig.
from PIL import ImageDraw as _D
rel = HANDS["release"]
# outline: sides tapering to the wrist, a smooth knuckle arc across the top (an ellipse arc through
# the four knuckles), no finger bases or thumb (the first cut kept stubs and a ragged top)
arc = [(232 + 62 * math.cos(math.radians(a)), 392 - 40 * math.sin(math.radians(a))) for a in range(180, -1, -10)]
poly = [(166, 476)] + [(170, 420)] + arc + [(294, 420), (276, 476)]
m = Image.new("L", (pw, ph), 0); _D.Draw(m).polygon(poly, fill=255)
m = np.asarray(m.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(1.2))).astype(np.float32) / 255
# the outline defines the shape: solid inside (gaps between finger bases inside it are painted from
# the neighbouring skin, smoothed), soft at the edge; only the wrist end keeps the forearm fade
skin_in = (rel["alpha"] > 0.6) & (m > 0.5)
_, (iy, ix) = ndi.distance_transform_edt(~skin_in, return_indices=True)
frgb = rel["rgba"][..., :3].copy()
gap = (m > 0.02) & ~skin_in
filled = frgb[iy, ix]
for c in range(3):
    sm = ndi.gaussian_filter(np.where(gap, filled[..., c], 0), 2.5) / (ndi.gaussian_filter(gap.astype(np.float32), 2.5) + 1e-6)
    frgb[..., c] = np.where(gap, sm, frgb[..., c])
_t = (xx - rel["wrist"][0]) * 0 if False else None
tail = np.clip(((np.mgrid[:ph, :pw][1] - rel["wrist"][0]) * rel["dir"][0] / math.hypot(*rel["dir"]) + (np.mgrid[:ph, :pw][0] - rel["wrist"][1]) * rel["dir"][1] / math.hypot(*rel["dir"]) + 14) / 8, 0, 1)
fa = m * tail
yy2, xx2 = np.mgrid[:ph, :pw]
inside = ndi.distance_transform_edt(m > 0.5)                             # a thin, slightly darker knuckle edge
knuckle = np.clip(1 - inside / 5.0, 0, 1) * (yy2 < 400)
frgb = frgb * (1 - 0.14 * knuckle[..., None])
FOLD = 0.70
wy0 = rel["wrist"][1]
src_y = wy0 + (yy2 - wy0) / FOLD                                         # squash toward the wrist
ok = (src_y >= 0) & (src_y < ph)
sy = np.clip(src_y.astype(int), 0, ph - 1)
fa2 = np.where(ok, fa[sy, xx2], 0); frgb2 = frgb[sy, xx2]
HANDS["flick"] = {"panel": 4, "wrist": rel["wrist"], "dir": rel["dir"], "side": "R", "rgba": np.dstack([frgb2, fa2 * 255]),
                  "alpha": fa2, "bc": None, "scale": rel["scale"]}

# fold1, fold2: in-betweens from the last fingertip contact (release) to the flick (Dec 3 review: the
# spread fingers became a blunt shape in one frame). The fingers fold forward toward the hoop, so from
# behind they shorten toward the knuckle line and slip behind the knuckles; the palm folds a little.
# Wrist fixed, nothing stretched: only the fingers foreshorten (fold1 to 55%, fold2 to 25%), and they
# draw together a touch as they curl.
def knuckle_y(x): return 392 - 40 * np.sqrt(np.clip(1 - ((x - 232) / 62) ** 2, 0, 1))
def fold_variant(fing, palm, pinch):
    rgba = rel["rgba"].astype(np.float32); al = rel["alpha"]
    ky = knuckle_y(xx2.astype(np.float32))
    # fingers: destination y above the knuckle line samples further out along the fingers; x pinches toward the middle
    # digits reaching out sideways past the knuckle arc (thumb, little finger) tuck in: shortened
    # toward the arc's ends by `pinch` (sampling outward only there, so nothing else stretches)
    xr, xl = 294.0, 170.0
    sx = np.where(xx2 > xr, xr + (xx2 - xr) / (1 - pinch), np.where(xx2 < xl, xl - (xl - xx2) / (1 - pinch), xx2.astype(np.float32)))
    sy = np.where(yy2 < ky, ky - (ky - yy2) / fing, yy2)
    # palm: squash toward the wrist (same as the flick's fold), applied after
    py = wy0 + (sy - wy0) / palm
    ok = (py >= 0) & (py < ph) & (sx >= 0) & (sx < pw)
    iy = np.clip(py.astype(int), 0, ph - 1); ix = np.clip(sx.astype(int), 0, pw - 1)
    a2 = np.where(ok, al[iy, ix], 0); c2 = rgba[iy, ix, :3]
    # the folded finger ends sit a shade darker (turning away from the light), like the flick's knuckles
    near = np.clip(1 - np.abs(yy2 - ky * 1.0) / 10, 0, 1) * (yy2 < ky + 4)
    c2 = c2 * (1 - 0.10 * (1 - fing) * near[..., None])
    return {"panel": 4, "wrist": rel["wrist"], "dir": rel["dir"], "side": "R", "rgba": np.dstack([c2, a2 * 255]), "alpha": a2, "bc": None, "scale": rel["scale"]}
HANDS["fold1"] = fold_variant(0.55, 0.92, 0.35)
HANDS["fold2"] = fold_variant(0.25, 0.80, 0.70)

avg = float(np.mean(scales))
for name, h in HANDS.items():
    s = h["scale"] or avg
    a = h["alpha"]; ys, xs = np.where(a > 0.01)
    x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    Image.fromarray(h["rgba"][y0:y1, x0:x1].astype(np.uint8), "RGBA").save(OUT / f"hand_{name}.webp", "WEBP", quality=90, method=6)
    wx, wy = h["wrist"]
    out[name] = {
        "side": h["side"], "w": round((x1 - x0) * s, 3), "h": round((y1 - y0) * s, 3),
        "x": round((x0 - wx) * s, 3), "y": round((y0 - wy) * s, 3), "rest": round(seg_angle(*h["dir"]), 2),
        "ball": [round((h["bc"][0] - wx) * s, 3), round((h["bc"][1] - wy) * s, 3)] if h["bc"] else None,
        # wrist to the drawing's far tip (fingertips; for the flick, the knuckle edge), art units
        "len": round(float(np.sqrt(((xs - wx) ** 2 + (ys - wy) ** 2)[a[ys, xs] > 0.5].max())) * s, 2),
    }
JS.write_text("""// Generated by tools/avatar/cut_hands_back.py from art/source/back/hands_v2.png. Don't edit by hand.
// Shot-game hands (from behind), hung on the wrist like the arm pieces: size (w, h), top-left (x, y)
// relative to the wrist, rest = the forearm's angle in the art. ball = where the painted ball's
// centre sat relative to the wrist (art frame), so any ball style lines up with the fingers.
export const HANDS_BACK = %s;
""" % json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
