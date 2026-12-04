"""Text contrast on team colours: every team colour, as primary and as secondary, on the screens that
use them. For each visible piece of text it finds the background actually behind it (the nearest
ancestor with a solid fill, or a team-colour gradient) and measures contrast.

Dec 3, Jon: "when the colors are bright, the text isnt contrasted as its white. We should make sure
that buttons are contrasted." Limit: 4.5:1, or 3:1 for large text (>= 24 px, or >= 18.7 px bold).

usage: python3 tools/test/contrast.py   (serve the repo root on 8765)
"""
import asyncio, json, re
from playwright.async_api import async_playwright

BASE = "http://localhost:8765/"
SW = [m for m in re.findall(r'id: "(\w+)".*?hex: "(#[0-9A-Fa-f]{6})"', open("js/data/swatches.js").read())]
IDS = [i for i, _ in SW]

JS = r"""
() => {
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const v = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return { rgb: v.slice(0, 3), a: v.length > 3 ? v[3] : 1 }; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
  const root = getComputedStyle(document.documentElement);
  const team = ["--primary", "--secondary"].map((v) => root.getPropertyValue(v).trim().toLowerCase());
  const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const out = [];
  const els = [...document.querySelectorAll("button, a, h1, h2, h3, p, span, b, li, label, .tile *, [role=radio], [role=tab]")];
  for (const el of els) {
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (!r.width || !r.height || cs.visibility === "hidden" || +cs.opacity === 0 || r.bottom < 0 || r.top > innerHeight) continue;
    let bg = null, by = null;
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (+s.opacity < 0.2) { bg = "faded"; break; }
      const c = parse(s.backgroundColor);
      if (c && c.a > 0.6) { bg = c.rgb; by = a; break; }
      // a gradient made from a team colour counts as that colour
      const img = s.backgroundImage;
      if (img && img !== "none") {
        const ti = team.findIndex((t) => t && img.toLowerCase().includes(t)) ;
        const m = img.match(/rgba?\([^)]+\)/);
        if (m) { const c2 = parse(m[0]); if (c2 && c2.a > 0.6) { bg = c2.rgb; by = a; break; } }
      }
    }
    if (bg === "faded" || !bg) continue;
    const fg = parse(cs.color); if (!fg) continue;
    const size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700 || /anton|display/i.test(cs.fontFamily);
    const need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5;
    const k = ratio(fg.rgb, bg);
    if (k < need) out.push({ text: el.textContent.trim().slice(0, 30), cls: (el.className || el.tagName).toString().slice(0, 40), on: (by.className || by.tagName).toString().slice(0, 40), fg: fg.rgb, bg, ratio: Math.round(k * 100) / 100, need });
  }
  return out;
};
"""


async def main():
    fails = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 740})
        combos = [(c, "gold" if c != "gold" else "purple") for c in IDS] + [("purple" if c != "purple" else "gold", c) for c in IDS]
        for pri, sec in combos:
            st = {"profile": {"name": "Jordan", "number": "23", "primary": pri, "secondary": sec}, "completions": {}, "dev": True}
            await pg.add_init_script(f"localStorage.setItem('firstHandles.v1', {json.dumps(json.dumps(st))}); sessionStorage.setItem('firstHandles.titleSeen','1')")
            await pg.goto(BASE + "#/home"); await pg.wait_for_timeout(250)
            for route in ["#/home", "#/levels", "#/level/1", "#/drill/1-1", "#/edit", "#/shot/hot-shot"]:
                await pg.evaluate(f"location.hash = '{route}'"); await pg.wait_for_timeout(350)
                if route == "#/shot/hot-shot":
                    await pg.evaluate("window.__shotGame && window.__shotGame.pickTier('pro')"); await pg.wait_for_timeout(150)
                bad = await pg.evaluate(JS)
                for x in bad: fails.append((pri, sec, route, x))
            await pg.evaluate("localStorage.clear()")
        await b.close()
    seen = set()
    for pri, sec, route, x in fails:
        key = (route, x["cls"], x["text"])
        if key in seen: continue
        seen.add(key)
        print(f"{pri}/{sec} {route}: '{x['text']}' ({x['cls']}) on {x['on']}: {x['ratio']} < {x['need']}  fg {x['fg']} bg {x['bg']}")
    print("VERDICT", "PASS" if not fails else f"FAIL ({len(fails)} low-contrast texts across {len(set((f[0], f[1]) for f in fails))} colour pairs)")


asyncio.run(main())
