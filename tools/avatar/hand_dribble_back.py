"""Derive the dribble hand (from behind) from the painted open hand (hand_release.webp).

Dec 3, Jon's dribble review: the wrist pinched and zigzagged because two hand paintings were hung
at the wrist far off their own painted forearm axis and swapped every bounce. The dribble now uses
ONE drawing, registered to the forearm exactly like the open hand (same canvas, same wrist point,
same painted forearm axis), so the wrist width can't change between views; the views (receive,
press over the crown, relaxed) are the same drawing turned a little and foreshortened along its
length by the rig (hl), with the far fingertips hidden by perspective.

"At the final sprite size, group the middle fingers into a soft contour, with a small thumb shape
to establish orientation": each finger (index, middle, ring, pinky) is rotated about its own base
knuckle until the four lie side by side along the middle finger's direction with a slight fan; the
thumb, palm and wrist edge are untouched; the gaps between fingers are closed with a soft edge.
The painted shading of each finger travels with it.

Output: assets/avatar/back/hand_dribble.webp and js/components/handsBackDerived.js (generated).
Usage:  python3 tools/avatar/hand_dribble_back.py
"""
import json, math, pathlib, re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "assets/avatar/back/hand_release.webp"
OUT = ROOT / "assets/avatar/back/hand_dribble.webp"
JS = ROOT / "js/components/handsBackDerived.js"
HB = ROOT / "js/components/handsBack.js"

# source px (190 x 221): base knuckle (at the webbing) and fingertip, read off a grid overlay
FINGERS = {                       # name: base, tip, target angle (deg, image coords: atan2(dy, dx))
    "pinky":  ((125, 135), (163, 136), -53),
    "ring":   ((123, 104), (183, 80), -57),
    "index":  ((72, 88), (93, 6), -64),
    "middle": ((103, 88), (139, 13), -61),
}
HALF_W = 13.5                     # finger half-width (px) for the segmentation

im = np.asarray(Image.open(SRC).convert("RGBA")).astype(np.float32)
H, W = im.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
alpha = im[..., 3] > 8

def seg_mask(base, tip):
    b, t = np.array(base, np.float32), np.array(tip, np.float32)
    d = t - b; L = np.linalg.norm(d); u = d / L
    px, py = xx - b[0], yy - b[1]
    s = px * u[0] + py * u[1]; n = -px * u[1] + py * u[0]
    return alpha & (s >= 0) & (s <= L + 6) & (np.abs(n) <= HALF_W), L

masks = {k: seg_mask(b, t) for k, (b, t, _) in FINGERS.items()}
claimed = np.zeros_like(alpha)
for k in ("middle", "index", "ring", "pinky"):           # an overlap goes to the finger listed first
    m, L = masks[k]; m &= ~claimed; claimed |= m; masks[k] = (m, L)
palm = alpha & ~claimed

out = np.zeros_like(im)
out[palm] = im[palm]

def place(k):
    (base, tip, target), (m, L) = FINGERS[k], masks[k]
    cur = math.degrees(math.atan2(tip[1] - base[1], tip[0] - base[0]))
    th = math.radians(target - cur)
    # inverse map: output pixel -> source pixel (rotate by -th about the base)
    cx, cy = base; dx, dy = xx - cx, yy - cy
    sx = cx + dx * math.cos(-th) - dy * math.sin(-th); sy = cy + dx * math.sin(-th) + dy * math.cos(-th)
    src = np.stack([sy, sx])
    sm = ndi.map_coordinates(m.astype(np.float32), src, order=1) > 0.5
    for c in range(4):
        ch = ndi.map_coordinates(im[..., c], src, order=1)
        out[..., c] = np.where(sm, ch, out[..., c])

for k in ("pinky", "ring", "index", "middle"):           # back to front: the middle finger on top
    place(k)

# soft contour: close the gaps left between grouped fingers and against the palm, and fill every
# enclosed or half-transparent pixel from its nearest fully painted neighbour (no new colour)
solid = out[..., 3] > 8
inside = ndi.binary_fill_holes(ndi.binary_closing(solid, structure=np.ones((3, 3)), iterations=4))
inside = ndi.binary_erosion(inside, iterations=1) | solid
opaque = out[..., 3] >= 235
fill = inside & ~opaque
if fill.any():
    idx = ndi.distance_transform_edt(~opaque, return_distances=False, return_indices=True)
    for c in range(3):
        out[..., c][fill] = out[..., c][idx[0][fill], idx[1][fill]]
    out[..., 3][fill] = 255
# keep the painted wrist fade exactly as it was (the bottom of the canvas is the forearm stub)
keep = yy > 150
out[keep] = im[keep]
al = ndi.gaussian_filter(out[..., 3], 0.7)
out[..., 3] = np.where(keep, im[..., 3], np.minimum(al, out[..., 3] + 40))
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT, lossless=True, quality=100)

# geometry: the open hand's registration (same canvas, wrist point and painted forearm axis);
# len = wrist to the grouped fingertips; pads = the middle fingers' pads, where the ball's crown
# touches (art units relative to the wrist, like HANDS_BACK ball points)
hb = json.loads(re.search(r"export const HANDS_BACK = (\{.*\});", HB.read_text(), re.S).group(1))
rel = hb["release"]
k = rel["w"] / W                                          # art units per source px
def art(px, py): return [round(rel["x"] + px * k, 3), round(rel["y"] + py * k, 3)]
ys, xs = np.nonzero(out[..., 3] > 128)
wrist_px = (-rel["x"] / k, -rel["y"] / k)
far = np.argmax(np.hypot(xs - wrist_px[0], ys - wrist_px[1]))
tip = art(xs[far], ys[far])
b, t, _ = FINGERS["middle"]; L = math.dist(b, t); th = math.radians(FINGERS["middle"][2])
pad_px = (b[0] + (L - 5) * math.cos(th), b[1] + (L - 5) * math.sin(th))
entry = {**{kk: rel[kk] for kk in ("side", "w", "h", "x", "y", "rest")}, "ball": None,
         "len": round(math.hypot(*tip), 2), "pads": art(*pad_px), "from": "release"}
JS.write_text("// Generated by tools/avatar/hand_dribble_back.py from hand_release.webp. Don't edit by hand.\n"
              "// Hands derived from the painted ones, registered exactly like their source (same canvas,\n"
              "// wrist point and painted forearm axis). pads: where the ball's crown touches (art units\n"
              "// relative to the wrist).\n"
              f"export const HANDS_BACK_DERIVED = {json.dumps({'dribble': entry}, indent=1)};\n")
print("wrote", OUT.relative_to(ROOT), JS.relative_to(ROOT), entry)
