"""Builds the drill background (assets/scene/court.webp) in true perspective,
at the player's scale, with a regulation hoop behind him (Dec 2).

Scene units are the drill's 400x300 box (the image is 4 px per unit).
World: x = feet to the side, z = feet from the camera, y = feet up.
The puppet stands on y = 0 at z = D_PLAYER with his shoes at screen y 258,
about 47 units per foot at his depth (measured from the puppet: stance and
height). Court lines use NBA sizes: 16 ft lane, free-throw line 15 ft from
the backboard, 6 ft free-throw circle, 4 ft restricted arc, 18 in rim at
10 ft, 72 x 42 in backboard.

Keeps the painted city + fence (art/source/scene_backdrop.png), set back
behind the baseline.

Run:  python3 tools/scene/court_scene.py [--out path.webp] [--hc 2.5] [--s 20]
"""
import argparse, asyncio, base64, math, pathlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
PX = 4                      # px per scene unit
W, H = 400, 300
FEET_Y = 258                # shoes (motions.js FLOOR)
UNITS_PER_FT = 47           # at the player's depth
D_PLAYER = 8.0              # camera to player, ft

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(ROOT / "assets/scene/court.webp"))
ap.add_argument("--hc", type=float, default=2.5, help="camera height, ft")
ap.add_argument("--s", type=float, default=20.0, help="player to rim centre, ft")
ap.add_argument("--fence", type=float, default=14.0, help="fence distance behind the baseline, ft")
ap.add_argument("--hx", type=float, default=0.0, help="court/hoop shift to screen right, ft (Jon: keep it centred behind him)")
ap.add_argument("--png", default="")
# shot game (Dec 3): camera behind the shooter, facing the hoop, from any spot around the arc
ap.add_argument("--ang", type=float, default=0.0, help="shooter's spot angle around the rim, deg (0 = straight on, + = his right)")
ap.add_argument("--d", type=float, default=8.0, help="camera to player, ft")
ap.add_argument("--f", type=float, default=0.0, help="focal length in units (0 = drill: 47 units/ft at 8 ft)")
ap.add_argument("--feet", type=float, default=258.0, help="screen y of the player's shoes")
ap.add_argument("--layer", default="all", choices=["all", "back", "front"],
                help="all = one image (drills); back = court without the hoop's front rim and front net; "
                     "front = only those, on transparent, drawn over the ball so a make drops into the hoop")
a = ap.parse_args()
D_PLAYER = a.d
FEET_Y = a.feet

F = a.f or UNITS_PER_FT * 8.0
HC = a.hc
YH = FEET_Y - F * HC / D_PLAYER          # horizon
Z_RIM = D_PLAYER + a.s                    # rim centre
Z_BOARD = Z_RIM + 1.25                    # board face (rim centre is 15 in out)
Z_BASE = Z_RIM + 5.25                     # baseline (rim centre 63 in from it)
Z_FT = Z_BOARD - 15                       # free-throw line
Z_POLE = Z_BASE + 1.5                     # park pole planted just behind the baseline
Z_FENCE = Z_BASE + a.fence

HX = a.hx
TH = -math.radians(a.ang)                 # + = right wing: from there the baseline and pole are on his right
def P(x, y, z):
    # the court turns about the rim (the camera orbits it), so the hoop stays straight ahead
    if TH:
        dz = z - Z_RIM
        x, z = x * math.cos(TH) - dz * math.sin(TH), Z_RIM + x * math.sin(TH) + dz * math.cos(TH)
    z = max(z, 0.3)                         # points behind the camera: far off screen anyway
    return (W / 2 + F * (x + HX) / z, YH + F * (HC - y) / z)

def pts(seq):
    return " ".join(f"{x * PX:.1f},{y * PX:.1f}" for x, y in seq)

def ground_band(x0, z0, x1, z1, w=0.1667, n=24):
    """A 2-inch court line from (x0,z0) to (x1,z1) on the floor, as a polygon."""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    left = [P(x0 + (x1 - x0) * t / n + nx, 0, z0 + (z1 - z0) * t / n + nz) for t in range(n + 1)]
    right = [P(x0 + (x1 - x0) * t / n - nx, 0, z0 + (z1 - z0) * t / n - nz) for t in range(n + 1)]
    return pts(left + right[::-1])

def ground_arc(cx, cz, r, a0, a1, w=0.1667, n=90, dash=None):
    """Arc on the floor (angles in degrees, 0 = +x, 90 = toward the camera)."""
    out = []
    segs = [(a0, a1)]
    if dash:
        on, off = dash
        segs, t = [], a0
        while t < a1:
            segs.append((t, min(a1, t + on))); t += on + off
    for s0, s1 in segs:
        m = max(4, int(n * (s1 - s0) / max(1e-6, a1 - a0)))
        ang = [math.radians(s0 + (s1 - s0) * i / m) for i in range(m + 1)]
        outer = [P(cx + (r + w / 2) * math.cos(t), 0, cz - (r + w / 2) * math.sin(t)) for t in ang]
        inner = [P(cx + (r - w / 2) * math.cos(t), 0, cz - (r - w / 2) * math.sin(t)) for t in ang]
        out.append(pts(outer + inner[::-1]))
    return out

def ring(cx, cy, cz, r, n=48, a0=0, a1=360):
    return [P(cx + r * math.cos(math.radians(t)), cy, cz - r * math.sin(math.radians(t)))
            for t in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]

# ---------- floor lines ----------
lines = []
lines.append(ground_band(-25, Z_BASE, 25, Z_BASE))                       # baseline
for sx in (-8, 8):
    lines.append(ground_band(sx, Z_FT, sx, Z_BASE))                      # lane sides
lines.append(ground_band(-8, Z_FT, 8, Z_FT))                             # free-throw line
lines += ground_arc(0, Z_FT, 6, 0, 180)                                  # FT circle, outside the lane: solid (toward camera = angle 90)
lines += ground_arc(0, Z_FT, 6, 180, 360, dash=(14, 10))                 # inside the lane: dashed
lines += ground_arc(0, Z_RIM, 4, 0, 180)                                 # restricted arc (opens toward the baseline)
for sx in (-4, 4):
    lines.append(ground_band(sx, Z_RIM, sx, Z_BOARD))
# 3-point line (mostly behind the camera / outside the frame; drawn for honesty)
y3 = math.sqrt(23.75 ** 2 - 22 ** 2)
lines += ground_arc(0, Z_RIM, 23.75, math.degrees(math.atan2(y3, 22)), 180 - math.degrees(math.atan2(y3, 22)), n=200)
for sx in (-22, 22):
    lines.append(ground_band(sx, Z_RIM - y3, sx, Z_BASE))
# lane marks (outside the lane): block 7 ft, then 11, 14, 17 ft from the baseline
for d in (7, 11, 14, 17):
    for sx in (-1, 1):
        lines.append(ground_band(sx * 8, Z_BASE - d, sx * 8.5, Z_BASE - d))

lane = pts([P(-8, 0, Z_FT), P(8, 0, Z_FT), P(8, 0, Z_BASE), P(-8, 0, Z_BASE)])
floor_far = YH + F * HC / Z_FENCE

# ---------- hoop ----------
board = pts([P(-3, 9.5, Z_BOARD), P(3, 9.5, Z_BOARD), P(3, 13, Z_BOARD), P(-3, 13, Z_BOARD)])
board_back = pts([P(-3, 9.5, Z_BOARD + .15), P(3, 9.5, Z_BOARD + .15), P(3, 13, Z_BOARD + .15), P(-3, 13, Z_BOARD + .15)])
square = pts([P(-1, 10, Z_BOARD - .01), P(1, 10, Z_BOARD - .01), P(1, 11.5, Z_BOARD - .01), P(-1, 11.5, Z_BOARD - .01)])
A0 = math.degrees(TH)                                  # near half of the rim = the half facing the camera after the turn
rim_back = ring(0, 10, Z_RIM, .75, 40, 180 + A0, 360 + A0)      # far half (z > rim centre)
rim_front = ring(0, 10, Z_RIM, .75, 40, 0 + A0, 180 + A0)       # near half
bracket = pts([P(-.35, 9.9, Z_BOARD), P(.35, 9.9, Z_BOARD), P(.2, 9.95, Z_RIM - .6), P(-.2, 9.95, Z_RIM - .6)])
# net: 12 strings top ring (r .75, 10 ft) -> bottom ring (r .45, 8.45 ft), diamond weave
NET_N, NET_ROWS = 12, 4
net_paths = []
def net_pt(i, row):
    t = row / NET_ROWS
    r = .75 + (.45 - .75) * t
    yy = 10 - 1.55 * t
    ang = math.radians(360 * (i + .5 * (row % 2)) / NET_N)
    return P(r * math.cos(ang), yy, Z_RIM - r * math.sin(ang))
def near_cam(i, row):
    """Is this net point on the camera's side of the rim (after the court's turn)?"""
    t = row / NET_ROWS; r = .75 + (.45 - .75) * t
    ang = math.radians(360 * (i + .5 * (row % 2)) / NET_N)
    x, dz = r * math.cos(ang), -r * math.sin(ang)
    return (x * math.sin(TH) + dz * math.cos(TH)) < 0
net_near = []
for i in range(NET_N):
    for row in range(NET_ROWS):
        a0 = net_pt(i, row); b0 = net_pt(i, row + 1); b1 = net_pt(i - 1 + (row % 2) * 2 if False else i + (1 if row % 2 else 0), row + 1)
        c = net_pt(i + (0 if row % 2 else -1), row + 1)
        d = net_pt(i + (1 if row % 2 else 0), row + 1)
        net_paths.append(f"M{a0[0]*PX:.1f},{a0[1]*PX:.1f}L{c[0]*PX:.1f},{c[1]*PX:.1f}")
        net_paths.append(f"M{a0[0]*PX:.1f},{a0[1]*PX:.1f}L{d[0]*PX:.1f},{d[1]*PX:.1f}")
        net_near += [near_cam(i, row)] * 2
net_bottom = ring(0, 8.45, Z_RIM, .45, 24)

# park pole: 6-in steel post to 8.5 ft, gooseneck arm curving up and forward to the board's back
pole_w = 1.35          # NYC park post: heavy steel (drawn a bit chunky so it reads on screen)
POLE_TOP = 9.4
def pole_quad(y0, y1, w, z):
    return pts([P(-w / 2, y0, z), P(w / 2, y0, z), P(w / 2, y1, z), P(-w / 2, y1, z)])
pole = pole_quad(0, POLE_TOP, pole_w, Z_POLE)
pad = pole_quad(0, 5.0, pole_w + .35, Z_POLE - .18)
pad_band = pole_quad(4.6, 4.85, pole_w + .37, Z_POLE - .19)
def bez(t, p0, p1, p2, p3):
    return tuple((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d for a, b, c, d in zip(p0, p1, p2, p3))
# straight heavy arm angled up from the post top to the board's back, plus a lower brace (NYC style)
arm_pts = [P(0, POLE_TOP - .3, Z_POLE), P(0, 11.2, Z_BOARD + .25)]
goose = [(arm_pts[0], F * .75 / Z_POLE), (arm_pts[1], F * .75 / Z_BOARD)]
cap = pts([P(-pole_w / 2 - .08, POLE_TOP, Z_POLE), P(pole_w / 2 + .08, POLE_TOP, Z_POLE), P(pole_w / 2 + .08, POLE_TOP + .25, Z_POLE), P(-pole_w / 2 - .08, POLE_TOP + .25, Z_POLE)])
collar = pts([P(-pole_w / 2 - .15, 0, Z_POLE - .1), P(pole_w / 2 + .15, 0, Z_POLE - .1), P(pole_w / 2 + .15, .6, Z_POLE - .1), P(-pole_w / 2 - .15, .6, Z_POLE - .1)])
brace0, brace1 = P(0, 7.4, Z_POLE), P(0, 10.0, Z_BOARD + .3)
# mounting bracket on the back of the board (seen through the glass)
bracket_frame = pts([P(-1.25, 10.35, Z_BOARD + .2), P(1.25, 10.35, Z_BOARD + .2), P(1.25, 12.1, Z_BOARD + .2), P(-1.25, 12.1, Z_BOARD + .2)])
base_c = P(0, 0, Z_POLE)
shadow_c = P(0, 0, Z_BOARD + .5)

# ---------- backdrop placement ----------
bd = (ROOT / "art/source/scene_backdrop.png").read_bytes()
bd_uri = "data:image/png;base64," + base64.b64encode(bd).decode()
BD_H = 736 / PX                    # backdrop height in units; its fence foot is at ~728 px
fence_foot = 728 / PX
bd_y = floor_far - fence_foot      # shift so the fence stands where the floor meets it

u = lambda v: f"{v * PX:.1f}"
NET_STYLE = f'stroke="#f6f4fa" stroke-opacity=".85" stroke-width="{u(.45)}" stroke-linecap="round"'
split = a.layer != "all"
net_far_svg = f'<g {NET_STYLE}>' + "".join(f'<path d="{d}"/>' for d, n in zip(net_paths, net_near) if not (split and n)) + "</g>"
front_svg = ((f'<g {NET_STYLE}>' + "".join(f'<path d="{d}"/>' for d, n in zip(net_paths, net_near) if n) + "</g>") if split else "") + \
    f'<polyline points="{pts(net_bottom)}" fill="none" stroke="#f6f4fa" stroke-opacity=".7" stroke-width="{u(.45)}"/>' + \
    f'<polyline points="{pts(rim_front)}" fill="none" stroke="#f0602a" stroke-width="{u(F*.1/Z_RIM)}" stroke-linecap="round"/>'
# far fence/city pans as the camera orbits the rim. Game views (--f) draw the painted backdrop
# 1.4x wide (anchored at the fence foot) so the pan never shows an edge or a mirrored seam.
PAN = -F * math.sin(TH) * (Z_FENCE - Z_RIM) / Z_FENCE
if a.f:
    BZ = 1.4
    PAN = max(-W * (BZ - 1) / 2 + 2, min(W * (BZ - 1) / 2 - 2, PAN))
    backdrop = (f'<image href="{bd_uri}" x="{u((W - BZ * W) / 2 + PAN)}" y="{u(floor_far - fence_foot * BZ)}" '
                f'width="{u(BZ * W)}" height="{u(BZ * BD_H)}" preserveAspectRatio="none"/>')
else:
    backdrop = f'<image href="{bd_uri}" x="0" y="{u(bd_y)}" width="{W*PX}" height="{u(BD_H)}" preserveAspectRatio="none"/>'
svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W*PX}" height="{H*PX}" viewBox="0 0 {W*PX} {H*PX}">
<defs>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .07 0"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <filter id="blotch" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".004 .012" numOctaves="3" seed="3"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .22 0"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <filter id="far" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.6"/></filter>
  <filter id="hoopdof" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.1"/></filter>
  <filter id="soft"><feGaussianBlur stdDeviation="18"/></filter>
  <linearGradient id="asphalt" x1="0" y1="{u(floor_far)}" x2="0" y2="{u(H)}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#2a2632"/><stop offset=".35" stop-color="#34303b"/><stop offset="1" stop-color="#2b2830"/>
  </linearGradient>
  <linearGradient id="paint" x1="0" y1="{u(YH + F*HC/Z_BASE)}" x2="0" y2="{u(YH + F*HC/Z_FT)}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#4a2232"/><stop offset="1" stop-color="#5c2a3c"/>
  </linearGradient>
  <radialGradient id="pool" cx="{u(W/2)}" cy="{u(FEET_Y+4)}" r="{u(190)}" gradientUnits="userSpaceOnUse" gradientTransform="translate({u(W/2)} {u(FEET_Y+4)}) scale(1 .42) translate({u(-W/2)} {u(-FEET_Y-4)})">
    <stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="vig" cx="50%" cy="46%" r="75%">
    <stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/>
  </radialGradient>
  <linearGradient id="haze" x1="0" y1="{u(floor_far)}" x2="0" y2="{u(floor_far + 30)}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#3a2a4a" stop-opacity=".75"/><stop offset="1" stop-color="#3a2a4a" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".30"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity=".22"/>
  </linearGradient>
  <linearGradient id="poleg" x1="0" x2="1" gradientUnits="objectBoundingBox">
    <stop offset="0" stop-color="#55556a"/><stop offset=".4" stop-color="#c3c3d0"/><stop offset=".6" stop-color="#9a9aab"/><stop offset="1" stop-color="#4c4c5e"/>
  </linearGradient>
</defs>
<rect width="100%" height="100%" fill="#1a1426"/>
{backdrop}
<!-- floor -->
<rect x="0" y="{u(floor_far)}" width="{W*PX}" height="{u(H - floor_far)}" fill="url(#asphalt)"/>
<rect x="0" y="{u(floor_far)}" width="{W*PX}" height="{u(H - floor_far)}" fill="#000" filter="url(#blotch)"/>
<polygon points="{lane}" fill="url(#paint)"/>
<g fill="#e9e6ef" fill-opacity=".78">{''.join(f'<polygon points="{p}"/>' for p in lines)}</g>
<rect x="0" y="{u(floor_far)}" width="{W*PX}" height="{u(H - floor_far)}" fill="#fff" filter="url(#grain)"/>
<rect x="0" y="{u(floor_far - 1)}" width="{W*PX}" height="{u(32)}" fill="url(#haze)"/>
<!-- hoop shadow on the floor -->
<ellipse cx="{u(shadow_c[0])}" cy="{u(shadow_c[1])}" rx="{u(F*3.4/Z_BOARD)}" ry="{u(F*HC*0.9/Z_BOARD**2*3)}" fill="#000" opacity=".35" filter="url(#soft)"/>
<!-- hoop (slightly soft: it's 20+ ft behind him) -->
<g filter="url(#hoopdof)">
  <ellipse cx="{u(base_c[0])}" cy="{u(base_c[1])}" rx="{u(F*.7/Z_POLE)}" ry="{u(F*HC*.5/Z_POLE**2*1.2)}" fill="#000" opacity=".5"/>
  <polygon points="{pole}" fill="url(#poleg)"/>
  {"".join(f'<line x1="{u(goose[i][0][0])}" y1="{u(goose[i][0][1])}" x2="{u(goose[i+1][0][0])}" y2="{u(goose[i+1][0][1])}" stroke="#a6a6b5" stroke-width="{u(goose[i][1])}" stroke-linecap="butt"/>' for i in range(len(goose)-1))}
  <line x1="{u(brace0[0])}" y1="{u(brace0[1])}" x2="{u(brace1[0])}" y2="{u(brace1[1])}" stroke="#8e8e9e" stroke-width="{u(F*.38/Z_POLE)}" stroke-linecap="round"/>
  <polygon points="{cap}" fill="#7d7d8e"/>
  <polygon points="{collar}" fill="#5a5a6b"/>
  <polygon points="{bracket_frame}" fill="none" stroke="#a9a9b8" stroke-width="{u(F*.16/Z_BOARD)}" stroke-linejoin="round"/>
  <polygon points="{board_back}" fill="#0e0d14" opacity=".35"/>
  <polygon points="{board}" fill="url(#glass)" stroke="#f4f2f8" stroke-opacity=".95" stroke-width="{u(F*.17/Z_BOARD)}" stroke-linejoin="round"/>
  <polygon points="{square}" fill="none" stroke="#f4f2f8" stroke-opacity=".95" stroke-width="{u(F*.13/Z_BOARD)}"/>
  <polyline points="{pts(rim_back)}" fill="none" stroke="#c94a1c" stroke-width="{u(F*.09/Z_RIM)}" stroke-linecap="round"/>
  <polygon points="{bracket}" fill="#b8441a"/>
  {net_far_svg}
  {front_svg if a.layer == "all" else ""}
</g>
<!-- light pool where he stands + vignette -->
<rect width="100%" height="100%" fill="url(#pool)"/>
<rect width="100%" height="100%" fill="url(#vig)"/>
</svg>"""

if a.layer == "front":
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*PX}" height="{H*PX}" viewBox="0 0 {W*PX} {H*PX}">'
           f'<defs><filter id="hoopdof" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.1"/></filter></defs>'
           f'<g filter="url(#hoopdof)">{front_svg}</g></svg>')

async def render():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": W * PX, "height": H * PX})
        await pg.set_content(f"<html><body style='margin:0;background:transparent'>{svg}</body></html>")
        await pg.wait_for_timeout(300)
        png = a.png or "/tmp/court_scene.png"
        await pg.screenshot(path=png, omit_background=(a.layer == "front"))
        await b.close()
    from PIL import Image
    im = Image.open(png)
    (im.convert("RGBA") if a.layer == "front" else im.convert("RGB")).save(a.out, "WEBP", quality=88 if a.layer != "front" else 92, method=6)
    print(f"horizon {YH:.1f}  baseline y {YH + F*HC/Z_BASE:.1f}  FT line y {YH + F*HC/Z_FT:.1f}  fence foot {floor_far:.1f}")
    print(f"rim y {P(0,10,Z_RIM)[1]:.1f}  board {P(0,13,Z_BOARD)[1]:.1f}..{P(0,9.5,Z_BOARD)[1]:.1f}  net bottom {P(0,8.45,Z_RIM)[1]:.1f}  -> {a.out}")

asyncio.run(render())
