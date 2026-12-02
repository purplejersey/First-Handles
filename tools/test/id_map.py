"""ID map (Dec 2): screenshots every screen and stamps numbered tags on its
parts, so Jon can point at things ("DRL-6 is too small").

IDs live in SCREENS below (and docs/UI_IDS.md). Keep IDs stable: add new
numbers at the end instead of renumbering.

Run (app served on :8765):  python3 tools/test/id_map.py [outdir]
"""
import asyncio, json, sys, os
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/id_map"
BASE = "http://localhost:8765/"
DONE = {**{f"1-{i}": {"count": 1, "stars": 3} for i in range(1, 7)}, "1b-1": {"count": 1, "stars": 2}, "1b-2": {"count": 1, "stars": 1},
        **{f"{l}-{i}": {"count": 1, "stars": 3} for l in "23" for i in range(1, 7)}}

def seed(comp, dev=False, title_seen=True):
    s = {"profile": {"name": "Jon Jr", "number": "23", "primary": "purple", "secondary": "gold"}, "completions": comp, "dev": dev}
    js = f"localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(s))});"
    if title_seen: js += "sessionStorage.setItem('firstHandles.titleSeen','1');"
    return js

# Each screen: code, name, list of (id number, name, selector or ("svg", x, y, w, h) in drill scene units)
SCREENS = {
    "TTL": ("Title screen", [(1, "Logo", ".title-screen .logo"), (2, "Tagline", ".title-screen__tag"), (3, "Tap to play", ".title-screen__tap")]),
    "HOM": ("Home", [(1, "Logo", ".home__brand"), (2, "Greeting", ".greeting"), (3, "Player card", ".player-card"),
                     (4, "Name + number plate", ".player-card__plate"), (5, "Stats (stars, steps, reps)", ".player-card__stats"),
                     (6, "Edit player button", ".btn-settings"), (7, "Play drills button", ".btn-cta"),
                     (8, "Music on/off (on every screen)", ".music-toggle")]),
    "PLR": ("Player editor", [(1, "Back", ".btn-back"), (2, "Card preview", ".setup-preview"), (3, "Name", ".field--grow"),
                              (4, "Jersey number", ".field--num"), (5, "Jersey colour", ".swatches >> nth=0"), (6, "Trim colour", ".swatches >> nth=1"),
                              (7, "Settings (music, developer mode)", ".panel--quiet"), (8, "Reset progress", ".btn-danger"), (9, "Save", ".setup-save")]),
    "TRN": ("Training (list of levels)", [(1, "Back", ".btn-back"), (2, "Screen title", ".topbar h1"), (3, "Total stars", ".star-chip"),
                                          (4, "Current level row", ".tile--current"), (5, "Level ball badge", ".tile--current .ball"),
                                          (6, "Progress bar", ".tile--current .tile__bar"), (7, "Continue", ".tile--current .tile__end"),
                                          (8, "Finished level row", ".tile--done >> nth=0"), (9, "Locked level row", ".tile--locked >> nth=0"),
                                          (10, "Court lines (background)", ("box", 0.06, 0.78, 0.88, 0.2))]),
    "LVL": ("Level page", [(1, "Back", ".btn-back"), (2, "Level ball badge", ".ball--head"), (3, "Level name", ".topbar--level h1"),
                           (4, "Level stars", ".star-chip"), (5, "Version tabs", ".version-tabs"), (6, "Version summary", ".version-sub"),
                           (7, "Finished step row", ".tile--done >> nth=0"), (8, "Change stars button", ".tile__edit >> nth=0"),
                           (9, "Next step row", ".tile--current"), (10, "Locked step row", ".tile--locked >> nth=0")]),
    "STR": ("Change stars (pop-up)", [(1, "Step label", ".sheet__kicker"), (2, "Heading", ".sheet .review__title"),
                                      (3, "Star choices", ".sheet .review__options"), (4, "Cancel", '[data-sheet="cancel"]'), (5, "Save", '[data-sheet="save"]')]),
    "DRL": ("Drill", [(1, "Back", ".btn-back"), (2, "Step + hand", ".topbar__kicker"), (3, "Move name", ".topbar--drill h1"),
                      (4, "Court (animation window)", ".anim"), (5, "Hand cue", ".court-hud > span"), (6, "Half-speed button", ".court-speed"),
                      (7, "Set length", ".practice-duration"), (8, "Start drill", '[data-act="start"]'), (9, "Dribble tips", ".practice-tips"),
                      (10, "Countdown ring + time left", ".timer"), (11, "Lost it", ".btn-lost"),
                      (12, "Player", ("svg", 150, 60, 100, 205)), (13, "Ball", ("ball",)), (14, "Hoop", ("svg", 165, 3, 70, 60)),
                      (15, "Floor + court lines", ("svg", 30, 190, 120, 40))]),
    "CEL": ("Step complete (celebration)", [(1, "Title", ".celebrate__title"), (2, "Art", ".celebrate__art")]),
    "DON": ("Nice work (rate your stars)", [(1, "Header", ".bcast"), (2, "Question", ".review__title"), (3, "Star choices", ".review__options"),
                                            (4, "Your best", ".review__best"), (5, "Next step / next level", ".actions .btn-huge"), (6, "Retry", ".actions .btn-quiet >> nth=0"),
                                            (7, "Back", ".actions .btn-quiet >> nth=1")]),
}

COLORS = ["#ff3b6b", "#18c0ff", "#ffd400", "#38e07b", "#ff8a1f", "#c77dff"]

async def boxes(pg, items):
    found = []
    for num, name, sel in items:
        if isinstance(sel, tuple) and sel[0] == "box":
            vw, vh = await pg.evaluate("[innerWidth, innerHeight]")
            found.append((num, name, (sel[1] * vw, sel[2] * vh, sel[3] * vw, sel[4] * vh))); continue
        if isinstance(sel, tuple) and sel[0] == "ball":
            r = await pg.evaluate("""() => { const i=document.querySelector('[data-ball-inner]'); if(!i) return null; const m=i.parentNode.getScreenCTM();
                const x=+i.getAttribute('x'), y=+i.getAttribute('y'), w=+i.getAttribute('width');
                const p=new DOMPoint(x,y).matrixTransform(m), q=new DOMPoint(x+w,y+w).matrixTransform(m); return [p.x,p.y,q.x-p.x,q.y-p.y]; }""")
            if r: found.append((num, name, tuple(r)))
            continue
        if isinstance(sel, tuple) and sel[0] == "svg":
            r = await pg.evaluate("""([x,y,w,h]) => { const s=document.querySelector('.anim__svg'); if(!s) return null; const m=s.getScreenCTM();
                const p=new DOMPoint(x,y).matrixTransform(m), q=new DOMPoint(x+w,y+h).matrixTransform(m); return [p.x,p.y,q.x-p.x,q.y-p.y]; }""", list(sel[1:]))
            if r: found.append((num, name, tuple(r)))
            continue
        loc = pg.locator(sel).first
        try:
            if await loc.count() and await loc.is_visible():
                b = await loc.bounding_box()
                if b and b["width"] > 2: found.append((num, name, (b["x"], b["y"], b["width"], b["height"])))
        except Exception:
            pass
    return found

def stamp(png, found, code, scale):
    im = Image.open(png).convert("RGB"); d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(13 * scale))
    except Exception:
        font = ImageFont.load_default()
    placed = []
    for k, (num, name, (x, y, w, h)) in enumerate(found):
        c = COLORS[k % len(COLORS)]
        x, y, w, h = [v * scale for v in (x, y, w, h)]
        d.rectangle([x, y, x + w, y + h], outline=c, width=max(2, int(2 * scale)))
        label = f"{code}-{num}"
        tw = d.textlength(label, font=font); th = 16 * scale
        lw = tw + 10 * scale
        # try top-left, top-right, bottom-left, bottom-right; skip spots that hit a placed label
        spots = [(x + 2, y - th * 0.55), (x + w - lw - 2, y - th * 0.55), (x + 2, y + h - th * 0.45), (x + w - lw - 2, y + h - th * 0.45)]
        def hits(bx, by):
            return any(bx < px + pw and bx + lw > px and by < py + th and by + th > py for px, py, pw in placed)
        for bx, by in spots:
            bx, by = max(0, min(bx, im.width - lw)), max(0, by)
            if not hits(bx, by): break
        placed.append((bx, by, lw))
        d.rounded_rectangle([bx, by, bx + tw + 10 * scale, by + th], radius=5 * scale, fill=c)
        d.text((bx + 5 * scale, by + 1.5 * scale), label, fill="#111", font=font)
    im.save(png)

async def main():
    os.makedirs(OUT, exist_ok=True)
    shots = []   # (file, code, title, found)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        async def page(w, h, comp=DONE, dev=False, title_seen=True):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
            await ctx.add_init_script(seed(comp, dev, title_seen))
            pg = await ctx.new_page(); return ctx, pg
        async def shoot(pg, code, view, items=None, full=False):
            items = items or SCREENS[code][1]
            found = await boxes(pg, items)
            f = f"{OUT}/{code}_{view}.png"
            await pg.screenshot(path=f, full_page=full)
            stamp(f, found, code, 2)
            shots.append((f, code, view, found))

        ctx, pg = await page(390, 760, title_seen=False)
        await pg.goto(BASE); await pg.wait_for_timeout(900); await shoot(pg, "TTL", "phone"); await ctx.close()

        ctx, pg = await page(390, 760)
        await pg.goto(BASE + "#/home"); await pg.wait_for_timeout(800)
        await shoot(pg, "HOM", "phone")
        await pg.goto(BASE + "#/edit"); await pg.wait_for_timeout(800); await shoot(pg, "PLR", "phone", full=True)
        await pg.goto(BASE + "#/home"); await pg.wait_for_timeout(500)
        await pg.get_by_role("button", name="Play drills").click(); await pg.wait_for_timeout(600); await shoot(pg, "TRN", "phone")
        await pg.locator(".tile").first.click(); await pg.wait_for_timeout(600); await shoot(pg, "LVL", "phone")
        await pg.locator(".tile__edit").first.click(); await pg.wait_for_timeout(500); await shoot(pg, "STR", "phone")
        await pg.keyboard.press("Escape")
        await pg.emulate_media(reduced_motion="reduce")   # player holds still, so the tags line up
        await pg.goto(BASE + "#/drill/1b-3"); await pg.wait_for_timeout(900); await shoot(pg, "DRL", "phone")
        await ctx.close()

        ctx, pg = await page(1366, 768)
        await pg.emulate_media(reduced_motion="reduce")
        await pg.goto(BASE + "#/drill/4a-1"); await pg.wait_for_timeout(900)
        await pg.locator('[data-act="start"]').click(); await pg.wait_for_timeout(4300)
        await shoot(pg, "DRL", "tv"); await ctx.close()

        ctx, pg = await page(390, 760, dev=True)
        await pg.goto(BASE + "#/drill/1b-3"); await pg.wait_for_timeout(800)
        await pg.locator('[data-act="skip"]').click(); await pg.wait_for_timeout(300)
        await pg.locator('[data-act="done"]').click(force=True); await pg.wait_for_timeout(500); await shoot(pg, "CEL", "phone")
        try: await pg.locator(".celebrate .btn").click(timeout=2500)
        except Exception: pass   # it closes on its own
        await pg.wait_for_timeout(900); await shoot(pg, "DON", "phone")
        await ctx.close()
        await b.close()
    json.dump([(f, c, v, [(n, nm) for n, nm, _ in fd]) for f, c, v, fd in shots], open(f"{OUT}/index.json", "w"), indent=1)
    for f, c, v, fd in shots:
        missing = [n for n, *_ in SCREENS[c][1] if n not in [x[0] for x in fd]]
        print(c, v, "tagged", len(fd), "not on this view:", missing)

asyncio.run(main())
