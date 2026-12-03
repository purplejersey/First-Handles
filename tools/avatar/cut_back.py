"""Cut the BACK-VIEW illustration (art/source/back/rig_v2.png) into puppet pieces
for the shot game (Dec 3). Same approach as cut.py (front): colour classes +
bone projections + polygons, pieces overlap at every seam and caps sit under
the joints. See docs/BACK_VIEW.md and docs/LAYER_BOUNDS.md (back view).

Usage: python3 tools/avatar/cut_back.py <src> <out_dir> [--seg seg.png]
L / R = screen side (from behind, L is his left hand; R is his shooting hand).
"""
import json, math, sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SRC, OUT = sys.argv[1], sys.argv[2]
SEG = sys.argv[sys.argv.index("--seg") + 1] if "--seg" in sys.argv else None
os.makedirs(OUT, exist_ok=True)

img = np.array(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W, _ = img.shape
R, G, B = img[..., 0], img[..., 1], img[..., 2]
mn, mx = img.min(axis=2), img.max(axis=2)
BG = np.median(img[60:120, 5:120].reshape(-1, 3), axis=0)

# ---------- joints (source px), refined from the outline ----------
J = {
    "neck": (538, 322),
    "shL": (380, 432), "elL": (270, 690), "wrL": (222, 838),
    "shR": (668, 432), "elR": (772, 690), "wrR": (822, 838),
    "pelvis": (522, 905),
    "hipL": (440, 905), "knL": (350, 1245), "anL": (326, 1495),
    "hipR": (606, 905), "knR": (694, 1245), "anR": (727, 1495),
}

# ---------- figure mask with soft edges, grey un-mixed from the edge ----------
d = np.abs(img - BG).sum(-1)
fig = d > 38
fig = ndi.binary_opening(fig, iterations=1)
lab, n = ndi.label(fig); sizes = ndi.sum(fig, lab, range(1, n + 1))
fig = np.isin(lab, [i + 1 for i, sz in enumerate(sizes) if sz > 3000])   # body + both feet (the socks' grey shading splits them off)
fig = ndi.binary_fill_holes(fig)
# the white socks are shaded close to the grey background: close the outline around
# the lower legs (the socks have a painted edge line) and fill, so they come out solid
legs_zone = np.zeros_like(fig); legs_zone[1350:, :] = True
fig = fig | (ndi.binary_fill_holes(ndi.binary_closing(fig & legs_zone, iterations=8)) & legs_zone)
# socks are tubes: bright parts of the white sock get cut off from the body by grey
# shading lines (and dropped as small specks), so each sock's outline is built from
# the calf's edges just above it to the shoe collar's edges just below, row by row
SOCK_TOP, SOCK_BOT = 1372, 1505
faint = d > 12                      # the sock's own pixels and its painted edge, vs the flat grey (212)
for x0, x1 in ((200, 470), (600, 870)):
    xs = np.where(fig[SOCK_TOP, x0:x1])[0]; tl, tr = x0 + xs.min(), x0 + xs.max()
    for y in range(SOCK_TOP, SOCK_BOT + 1):
        lo, hi = tl - 18, tr + 18           # a sock stays near the calf's width
        row = np.where(faint[y, lo:hi])[0]
        if row.size < 10: continue
        fig[y, lo + row.min(): lo + row.max() + 1] = True
# soft edges: a 4-px band (hair spikes and laces have long soft fringes). Each edge pixel is
# a mix of the nearest solid inside colour F and the flat grey BG: coverage = projection of
# (p - BG) onto (F - BG). Pale fringes (mostly grey) fade out instead of glowing, and the
# edge takes F's colour so no grey or white halo is left on a dark court.
edge = fig & ~ndi.binary_erosion(fig, iterations=4)
# pale spike tips (painted halo, mostly grey) can run ~10 px deep: un-mix those too
mx = img.max(-1); mn = img.min(-1)
pale = (mn > 150) & (mx - mn < 70)
deep = fig & ~ndi.binary_erosion(fig, iterations=11)
yy0 = np.arange(img.shape[0])[:, None]
HAIR_Y = 170                       # top of the head, above the ears
edge = edge | (deep & (yy0 < HAIR_Y))         # hair rim only: white socks, nails and laces are real white
hairdeep = deep & (yy0 < HAIR_Y)
inner = ndi.binary_erosion(fig, iterations=5)
_, (iy0, ix0) = ndi.distance_transform_edt(~inner, return_indices=True)
F = img[iy0, ix0]
inner12 = ndi.binary_erosion(fig, iterations=12)
_, (jy, jx) = ndi.distance_transform_edt(~inner12, return_indices=True)
Fh = img[jy, jx]
Fh = np.dstack([ndi.gaussian_filter(Fh[..., c], 3) for c in range(3)])   # soften the copy rays
F[hairdeep] = Fh[hairdeep]   # deep pale tips take the hair colour further in
v = F - BG; w = img - BG
cov = (w * v).sum(-1) / np.maximum((v * v).sum(-1), 1.0)
alpha = fig.astype(np.float32)
alpha[edge] = np.clip(cov[edge], 0, 1)
# far from F's colour line (a real painted detail, not a mix) keeps full coverage
off = np.linalg.norm(w - cov[..., None] * v, axis=-1)
alpha[edge & (off > 60) & ~hairdeep] = 1.0   # hair tips are painted half-grey: never forced solid
alpha[edge] = np.where(alpha[edge] < 0.12, 0, alpha[edge])
rgb = img.copy()
band = fig & ~inner
mix = np.clip(alpha, 0, 1)[..., None]
rgb[band] = (img[band] * 0.35 + F[band] * 0.65)
rgb[edge] = np.where(mix[edge] < 0.85, F[edge], rgb[edge])
rgb[hairdeep] = img[hairdeep] * 0.45 + F[hairdeep] * 0.55   # pale tips read as hair, not halo

FLOOR_PX = int(np.where(fig.any(1))[0].max())
CX = J["pelvis"][0]
S = 0.155                           # rig units per source px: head width matches the front puppet
def rig(p): return ((p[0] - CX) * S, 258 + (p[1] - FLOOR_PX) * S)

# ---------- colour classes ----------
purple = (B > G + 25) & (R < B + 60) & (G < 110) & fig
lime = (G > 170) & (R > 130) & (B < 140) & (G > B + 60) & fig
cloth = purple | lime
sock = (mn > 185) & ((mx - mn) < 40) & fig
hairc = (R > 140) & (G < 130) & (B < 80) & (R - B > 100) & fig
cloth_near = ndi.binary_dilation(cloth, iterations=2)
skin = fig & ~cloth_near & ~sock & ~hairc

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def poly(pts):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255); return np.array(m) > 0
def proj(a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    return (xx - ax) * ux + (yy - ay) * uy, np.abs(-(xx - ax) * uy + (yy - ay) * ux), L
def component(mask, pt):
    lab, _ = ndi.label(mask); k = lab[pt[1], pt[0]]; assert k, f"no component at {pt}"; return lab == k

# ---------- regions ----------
rows_cloth = cloth.any(1)
collar_y = int(np.where(cloth[:, 500:580].any(1))[0].min())            # top of the collar at the centre
# jersey vs shorts: the hem is where the jersey's lime side stripes end and the shorts begin;
# find the waistband row: the narrowest cloth row between y 780 and 900 near the centre is unreliable,
# so use the purple's lowest row in the jersey's central column above the shorts' waistband shadow
shorts_top = 840
head_reg = fig & (yy < collar_y + 6) & ~cloth
torso_reg = cloth & (yy < shorts_top) & (xx > 330) & (xx < 750)
shorts_reg = cloth & (yy >= shorts_top - 30) & (yy < 1110)
shoe_top = 1478
feet_reg = fig & (yy >= shoe_top) & ~sock | (fig & (yy >= shoe_top + 60))
leg_reg = fig & (yy > 1040) & (yy < shoe_top + 30) & ~cloth
# arms: the skin to the side of the jersey, connected from the shoulder down to the hand
side = fig & ~cloth & (yy > collar_y) & (yy < 1010) & ~head_reg
armL = component(side, J["elL"]); armR = component(side, J["elR"])


def ramp(t, t0, t1): return np.clip((t - t0) / (t1 - t0), 0, 1)
def seg_angle(a, b): return math.degrees(math.atan2(-(b[0] - a[0]), b[1] - a[1]))
def fill_hidden(vis, extend):
    """Paint the hidden extension (under another piece) from the nearest solid piece pixel."""
    src = vis & ndi.binary_erosion(vis, iterations=3)
    if src.sum() < 50: src = vis
    _, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
    out = rgb.copy(); m = extend & ~vis; out[m] = rgb[iy[m], ix[m]]; return out
pieces, FILL = {}, {}
def save(name, colors, a, pivot, rest=0.0, recolor=False, fill=None):
    a = np.clip(a, 0, 1)
    ys, xs = np.where(a > 0.01)
    x0, x1, y0, y1 = max(xs.min() - 2, 0), xs.max() + 3, max(ys.min() - 2, 0), ys.max() + 3
    rgba = np.dstack([colors, a[..., None] * 255])[y0:y1, x0:x1].astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(f"{OUT}/{name}.webp", "WEBP", quality=90, method=6)
    if recolor:
        jw = (purple & (a > 0)).astype(np.float32); tw = (lime & (a > 0)).astype(np.float32)
        jw = ndi.gaussian_filter(jw, 0.8); tw = ndi.gaussian_filter(tw, 0.8)
        m = np.dstack([jw * a * 255, tw * a * 255, np.zeros_like(a), a * 255])[y0:y1, x0:x1].astype(np.uint8)
        Image.fromarray(m, "RGBA").save(f"{OUT}/{name}_mask.webp", "WEBP", lossless=True)
    if fill is not None: FILL[name] = (fill & (a > 0.05))[y0:y1, x0:x1]
    pieces[name] = {"w": round((x1 - x0) * S, 3), "h": round((y1 - y0) * S, 3),
                    "x": round((x0 - pivot[0]) * S, 3), "y": round((y0 - pivot[1]) * S, 3), "rest": round(rest, 2)}

# ---------- head (+ neck reaching under the collar) ----------
head_vis = head_reg
neck_cols = np.where(head_vis[collar_y - 4, 380:700])[0] + 380
neck_ext = np.zeros_like(head_vis)
for x in neck_cols:
    neck_ext[collar_y - 6: collar_y + 70, x] = True
neck_ext &= ~head_vis
cols = fill_hidden(head_vis, neck_ext)
# soften the hidden neck's sides only: blur it together with the head so the seam row stays solid
a_head = np.maximum(alpha * head_vis, neck_ext * ndi.gaussian_filter((neck_ext | head_vis).astype(np.float32), 1.2).clip(0, 1))
save("head", cols, a_head, J["neck"], fill=neck_ext)

# ---------- torso (jersey back, collar to hem) ----------
torso_vis = component(ndi.binary_closing(cloth & (yy < 860), iterations=2) & fig, (538, 500))
# the jersey's hem: below the jersey the shorts' waistband sits in shadow; cut the jersey at its own hem
hem = np.zeros(W, int)
for x in range(W):
    col = np.where(torso_vis[:, x])[0]
    hem[x] = col.max() if col.size else 0
save("torso", rgb, alpha * torso_vis, J["pelvis"], recolor=True)

# ---------- shorts waist (hips): under the jersey, down to the crotch ----------
shorts_vis = cloth & fig & ~torso_vis & (yy > 760) & (yy < 1120)
crotch_y = 985
hips_vis = shorts_vis & (yy < crotch_y)
hips_ext = poly([(360, 780), (716, 780), (720, crotch_y), (356, crotch_y)]) & torso_vis   # the waistband under the jersey
cols = fill_hidden(hips_vis, hips_ext)
save("hips", cols, alpha * hips_vis + hips_ext * (1 - alpha * hips_vis), J["pelvis"], recolor=True, fill=hips_ext)

# ---------- legs: thigh (shorts leg + thigh to the knee), shin (knee to ankle + sock), foot (shoe) ----------
KNEE_TUCK = 8
for sd in ("L", "R"):
    hip, kn, an = J["hip" + sd], J["kn" + sd], J["an" + sd]
    t, off, Lt = proj(hip, kn)
    ts, offs, Ls = proj(kn, an)
    leg_side = (xx < CX) if sd == "L" else (xx >= CX)
    legfig = fig & leg_side & (yy > crotch_y - 140)
    th = legfig & (((shorts_vis) & (yy >= crotch_y - 140)) | ((~cloth) & (ts < 18) & (yy > 1000))) & (yy < shoe_top)
    th &= ~(hips_vis & (yy < crotch_y - 40))
    edge_in = ndi.distance_transform_edt(legfig)
    th &= ~((edge_in < KNEE_TUCK * ramp(ts, 2, 10)) & (ts > 0))
    top_ext = legfig & poly([(hip[0] - 120, crotch_y - 150), (hip[0] + 120, crotch_y - 150), (hip[0] + 120, crotch_y), (hip[0] - 120, crotch_y)]) & hips_vis
    cols = fill_hidden(th, top_ext)
    a_th = np.maximum(alpha * th, top_ext * 1.0)
    save("thigh" + sd, cols, a_th, hip, seg_angle(hip, kn), recolor=True, fill=top_ext)
    sh = legfig & ~cloth & (ts > -30) & (yy < shoe_top + 70)
    a_sh = alpha * sh * ramp(ts, -30, -4)
    save("shin" + sd, rgb, a_sh, kn, seg_angle(kn, an))
    ft = fig & leg_side & (yy >= shoe_top) & ~(sock & (yy < shoe_top + 40))
    ft = component(ft, (an[0], int(FLOOR_PX - 40)))
    save("foot" + sd, rgb, alpha * ft, an, 0.0, recolor=True)

# ---------- arms: upper (shoulder to elbow), fore (elbow to wrist), hand ----------
for sd, arm in (("L", armL), ("R", armR)):
    shp, el, wr = J["sh" + sd], J["el" + sd], J["wr" + sd]
    tu, ou, Lu = proj(shp, el); tf, of, Lf = proj(el, wr)
    up = arm & (tu < Lu + 16)
    # top of the arm runs up under the jersey's armhole strap: hidden extension
    up_ext = poly([(shp[0] - 60, shp[1] - 70), (shp[0] + 60, shp[1] - 70), (shp[0] + 60, shp[1] + 40), (shp[0] - 60, shp[1] + 40)]) & torso_vis
    up_ext &= ndi.binary_dilation(arm, iterations=30)
    cols = fill_hidden(up, up_ext)
    save("upper" + sd, cols, np.maximum(alpha * up, up_ext * 1.0), shp, seg_angle(shp, el), fill=up_ext)
    fo = arm & (tf > -22) & (tf < Lf + 2)
    save("fore" + sd, rgb, alpha * fo * ramp(tf, -22, 2), el, seg_angle(el, wr))
    hd = arm & (tf > Lf - 14)
    save("hand" + sd, rgb, alpha * hd * ramp(tf, Lf - 14, Lf - 6), wr, seg_angle(el, wr))

body = {k: [round(v, 3) for v in rig(p)] for k, p in J.items()}
with open(f"{OUT}/rig_back.json", "w") as f:
    json.dump({"scale": S, "floor_px": FLOOR_PX, "cx": CX, "pieces": pieces, "body": body}, f, indent=1)
np.savez_compressed(f"{OUT}/fill_back.npz", **FILL)
print(json.dumps({k: pieces[k] for k in list(pieces)[:3]}, indent=0)[:400])
