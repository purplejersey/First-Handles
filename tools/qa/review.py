"""One-command review pack for a drill animation (Nov 30).

Runs the automatic checks and makes everything a person would otherwise inspect
by hand, so problems are caught before Jon sees a clip:

  python3 tools/qa/review.py DRILL [--out DIR] [--no-clip]

Writes to DIR (default /tmp/review_<drill>):
  report.txt      verdict: rig limits, path smoothness, art vs. baseline, console errors
  keys.png        12 key frames, both hands, on the court
  joints.png      zoomed shoulder / elbow / wrist / hip / knee at 6 frames (incl. the worst)
  colors.png      the same frame in three team colour schemes
  realsize.png    the real app at phone / laptop / TV sizes, 1:1 screen pixels (what Jon sees)
  feel.json       motion-feel + render-quality checks (tools/qa/feel.py)
  eye_test.md     the docs/ANIMATION_QA.md items to score by eye, PASS/FAIL each
  check/          the checker's own report.json and sheet.png (marked worst frames)
  clip.mp4        real speed (wide) + half speed (close), both hands

Starts a local server on port 8765 if none is running. If the art or motion
changes on purpose and Jon accepts the result, record a new baseline with:
  python3 tools/qa/check.py OUT --write-baseline --note "why"
"""
import argparse, asyncio, io, json, os, subprocess, sys, time, urllib.request
from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = "http://localhost:8765"
H = f"{BASE}/tools/qa/harness.html"
CLIP = {"x": 300, "y": 110, "width": 600, "height": 720}
FONT = ImageFont.load_default(size=26)


def ensure_server():
    try:
        urllib.request.urlopen(BASE, timeout=2); return
    except Exception:
        pass
    subprocess.Popen([sys.executable, "-m", "http.server", "8765"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(20):
        time.sleep(0.25)
        try:
            urllib.request.urlopen(BASE, timeout=2); return
        except Exception:
            pass
    raise SystemExit("could not start the local server on 8765")


def label(im, text):
    d = ImageDraw.Draw(im); w = int(d.textlength(text, font=FONT)) + 12
    d.rectangle((0, 0, w, 34), fill="white"); d.text((6, 3), text, fill="black", font=FONT)
    return im


def grid(tiles, cols, out):
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (cols * w, rows * h), "white")
    for i, t in enumerate(tiles):
        s.paste(t, ((i % cols) * w, (i // cols) * h))
    s.save(out)


async def page(b, drill, hand, extra="", dpr=1.0):
    pg = await b.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=dpr)
    await pg.goto(f"{H}?drill={drill}&hand={hand}&court=1{extra}")
    await pg.wait_for_function("window.ready === true", timeout=20000)
    await pg.wait_for_timeout(500)
    return pg


async def run(a, worst_phases):
    out = a.out
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        # key frames, both hands
        tiles = []
        for hand in ("left", "right"):
            pg = await page(b, a.drill, hand)
            for i in range(12):
                ph = i / 12
                await pg.evaluate(f"renderAt({ph})")
                im = Image.open(io.BytesIO(await pg.screenshot(clip=CLIP))).convert("RGB").crop((40, 120, 560, 720)).resize((390, 450))
                tiles.append(label(im, f"{hand[0].upper()} {ph:.2f}"))
            await pg.close()
        grid(tiles, 6, os.path.join(out, "keys.png"))
        # joint close-ups at 6 frames (worst first), found automatically
        pg = await page(b, a.drill, "left", dpr=3)
        phases = (worst_phases + [i / 6 for i in range(6)])[:6]
        tiles = []
        for ph in phases:
            js = await pg.evaluate(f"joints({ph})")
            for name in ("shoulder", "elbow", "wrist", "hip", "knee", "shoulder R", "elbow R", "wrist R"):
                xy = js.get(name)
                if not xy:
                    continue
                x, y = xy
                im = Image.open(io.BytesIO(await pg.screenshot(clip={"x": max(x - 45, 0), "y": max(y - 45, 0), "width": 90, "height": 90}))).convert("RGB").resize((270, 270))
                tiles.append(label(im, f"{name} {ph:.2f}"))
        await pg.close()
        grid(tiles, 8 if len(tiles) % 8 == 0 and len(tiles) > len(phases) * 5 else 5, os.path.join(out, "joints.png"))
        # team colours
        tiles = []
        for jersey, trim in (("4B2E83", "FDB927"), ("C8102E", "F2F2F2"), ("141414", "D9FF1F")):
            pg = await page(b, a.drill, "left", f"&jersey={jersey}&trim={trim}")
            await pg.evaluate("renderAt(0.5)")
            im = Image.open(io.BytesIO(await pg.screenshot(clip=CLIP))).convert("RGB").resize((450, 540))
            tiles.append(label(im, f"#{jersey} / #{trim}"))
            await pg.close()
        grid(tiles, 3, os.path.join(out, "colors.png"))
        # real size: the app itself at the screens Jon uses, cropped at 1:1 device pixels
        step = {"one-hand-dribble": "1-1", "pound-knee": "1b-1", "pound-ankle": "1c-1", "crossover-high": "4a-1", "crossover-low": "4b-1", "float": "2-1", "pound-float": "3-1", "in-out": "4-1"}.get(a.drill, "1-1")
        tiles = []
        for name, w, h, dpr in (("phone 390x664 @3x", 390, 664, 3), ("laptop 1366x768 @1x", 1366, 768, 1), ("tv 1920x1080 @1x", 1920, 1080, 1)):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr)
            await ctx.add_init_script("localStorage.setItem('firstHandles.v1', JSON.stringify({profile:{name:'T',number:'23',primary:'purple',secondary:'gold'},completions:{},dev:true})); sessionStorage.setItem('firstHandles.titleSeen','1');")
            pg = await ctx.new_page()
            await pg.goto(f"{BASE}/#/drill/{step}")
            await pg.wait_for_selector(".anim__rig image"); await pg.wait_for_timeout(1500)
            await pg.get_by_role("button", name="Start drill").first.click()
            await pg.wait_for_timeout(4200)                      # past the 3-2-1 countdown
            for wait in (0, 230, 230):
                await pg.wait_for_timeout(wait)
                box = await pg.evaluate("""(() => { const r = (k) => document.querySelector(`[data-j=${k}]`).getBoundingClientRect();
                  const h = r('head'), fl = r('footL'), fr = r('footR'); const top = h.top, bot = Math.max(fl.bottom, fr.bottom), hh = bot - top;
                  const bl = (document.querySelector('.anim__ball svg') || document.querySelector('.anim__ball')).getBoundingClientRect();   // the visible ball, not its whole sprite sheet
                  const x0 = Math.min((fl.left + fr.right) / 2 - hh * 0.42, bl.left - 4), x1 = Math.max((fl.left + fr.right) / 2 + hh * 0.42, bl.right + 4);
                  return [x0, top - 4, x1 - x0, Math.max(bot, bl.bottom) - top + 8]; })()""")
                x, y, bw, bh = box
                im = Image.open(io.BytesIO(await pg.screenshot(clip={"x": max(x, 0), "y": max(y, 0), "width": bw, "height": bh}))).convert("RGB")
                # 1:1 device pixels, centered on a fixed tile (scaled up 2x with hard pixels so detail is visible)
                tile = Image.new("RGB", (900, 1100), "white")
                im2 = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
                im2.thumbnail((900, 1100), Image.NEAREST)
                tile.paste(im2, ((900 - im2.width) // 2, (1100 - im2.height) // 2))
                tiles.append(label(tile, f"{name} (device px x2)"))
            await ctx.close()
        grid(tiles, 3, os.path.join(out, "realsize.png"))
        # clip: real speed wide, half speed close, both hands
        if not a.no_clip:
            fdir = os.path.join(out, "frames"); os.makedirs(fdir, exist_ok=True)
            for f in os.listdir(fdir): os.remove(os.path.join(fdir, f))
            k = 0
            for hand in ("left", "right"):
                for speed, loops, view in ((1.0, 2, "wide"), (0.5, 1, "close")):
                    pg = await page(b, a.drill, hand, "&wide=1" if view == "wide" else "", 1.2 if view == "wide" else 2)
                    cyc = await pg.evaluate("window.cycle")
                    clip = {"x": 0, "y": 0, "width": 1200, "height": 900} if view == "wide" else {"x": 300, "y": 300, "width": 600, "height": 450}
                    for i in range(int(round(loops * cyc / speed * 30))):
                        t = i / 30 * speed / cyc
                        await pg.evaluate(f"renderAt({t % 1}, {int(t)})")
                        im = Image.open(io.BytesIO(await pg.screenshot(clip=clip))).convert("RGB").resize((1440, 1080))
                        label(im, f"{a.drill} · {hand} · {'real' if speed == 1 else 'half'} speed").save(os.path.join(fdir, f"{k:05d}.png")); k += 1
                    await pg.close()
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(fdir, "%05d.png"),
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", os.path.join(out, "clip.mp4")], check=True)
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("drill")
    ap.add_argument("--out")
    ap.add_argument("--no-clip", action="store_true")
    a = ap.parse_args()
    a.out = a.out or f"/tmp/review_{a.drill}"
    os.makedirs(a.out, exist_ok=True)
    ensure_server()
    chk = subprocess.run([sys.executable, os.path.join(ROOT, "tools/qa/check.py"), os.path.join(a.out, "check"),
                          "--drills", a.drill, "--phases", "24"], capture_output=True, text=True)
    lines = [l for l in chk.stdout.splitlines() if not l.startswith("DETAIL")]
    rep = json.load(open(os.path.join(a.out, "check", "report.json")))
    frames = [f for f in rep["frames"] if "phase" in f and f["hand"] == "left"]
    worst = sorted(frames, key=lambda f: -(f["rig"]["shoulderTwist"] / 38 + f["rig"]["forearmStretch"] / 1.9 + f["fake"] / 500))[:3]
    asyncio.run(run(a, [f["phase"] for f in worst]))
    feel = subprocess.run([sys.executable, os.path.join(ROOT, "tools/qa/feel.py"), a.drill, "--out", a.out], capture_output=True, text=True)
    feel_lines = [l for l in feel.stdout.splitlines() if l.startswith("FEEL")]
    feel_fail = feel.returncode != 0
    play = os.path.join(ROOT, "docs/ANIMATION_QA.md")
    items = [l.strip()[2:] for l in open(play) if l.strip().startswith("- [ ] ")] if os.path.exists(play) else []
    open(os.path.join(a.out, "eye_test.md"), "w").write(
        f"# Eye test: {a.drill}\nScore every item PASS or FAIL from keys.png, joints.png, realsize.png, colors.png and clip.mp4 (watch the half-speed part).\n\n"
        + "\n".join(f"- [ ] {i}" for i in items) + "\n")
    s = rep["summary"]
    text = "\n".join([f"Review: {a.drill}", *lines,
                      f"rig worst: {json.dumps(s['rig_worst'])}",
                      f"ball path worst turn: {json.dumps(s['path_worst_turn'])}",
                      f"art stats: {json.dumps(rep.get('stats', {}))}",
                      *feel_lines,
                      "files: keys.png joints.png colors.png realsize.png check/sheet.png eye_test.md" + ("" if a.no_clip else " clip.mp4"),
                      "NEXT: score eye_test.md by looking (docs/ANIMATION_QA.md). An automatic PASS is not the end of the review."])
    open(os.path.join(a.out, "report.txt"), "w").write(text + "\n")
    print(text)
    sys.exit(0 if rep.get("verdict") and not feel_fail else 1)


if __name__ == "__main__":
    main()
