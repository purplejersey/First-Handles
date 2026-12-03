"""Layer bounds (Dec 2, Jon: "it's essentially layers... create bounds for the
limbs and attire... so we limit the overlapping"). The map lives in
docs/LAYER_BOUNDS.md; RULES below is the same map in code.

How it works: one render where every top-level layer is a flat colour shows
which layer owns each pixel on screen. Each rule names a layer and a seam (a
joint pivot plus the direction "past" it); any pixel the layer still owns past
the seam (by more than the margin, within a radius of the joint) is out of
bounds: it should be covered by the layer that takes over there.

Used by feel.py (check "bounds") and by itself:
  python3 tools/qa/bounds.py <drill> [--png layers.png]   (app served on :8765)
"""
import asyncio, io, sys, json, colorsys
import numpy as np
from PIL import Image, ImageDraw

CLIP = {"x": 300, "y": 20, "width": 600, "height": 810}   # room above the head (a bigger head must not grow out of view)
DPR = 2

# (name, layer, seam at pivot of, direction "past" the seam, limit units, radius units)
# The direction points toward where the layer must NOT show; "reach" = how far past
# the seam the layer still shows on screen. Limits = the furthest any approved
# drill reaches (Dec 2, all 8 drills) + 0.5 units, so today's drills pass and the
# first new move or attire that pushes a layer further fails. See docs/LAYER_BOUNDS.md.
RULES = [
    ("knee: thigh (shorts leg) stays inside the shin",  "thigh{S}", "shin{S}", ("hip{S}", "shin{S}"),   4.2, 14),
    ("ankle: shin (sock) stays inside the shoe",        "shin{S}",  "foot{S}", ("shin{S}", "foot{S}"),  4.3, 12),
    ("hip: thigh top stays under the shorts (outside)", "thigh{S}", "hip{S}",  ("shin{S}", "hip{S}"),  -2.0, 14),
    ("elbow: upper arm stays inside the forearm",       "upper{S}", "fore{S}", ("upper{S}", "fore{S}"), 3.0, 10),
    ("wrist: forearm ends inside the hand",             "fore{S}",  "hand{S}", ("fore{S}", "hand{S}"),  0.9, 8),
    ("armpit: armhole stays inside the jersey",         "pit{S}",   "upper{S}", "out",                  0.6, 12),
    ("neck: neck stays inside the collar",              "head",     "neckline", "down",                -8.5, 14),
    ("waist: shorts top stays under the jersey",        "hips",     "waistline", "up",                  0.3, 40),
]
# the shoulder (arm top vs the jersey strap) has its own check: feel.shoulder_drop

JS_OWNERS = r"""
(names) => {
  const rig = document.querySelector('.anim__rig');
  const svg = rig.ownerSVGElement;
  let defs = svg.querySelector('defs#bounds-defs');
  if (!defs) { defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs'); defs.id = 'bounds-defs'; svg.prepend(defs); }
  defs.innerHTML = names.map((n, i) => `<filter id="own-${n}" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB">
      <feFlood flood-color="${window.__ownColors[i]}"/><feComposite in2="SourceAlpha" operator="in"/>
      <feComponentTransfer><feFuncA type="discrete" tableValues="0 1"/></feComponentTransfer></filter>`).join('');
  const top = [...rig.querySelectorAll('[data-j]')].filter(e => !e.parentElement.closest('[data-j]'));
  top.forEach(e => { e.dataset.oldFilter = e.getAttribute('filter') || ''; e.setAttribute('filter', `url(#own-${e.dataset.j})`); });
  const ball = document.querySelector('.anim__ball'); if (ball) ball.style.visibility = 'hidden';
  document.querySelectorAll('.anim__shadow, [data-shadow]').forEach(e => e.style.visibility = 'hidden');
}
"""
JS_RESTORE = r"""
() => {
  document.querySelectorAll('.anim__rig [data-j]').forEach(e => { if ('oldFilter' in e.dataset) { e.dataset.oldFilter ? e.setAttribute('filter', e.dataset.oldFilter) : e.removeAttribute('filter'); delete e.dataset.oldFilter; } });
  const ball = document.querySelector('.anim__ball'); if (ball) ball.style.visibility = '';
  document.querySelectorAll('.anim__shadow, [data-shadow]').forEach(e => e.style.visibility = '');
}
"""
JS_PIVOTS = r"""
() => {
  const out = {}; const rig = document.querySelector('.anim__rig');
  const rm = rig.getScreenCTM(); out.__rig = [rm.e, rm.f, Math.hypot(rm.a, rm.b)];   // the unit size comes from the rig, never from a layer
  rig.querySelectorAll("[data-j]").forEach(e => { const m = e.getScreenCTM ? e.getScreenCTM() : null; if (m) out[e.dataset.j] = [m.e, m.f, Math.hypot(m.a, m.b)]; });
  return out;
}
"""

def palette(names):
    cols = []
    for i, n in enumerate(names):
        h = (i * 0.61803) % 1
        r, g, b = colorsys.hsv_to_rgb(h, 0.85, 0.95 if i % 2 else 0.7)
        cols.append("#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)))
    return cols

async def owners(pg):
    names = await pg.evaluate("[...document.querySelectorAll('.anim__rig [data-j]')].filter(e => !e.parentElement.closest('[data-j]')).map(e => e.dataset.j)")
    cols = palette(names)
    await pg.evaluate("(c) => { window.__ownColors = c; }", cols)
    await pg.evaluate(JS_OWNERS, names)
    await pg.evaluate("setBg('000000')")
    im = np.array(Image.open(io.BytesIO(await pg.screenshot(clip=CLIP))).convert("RGB")).astype(int)
    await pg.evaluate(JS_RESTORE)
    own = np.full(im.shape[:2], -1, int)
    rgb = np.array([[int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)] for c in cols])
    d = np.abs(im[:, :, None, :] - rgb[None, None, :, :]).sum(-1)
    best = d.argmin(-1); ok = d.min(-1) <= 6
    own[ok] = best[ok]
    return names, cols, own, im

def pivot_px(P, k):
    if k not in P: return None
    return np.array([(P[k][0] - CLIP["x"]) * DPR, (P[k][1] - CLIP["y"]) * DPR])

async def measure(pg, phases, two=None, debug=None):
    """Worst out-of-bounds pixels per rule over the phases. Returns dict and per-rule worst frame info."""
    worst = {}
    for ph in phases:
        await pg.evaluate(f"renderAt({ph}, 0)")
        P = await pg.evaluate(JS_PIVOTS)
        names, cols, own, _ = await owners(pg)
        scale = P["__rig"][2] * DPR      # 2x px per rig unit
        H, W = own.shape
        yy, xx = np.mgrid[:H, :W]
        # derived lines
        sh = [pivot_px(P, "upperL"), pivot_px(P, "upperR")]
        hp = [pivot_px(P, "thighL"), pivot_px(P, "thighR")]
        for name, layer, at, direc, limit, radius in RULES:
            margin = limit
            for S in ("L", "R"):
                lay = layer.format(S=S)
                if lay not in names or ("{S}" not in layer and S == "R"): continue
                idx = names.index(lay)
                if at == "neckline":
                    if sh[0] is None or sh[1] is None: continue
                    c = (sh[0] + sh[1]) / 2; t = sh[1] - sh[0]; t = t / np.linalg.norm(t); n = np.array([-t[1], t[0]])
                    if n[1] < 0: n = -n                   # pointing down
                elif at == "waistline":
                    if hp[0] is None or hp[1] is None or sh[0] is None: continue
                    c = (hp[0] + hp[1]) / 2; up = (sh[0] + sh[1]) / 2 - c
                    c = c + up * 0.30                     # jersey hem sits about 30% of the way up from the hips
                    n = up / np.linalg.norm(up)
                else:
                    c = pivot_px(P, at.format(S=S).replace("hip", "thigh"))
                    if c is None: continue
                    if direc == "out":
                        mid = (sh[0] + sh[1]) / 2 if sh[0] is not None and sh[1] is not None else c
                        n = np.array([np.sign(c[0] - mid[0]) or 1.0, 0.0])
                    else:
                        a = pivot_px(P, direc[0].format(S=S).replace("hip", "thigh")); b = pivot_px(P, direc[1].format(S=S).replace("hip", "thigh"))
                        if a is None or b is None or np.linalg.norm(b - a) < 1e-6: continue
                        n = (b - a) / np.linalg.norm(b - a)
                past = ((xx - c[0]) * n[0] + (yy - c[1]) * n[1]) / scale      # units past the seam
                near = (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= (radius * scale) ** 2
                if name.startswith("hip"):
                    mid = (hp[0] + hp[1]) / 2
                    outward = np.sign(c[0] - mid[0]) or 1.0
                    near &= (xx - c[0]) * outward > 0          # outer side only: the inner crotch corners are normal
                mine = (own == idx) & near
                reach = float(past[mine].max()) if mine.any() else -99.0
                bad = mine & (past > margin)
                if debug is not None and abs(ph - debug["phase"]) < 1e-6:
                    debug.setdefault("marks", []).append((name, S, bad, c, n))
                    debug["own"] = own; debug["names"] = names; debug["cols"] = cols
                cnt = int(bad.sum()); depth = float(past[bad].max() - margin) if cnt else 0.0
                key = name if "{S}" not in layer else name
                w = worst.get(key, {"px": 0, "depth": 0.0, "reach": -99.0, "at": 0.0, "side": ""})
                if reach > w["reach"]: w.update(reach=round(reach, 2), reach_at=round(ph, 3), reach_side=S)
                if cnt > w["px"]: w.update(px=cnt, depth=round(depth, 2), at=round(ph, 3), side=S if "{S}" in layer else "")
                worst[key] = w
    return worst

# ---------- head slot (Dec 2, Jon: "the head will change given our future
# installments of features such as a generated image to illustration") ----------
# The head is a swappable slot. Any head (painted today, generated later) must
# meet this contract; the body's bounds don't depend on today's head.
HEAD_SLOT = {
    "neck_tuck_min": 2.0,      # units the neck reaches under the collar's top edge, at its shallowest
    "collar_gap_max": 20,      # 2x px of background between the neck and the collar opening (today 1-8: soft edges)
    "scale_range": (0.9, 1.1),     # head height (hair to neck base under the collar) relative to today's head
}
HEAD_SCALE_REF = 61.2          # today's head height in rig units (hair top to neck base; measured Dec 2, same on every drill)

async def _alpha(pg, parts):
    import feel
    await feel.show_only(pg, parts)
    return await feel.alpha_frame(pg, CLIP)

async def head_slot(pg, phases):
    """Neck tuck under the collar, gaps between the neck and the collar opening,
    and head scale against the torso, worst over the phases."""
    import feel
    worst = {"neck_tuck": 99.0, "collar_gap": 0, "scale": None}
    for ph in phases:
        await pg.evaluate(f"renderAt({ph}, 0)")
        P = await pg.evaluate(JS_PIVOTS)
        scale = P["__rig"][2] * DPR
        H = await _alpha(pg, ["head", "hair"]) > 0.5
        T = await _alpha(pg, ["torso"]) > 0.5
        F = await _alpha(pg, ["head", "hair", "torso", "pitL", "pitR", "upperL", "upperR"]) > 0.5
        await feel.show_only(pg, None)
        hx = int((P["head"][0] - CLIP["x"]) * DPR)
        band = slice(max(hx - int(3 * scale), 0), hx + int(3 * scale))
        tcols = T[:, band]
        if not tcols.any(): continue
        collar_top = np.where(tcols.any(1))[0].min()
        hcols = H[:, band]
        neck_bottom = np.where(hcols.any(1))[0].max()
        worst["neck_tuck"] = min(worst["neck_tuck"], round(float((neck_bottom - collar_top) / scale), 2))
        # gap: background inside the collar opening, in the rows just above the collar's lowest point
        rows = slice(collar_top, collar_top + int(4 * scale))
        opening = np.zeros_like(F); 
        for y in range(rows.start, min(rows.stop, F.shape[0])):
            xs = np.where(T[y])[0]
            left, right = xs[xs < hx], xs[xs > hx]
            if len(left) and len(right): opening[y, left.max() + 1: right.min()] = True
        gap = int((opening & ~F).sum())
        worst["collar_gap"] = max(worst["collar_gap"], gap)
        # head height in rig units (the rig unit never changes with pose; the torso squashes on
        # leans and the shins tilt, so neither is a steady yardstick)
        hy = np.where(H.any(1))[0]
        worst["scale"] = round(float((hy.max() - hy.min()) / scale), 2)
    return worst

def head_verdict(w):
    ok_tuck = w["neck_tuck"] >= HEAD_SLOT["neck_tuck_min"]
    ok_gap = w["collar_gap"] <= HEAD_SLOT["collar_gap_max"]
    rel = (w["scale"] / HEAD_SCALE_REF) if (HEAD_SCALE_REF and w["scale"]) else 1.0
    ok_scale = HEAD_SLOT["scale_range"][0] <= rel <= HEAD_SLOT["scale_range"][1]
    w = {**w, "scale_vs_today": round(rel, 3)}
    return ("PASS" if ok_tuck and ok_gap and ok_scale else "FAIL"), w

def verdict_of(worst):
    lim = {r[0]: r[4] for r in RULES}
    bad = {k: v for k, v in worst.items() if v["reach"] > lim[k]}
    warn = {k: v for k, v in worst.items() if v["reach"] > lim[k] - 0.25}
    return ("FAIL" if bad else "WARN" if warn else "PASS"), {k: {"reach": v["reach"], "limit": lim[k], "at": v.get("reach_at"), "side": v.get("reach_side")} for k, v in worst.items()}

async def layers_picture(pg, ph, out):
    """The layer map as a picture: every layer a flat colour, with a legend."""
    await pg.evaluate(f"renderAt({ph}, 0)")
    names, cols, own, im = await owners(pg)
    img = Image.fromarray(np.where(own[..., None] >= 0, im, 24).astype("uint8"))
    lg = Image.new("RGB", (260, img.height), (24, 24, 24)); d = ImageDraw.Draw(lg)
    for i, (n, c) in enumerate(zip(names, cols)):
        d.rectangle([12, 14 + i * 26, 34, 34 + i * 26], fill=c); d.text((44, 16 + i * 26), f"{i + 1:2d}. {n}", fill="white")
    o = Image.new("RGB", (img.width + 260, img.height), (24, 24, 24)); o.paste(img, (0, 0)); o.paste(lg, (img.width, 0)); o.save(out)
    return names

async def main():
    from playwright.async_api import async_playwright
    drill = sys.argv[1]; png = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=DPR)
        await pg.goto(f"http://localhost:8765/tools/qa/harness.html?drill={drill}&hand=left"); await pg.wait_for_function("window.ready === true")
        if png: print("layers:", await layers_picture(pg, 0.3, png))
        dbg = {"phase": float(sys.argv[sys.argv.index("--debug") + 1])} if "--debug" in sys.argv else None
        res = await measure(pg, [i / 16 for i in range(16)] if dbg is None else [dbg["phase"]], debug=dbg)
        print(json.dumps(res, indent=1))
        if dbg and "own" in dbg:
            own, cols = dbg["own"], dbg["cols"]
            rgb = np.array([[int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)] for c in cols])
            img = np.where(own[..., None] >= 0, (rgb[np.clip(own, 0, None)] * 0.45).astype(int), 20)
            im = Image.fromarray(img.astype("uint8")); d = ImageDraw.Draw(im)
            for name, S, bad, c, n in dbg["marks"]:
                ys, xs = np.where(bad)
                for x, y in zip(xs, ys): im.putpixel((int(x), int(y)), (255, 255, 255))
                t = np.array([-n[1], n[0]]) * 40
                d.line([tuple(c - t), tuple(c + t)], fill=(255, 220, 0), width=2)
                d.line([tuple(c), tuple(c + n * 25)], fill=(255, 80, 80), width=2)
            im.save(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "/tmp/bounds_debug.png")
        await b.close()

if __name__ == "__main__":
    asyncio.run(main())
