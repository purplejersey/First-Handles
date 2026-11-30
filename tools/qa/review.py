"""One-command review pack for a drill animation (Nov 30).

Runs the automatic checks and makes everything a person would otherwise inspect
by hand, so problems are caught before Jon sees a clip:

  python3 tools/qa/review.py DRILL [--out DIR] [--no-clip]

Writes to DIR (default /tmp/review_<drill>):
  report.txt      verdict: rig limits, path smoothness, art vs. baseline, console errors
  keys.png        12 key frames, both hands, on the court
  joints.png      zoomed shoulder / elbow / wrist / hip / knee at 6 frames (incl. the worst)
  colors.png      the same frame in three team colour schemes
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
            for name in ("shoulder", "elbow", "wrist", "hip", "knee"):
                xy = js.get(name)
                if not xy:
                    continue
                x, y = xy
                im = Image.open(io.BytesIO(await pg.screenshot(clip={"x": max(x - 45, 0), "y": max(y - 45, 0), "width": 90, "height": 90}))).convert("RGB").resize((270, 270))
                tiles.append(label(im, f"{name} {ph:.2f}"))
        await pg.close()
        grid(tiles, 5, os.path.join(out, "joints.png"))
        # team colours
        tiles = []
        for jersey, trim in (("4B2E83", "FDB927"), ("C8102E", "F2F2F2"), ("141414", "D9FF1F")):
            pg = await page(b, a.drill, "left", f"&jersey={jersey}&trim={trim}")
            await pg.evaluate("renderAt(0.5)")
            im = Image.open(io.BytesIO(await pg.screenshot(clip=CLIP))).convert("RGB").resize((450, 540))
            tiles.append(label(im, f"#{jersey} / #{trim}"))
            await pg.close()
        grid(tiles, 3, os.path.join(out, "colors.png"))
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
    s = rep["summary"]
    text = "\n".join([f"Review: {a.drill}", *lines,
                      f"rig worst: {json.dumps(s['rig_worst'])}",
                      f"ball path worst turn: {json.dumps(s['path_worst_turn'])}",
                      f"art stats: {json.dumps(rep.get('stats', {}))}",
                      "files: keys.png joints.png colors.png check/sheet.png" + ("" if a.no_clip else " clip.mp4")])
    open(os.path.join(a.out, "report.txt"), "w").write(text + "\n")
    print(text)
    sys.exit(0 if rep.get("verdict") else 1)


if __name__ == "__main__":
    main()
