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

Mirrored (Dec 4, Jon: "his hand is face thumb out ... exposing his palm"): the source is the back of
a right hand with the fingers UP (thumb on the left). Hung fingers-down it puts the thumb on the
outside, which reads as a palm turned to the camera. Seen from behind, a right hand palm-down on the
ball has its thumb on the INSIDE (toward his body), so the drawing is flipped left-right, with its
registration (canvas offset, forearm axis, ball points) mirrored to match.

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
HALF_W = {"index": 13.5, "middle": 13.5, "ring": 17, "pinky": 18}   # finger half-width (px) for the segmentation
# (ring and pinky wider: a narrower cut left their outer rims behind as a spike and a shelf on the
# outer edge, Dec 4)

im = np.asarray(Image.open(SRC).convert("RGBA")).astype(np.float32)
H, W = im.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
alpha = im[..., 3] > 8

def seg_mask(base, tip, hw):
    b, t = np.array(base, np.float32), np.array(tip, np.float32)
    d = t - b; L = np.linalg.norm(d); u = d / L
    px, py = xx - b[0], yy - b[1]
    s = px * u[0] + py * u[1]; n = -px * u[1] + py * u[0]
    return alpha & (s >= 0) & (s <= L + 8) & (np.abs(n) <= hw), L

masks = {k: seg_mask(b, t, HALF_W[k]) for k, (b, t, _) in FINGERS.items()}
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
# clean any hairline left on the outer edge: an opening there (thin bits under ~4 px go), nowhere else
a2 = out[..., 3] > 128
outer = (xx > 110) & (yy > 60)
opened = ndi.binary_opening(a2, structure=np.ones((3, 3)), iterations=2)
out[..., 3] = np.where(outer & a2 & ~opened, 0, out[..., 3])
# smooth the step left at the pinky's base (fill the small concave corner from the neighbouring paint)
a3 = out[..., 3] > 128
step = ndi.binary_closing(a3, structure=np.ones((5, 5)), iterations=2) & ~a3 & outer & (yy > 120)
if step.any():
    idx = ndi.distance_transform_edt(~a3, return_distances=False, return_indices=True)
    for c in range(3): out[..., c][step] = out[..., c][idx[0][step], idx[1][step]]
    out[..., 3][step] = 255
# keep the painted wrist fade exactly as it was (the bottom of the canvas is the forearm stub)
keep = np.hypot(xx - 55, yy - 178) < 32            # only the wrist itself (all of y > 150 brought back the old pinky's rim)
out[keep] = im[keep]
al = ndi.gaussian_filter(out[..., 3], 0.7)
out[..., 3] = np.where(keep, im[..., 3], np.minimum(al, out[..., 3] + 40))
THUMB_PX = (14, 78)                                       # the thumb's tip area, before the mirror
# the short strip of painted forearm kept below the wrist: mirrored, it sits on the other side of the
# forearm's axis and its corner poked past the forearm's edge (a spur at the outer wrist, Dec 4). Fade
# it out right at the wrist; the forearm piece and the wrist disc carry the join.
HB_REL = json.loads(re.search(r"export const HANDS_BACK = (\{.*\});", HB.read_text(), re.S).group(1))["release"]
kpx = HB_REL["w"] / W; wx, wy = -HB_REL["x"] / kpx, -HB_REL["y"] / kpx
dr = (-math.sin(math.radians(HB_REL["rest"])), math.cos(math.radians(HB_REL["rest"])))     # elbow -> wrist (image px, y down)
sw = (xx - wx) * dr[0] + (yy - wy) * dr[1]                                                  # > 0: hand side
out[..., 3] *= np.clip((sw + 4) / 5, 0, 1)
out = out[:, ::-1].copy()                                 # mirror: thumb on the inside when it points down
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT, lossless=True, quality=100)

# geometry: the open hand's registration (same canvas, wrist point and painted forearm axis);
# len = wrist to the grouped fingertips; pads = the middle fingers' pads, where the ball's crown
# touches (art units relative to the wrist, like HANDS_BACK ball points)
hb = json.loads(re.search(r"export const HANDS_BACK = (\{.*\});", HB.read_text(), re.S).group(1))
rel = hb["release"]
k = rel["w"] / W                                          # art units per source px
# mirrored registration: x -> -x about the wrist; the canvas spans -(x + w)..-x; forearm axis rest -> -rest
mx = -(rel["x"] + rel["w"])
def art(px, py): return [round(-(rel["x"] + px * k), 3), round(rel["y"] + py * k, 3)]   # (px, py) in the UNmirrored source
ys, xs = np.nonzero(out[..., 3] > 128); xs = (W - 1) - xs                              # back to source px for art()
wrist_px = (-rel["x"] / k, -rel["y"] / k)
far = np.argmax(np.hypot(xs - wrist_px[0], ys - wrist_px[1]))
tip = art(xs[far], ys[far])
b, t, _ = FINGERS["middle"]; L = math.dist(b, t); th = math.radians(FINGERS["middle"][2])
pad_px = (b[0] + (L - 5) * math.cos(th), b[1] + (L - 5) * math.sin(th))
entry = {"side": rel["side"], "w": rel["w"], "h": rel["h"], "x": round(mx, 3), "y": rel["y"], "rest": round(-rel["rest"], 2),
         "ball": None, "len": round(math.hypot(*tip), 2), "pads": art(*pad_px), "thumb": art(*THUMB_PX), "from": "release (mirrored)"}
JS.write_text("// Generated by tools/avatar/hand_dribble_back.py from hand_release.webp. Don't edit by hand.\n"
              "// Hands derived from the painted ones, registered exactly like their source (same canvas,\n"
              "// wrist point and painted forearm axis). pads: where the ball's crown touches (art units\n"
              "// relative to the wrist).\n"
              f"export const HANDS_BACK_DERIVED = {json.dumps({'dribble': entry}, indent=1)};\n")
print("wrote", OUT.relative_to(ROOT), JS.relative_to(ROOT), entry)
