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
halo = deep & ((yy0 < HAIR_Y) | (pale & (yy0 < 300)))   # hair rim + pale halo on the ears; socks, nails, laces are real white
edge = edge | halo
hairdeep = halo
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
solid_h = hairdeep & (alpha >= 0.85)              # half-covered rim pixels keep the un-mixed colour
rgb[solid_h] = img[solid_h] * 0.45 + F[solid_h] * 0.55   # pale tips read as hair, not halo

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
    """Paint the hidden extension (under another piece) from the piece's own solid colour:
    sampled well inside (clear of the outline's dark shading), then smoothed into an even
    tone, so a turned limb never shows streaks where it comes out from under the jersey."""
    src = vis & ndi.binary_erosion(vis, iterations=7)
    if src.sum() < 50: src = vis & ndi.binary_erosion(vis, iterations=3)
    if src.sum() < 50: src = vis
    _, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
    out = rgb.copy(); m = extend & ~vis
    fillc = rgb[iy, ix]
    w = ndi.gaussian_filter(m.astype(np.float32), 5) + 1e-6
    for c in range(3):
        sm = ndi.gaussian_filter(np.where(m, fillc[..., c], 0).astype(np.float32), 5) / w
        out[..., c] = np.where(m, sm, out[..., c])
    return out

def shrink(ext, vis, px=2):
    """Pull a hidden extension's outer edge in, so it never reaches the soft outline of the
    piece that covers it (that edge showed as dark whiskers, Dec 3); keep the join with vis."""
    return ext & ndi.binary_erosion(ext | vis, iterations=px)

pieces, FILL = {}, {}
REFS = {}
def save(name, colors, a, pivot, rest=0.0, recolor=False, fill=None):
    a = np.clip(a, 0, 1)
    if name[:4] in ("uppe", "fore", "hand", "head"):   # head: collar pixels would peek out once the head is scaled
        # keep only the limb's solid body: thin strands (outline pixels of the jersey and shorts
        # stripes that touched the limb) would trail along when it moves (Dec 3)
        core = ndi.binary_opening(a > 0.3, iterations=3)
        lab, k = ndi.label(core)
        if k > 1:
            sizes = ndi.sum(core, lab, range(1, k + 1)); core = lab == (1 + int(np.argmax(sizes)))
        a = a * (ndi.binary_dilation(core, iterations=3) & (a > 0))
        # arms aren't recoloured: drop strap / shorts-stripe pixels they picked up (lime, its
        # olive shadow line, purple); the jersey and shorts pieces draw that trim themselves
        c = colors.astype(np.float32); r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
        trimc = ((g_ > r_ - 10) & (g_ > b_ + 50)) | ((np.minimum(r_, g_) > b_ + 30) & (np.abs(r_ - g_) < 30)) | ((b_ > g_ + 25) & (g_ < 110))
        # plus the strip that touched the jersey: the painting's contact shadow lives there and
        # stays on the limb when it turns (dark lines and whiskers, Dec 3)
        touch = ndi.binary_dilation(cloth, iterations=4)
        bad = (ndi.binary_dilation(trimc, iterations=1) | touch) & (a > 0)
        # repaint with the limb's own skin, sampled clear of the strip and smoothed (never cut
        # them out: a hole along the old strap line shows as a dark slit as the arm turns)
        good = (a > 0.5) & ~ndi.binary_dilation(bad, iterations=3)
        if good.sum() > 50:
            _, (iy, ix) = ndi.distance_transform_edt(~good, return_indices=True)
            fillc = colors[iy, ix].astype(np.float32)
            w = ndi.gaussian_filter(bad.astype(np.float32), 4) + 1e-6
            colors = colors.astype(np.float32).copy()
            for c in range(3):
                sm = ndi.gaussian_filter(np.where(bad, fillc[..., c], 0), 4) / w
                colors[..., c] = np.where(bad, sm, colors[..., c])
    ys, xs = np.where(a > 0.01)
    x0, x1, y0, y1 = max(xs.min() - 2, 0), xs.max() + 3, max(ys.min() - 2, 0), ys.max() + 3
    rgba = np.dstack([colors, a[..., None] * 255])[y0:y1, x0:x1].astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(f"{OUT}/{name}.webp", "WEBP", quality=90, method=6)
    if recolor:
        # masks reach the blended edge pixels (lime mixed with purple, or with the shadow line)
        # so no painted lime is left as a fringe; never onto skin or white sock/laces
        # judge the saved colours (edges were swapped for the inside colour), not the raw painting
        R, G, B = colors[..., 0].astype(np.float32), colors[..., 1].astype(np.float32), colors[..., 2].astype(np.float32)
        purple = (B > G + 25) & (R < B + 60) & (G < 110) & (a > 0)
        lime = (G > 170) & (R > 130) & (B < 140) & (G > B + 60) & (a > 0)
        skin = (G < 0.86 * R) & (R > B + 40) & (R > 140)     # lime-skin blends are as green as red: not skin
        light = (colors.min(-1) > 175) & (colors.max(-1) - colors.min(-1) < 40)
        keep = (a > 0) & ~skin & ~light
        jw = (ndi.binary_dilation(purple, iterations=2) & keep).astype(np.float32)
        tw = (ndi.binary_dilation(lime, iterations=2) & keep).astype(np.float32)
        olive = (np.minimum(R, G) > B + 30) & (np.abs(R - G) < 30) & keep   # the trim's dark shadow line
        tw[olive] = 1
        tw[lime] = 1; jw[lime] = 0; jw[purple] = 1; tw[purple] = 0
        both = (jw > 0) & (tw > 0)                      # an edge between the two: split by hue
        gl = np.clip((np.minimum(R, G) - B) / 40.0, 0, 1)   # trim (lime/olive) has blue well below red and green; purple the reverse
        tw[both] = gl[both]; jw[both] = 1 - gl[both]
        # soften, normalised by coverage so the silhouette edge keeps its full weight
        inside = (a > 0).astype(np.float32); cov = np.maximum(ndi.gaussian_filter(inside, 0.7), 1e-3)
        jw = ndi.gaussian_filter(jw, 0.7) / cov * inside; tw = ndi.gaussian_filter(tw, 0.7) / cov * inside
        jw, tw = np.clip(jw, 0, 1), np.clip(tw, 0, 1)
        m = np.dstack([jw * a * 255, tw * a * 255, np.zeros_like(a), a * 255])[y0:y1, x0:x1].astype(np.uint8)
        Image.fromarray(m, "RGBA").save(f"{OUT}/{name}_mask.webp", "WEBP", lossless=True)
        L = 0.2126 * colors[..., 0] + 0.7152 * colors[..., 1] + 0.0722 * colors[..., 2]
        REFS[name] = {k: round(float((L * w * a).sum() / max((w * a).sum(), 1e-6)), 2) for k, w in (("jersey", jw), ("trim", tw))}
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
neck_ext = shrink(neck_ext, head_vis)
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
hips_ext = shrink(hips_ext, hips_vis)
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
    top_ext = shrink(top_ext, th)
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
    yy1, xx1 = np.ogrid[:img.shape[0], :img.shape[1]]
    disc = lambda c, r: (xx1 - c[0]) ** 2 + (yy1 - c[1]) ** 2 <= r ** 2
    # elbow end: rounded to the arm's width at the joint (a straight cut showed on sharp bends)
    el_r = float(ndi.distance_transform_edt(arm)[el[1] - 12: el[1] + 13, el[0] - 12: el[0] + 13].max())
    up = arm & ((tu < Lu) | disc(el, el_r))
    # the top of the arm runs up under the strap as a ball joint: a disc the arm's width centred
    # on the shoulder, so it looks the same at any angle (a rectangle swung out under the
    # armpit as a flat block once the arm was raised, Dec 3)
    sh_r = float(ndi.distance_transform_edt(up)[int(shp[1] + 0.3 * (el[1] - shp[1])), :].max())
    ball = disc(shp, sh_r * 1.0)
    up_ext = ball & ~up
    # near the shoulder the painted edge is a cut line through skin (where the arm met the
    # jersey): smooth the outline there into one clean curve with the ball (ragged armpit, Dec 3)
    near = disc(shp, sh_r * 2.8)
    clean = ndi.gaussian_filter((up | ball).astype(np.float32), 2.5) > 0.5
    up_clean = (up & ~near) | (clean & near & (tu < Lu))
    up_ext = up_ext | (up_clean & ~up)
    up = up & up_clean
    # around the shoulder: only skin counts as arm art (the strap's dark outline came along
    # and showed as a seam line), and a strong cleanup drops the armpit fold of the torso side
    # (a ~20 px strand; the arm itself is ~80 px wide and survives, Dec 3)
    skin_px = (R > G + 12) & (R > 120)                 # shaded skin passes; the strap's olive outline (R ~ G) doesn't
    up_before = up.copy()
    up = (up & ~near) | (up & near & skin_px)
    core = ndi.binary_opening(up | up_ext, iterations=14)
    lab, k = ndi.label(core)
    if k > 1: core = lab == (1 + int(np.argmax(ndi.sum(core, lab, range(1, k + 1)))))
    keep = ndi.binary_dilation(core, iterations=1)        # whole arm: strands of the jersey's side edge ran its length (Dec 3)
    up &= keep; up_ext &= keep
    up_ext |= ball & near & ~up
    # the skin the cleanup dropped is the side of his body (armpit), seen between the arm and the
    # strap at rest: it becomes its own piece riding on the torso, under the arms (like the
    # front puppet's pit pieces), so the gap is filled whichever way the arm moves (Dec 3)
    pit = up_before & ~up & ~up_ext & near & (tu > 0.25 * Lu) & (R > G + 30) & (R > 150)   # real skin, below the joint only
    pit = ndi.binary_opening(pit, iterations=1)
    lab, k = ndi.label(pit)
    if k: pit = np.isin(lab, 1 + np.where(ndi.sum(pit, lab, range(1, k + 1)) > 40)[0])
    if pit.sum() > 40:
        save("pit" + sd, rgb, alpha * pit, J["pelvis"], 0.0)
    # the arm's inner edge stops exactly at the jersey's side in the painting, so any small move opened
    # a see-through sliver between them (back_check, Dec 3): continue its skin under the jersey
    cx_line = shp[0] + (el[0] - shp[0]) * (yy1 - shp[1]) / (el[1] - shp[1])        # the arm's centre line
    body_side = (xx1 > cx_line) if sd == "L" else (xx1 < cx_line)
    inner_ext = ndi.binary_dilation(up, iterations=16) & ~up & body_side & fig & (tu > 0.15 * Lu) & (tu < Lu + 10)
    # plus a narrow 6 px skin band even into the natural gap near the elbow: an arm swinging past the
    # body (elbows out as the ball rises) crosses near-contact for a few frames, and a hairline of
    # background there reads as a seam (back_check, Dec 3); at rest it's a sub-pixel thickening
    inner_ext |= ndi.binary_dilation(up, iterations=6) & ~up & body_side & (tu > 0.15 * Lu) & (tu < Lu + 10)
    up_ext = up_ext | inner_ext
    # what the jersey covers at rest never shows at rest: give it the smooth skin fill, which
    # also removes the seam line along the old strap edge (shows once the arm turns, Dec 3)
    under = up & ndi.binary_dilation(torso_vis, iterations=3)
    up_ext = up_ext | under; up = up & ~under
    # the painted dark outline along that inner edge ended up inside the extension, and the extension's
    # own outer edge was blocky: both show once the arm swings forward and that side faces out (a
    # chewed, speckled edge on the guide arm at release, Dec 3). The outline strip joins the smooth
    # fill, and the extension's edge is rounded off.
    inner = body_side & (tu > 0.15 * Lu) & (tu < Lu)
    rim = up & ~ndi.binary_erosion(up, iterations=3) & inner
    up_ext = up_ext | rim; up = up & ~rim
    sm = ndi.gaussian_filter(ndi.binary_opening(up | up_ext, iterations=2).astype(np.float32), 3) > 0.5
    up_ext = np.where(inner, sm & ~up, up_ext)
    cols = fill_hidden(up, up_ext)
    save("upper" + sd, cols, np.maximum(alpha * up, up_ext * 1.0), shp, seg_angle(shp, el), fill=up_ext)
    wr_r = float(ndi.distance_transform_edt(arm)[wr[1] - 10: wr[1] + 11, wr[0] - 10: wr[0] + 11].max())
    fo = arm & (tf > -14) & ((tf < Lf - 2) | disc(wr, wr_r))     # rounded wrist end (straight cut showed as the hand turns)
    save("fore" + sd, rgb, alpha * fo * ramp(tf, -14, 0), el, seg_angle(el, wr))
    hd = arm & (tf > Lf - 14)
    save("hand" + sd, rgb, alpha * hd * ramp(tf, Lf - 14, Lf - 6), wr, seg_angle(el, wr))

body = {k: [round(v, 3) for v in rig(p)] for k, p in J.items()}
with open(f"{OUT}/rig_back.json", "w") as f:
    json.dump({"scale": S, "floor_px": FLOOR_PX, "cx": CX, "pieces": pieces, "body": body}, f, indent=1)
np.savez_compressed(f"{OUT}/fill_back.npz", **FILL)

# ---------- back print zone: name across the shoulder blades, number below, between the trim ----------
def purple_span(y):
    xs = np.where(purple[y] & torso_vis[y])[0]
    return xs.min(), xs.max()
NAME_Y, NUM_Y = 452, 572                  # source rows: shoulder-blade line, mid back
nl, nr = purple_span(NAME_Y); ml, mr = purple_span(NUM_Y)
pc = J["pelvis"]
PRINT = {"name": {"x": round((nl + nr) / 2 * S - pc[0] * S, 3), "y": round((NAME_Y - pc[1]) * S, 3),
                  "maxWidth": round((nr - nl) * 0.72 * S, 3), "height": round(30 * S, 3)},
         "number": {"x": round((ml + mr) / 2 * S - pc[0] * S, 3), "y": round((NUM_Y - pc[1]) * S, 3),
                    "maxWidth": round((mr - ml) * 0.62 * S, 3), "height": round(150 * S, 3)}}

# joint discs: limb half-width and skin tone at each elbow, so a sharp bend never shows a
# chopped corner (same fix as the front puppet's elbow disc)
JOINTS = {}
for sd, arm in (("L", armL), ("R", armR)):
    el = J["el" + sd]
    dt = ndi.distance_transform_edt(arm)
    win = dt[el[1] - 12: el[1] + 13, el[0] - 12: el[0] + 13]
    half = float(win.max())
    yy0, xx0 = np.ogrid[:img.shape[0], :img.shape[1]]
    disc = ((xx0 - el[0]) ** 2 + (yy0 - el[1]) ** 2 <= (half * 0.6) ** 2) & arm
    c = np.median(img[disc], axis=0)
    JOINTS["el" + sd] = {"r": round(half * 0.9 * S, 3), "color": "#%02x%02x%02x" % tuple(int(v) for v in c)}

if "--js" in sys.argv:
    js = sys.argv[sys.argv.index("--js") + 1]
    lines = ["// Generated by tools/avatar/cut_back.py from art/source/back/rig_v2.png. Don't edit by hand:",
             "// re-run the script if the art changes. Same units and conventions as puppetRig.js:",
             "// each piece's size (w, h), top-left (x, y) relative to its pivot joint, and rest angle.",
             "", "export const PIECES_BACK = {"]
    lines += [f"  {k}: {{ w: {v['w']}, h: {v['h']}, x: {v['x']}, y: {v['y']}, rest: {v['rest']} }}," for k, v in pieces.items()]
    lines += ["};", "", "// Joints in the art (drill box units, floor at y 258).", "export const BACK_BODY = {"]
    lines += [f"  {k}: [{v[0]}, {v[1]}]," for k, v in body.items()]
    lines += ["};", "", "// Where the name and number print on the jersey back, relative to the pelvis (torso pivot).",
              f"export const BACK_PRINT = {json.dumps(PRINT)};", "",
              "// Elbow discs: limb half-width (r) and skin tone measured at each elbow in the art.",
              f"export const BACK_JOINTS = {json.dumps(JOINTS)};", "",
              "// Recolor: the art's own fabric tones (mean luminance) under each mask, per piece.",
              f"export const RECOLOR_REFS_BACK = {json.dumps(REFS)};", ""]
    open(js, "w").write("\n".join(lines))
print(json.dumps({k: pieces[k] for k in list(pieces)[:3]}, indent=0)[:400])
