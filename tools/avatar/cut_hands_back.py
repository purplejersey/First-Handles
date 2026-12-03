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
    }
JS.write_text("""// Generated by tools/avatar/cut_hands_back.py from art/source/back/hands_v2.png. Don't edit by hand.
// Shot-game hands (from behind), hung on the wrist like the arm pieces: size (w, h), top-left (x, y)
// relative to the wrist, rest = the forearm's angle in the art. ball = where the painted ball's
// centre sat relative to the wrist (art frame), so any ball style lines up with the fingers.
export const HANDS_BACK = %s;
""" % json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
