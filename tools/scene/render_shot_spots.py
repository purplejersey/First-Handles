"""Render the shot game's court layers for every spot in js/components/shotScene.js SPOTS.
Each spot: back (court, no hoop front) and front (hoop's front rim + net) at the spot's angle and
distance, with the game camera. Usage: python3 tools/scene/render_shot_spots.py"""
import math, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
FT_BACK, ARC_BACK = 13.75 + 1.5, 25
SPOTS = [("ftc", 0, FT_BACK), ("lel", -8, FT_BACK), ("rel", 8, FT_BACK),
         ("l3", -8, math.sqrt(ARC_BACK ** 2 - 64)), ("r3", 8, math.sqrt(ARC_BACK ** 2 - 64))]   # keep in step with shotScene.js
out = ROOT / "assets/scene/shot"; out.mkdir(parents=True, exist_ok=True)
for old in out.glob("*.webp"): old.unlink()
for sid, x, z in SPOTS:
    ang, s = round(math.degrees(math.atan2(x, z)), 1), round(math.hypot(x, z), 2)
    for layer in ("back", "front"):
        subprocess.run([sys.executable, str(ROOT / "tools/scene/court_scene.py"), "--out", str(out / f"{layer}_{sid}.webp"),
                        "--png", f"/tmp/shot_{layer}_{sid}.png", "--ang", str(ang), "--s", str(s),
                        "--d", "10", "--f", "300", "--hc", "3.8", "--feet", "290", "--layer", layer], check=True, capture_output=True)
    print(sid, "ang", ang, "s", s)
