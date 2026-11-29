"""Preview: each In-and-Out hand with its wrist pivot (red dot) and the ball
where HAND_POSES says it sits. usage: python3 hand_fit.py ../../js/components/handPoses.js OUT.png"""
import json, re, sys
from PIL import Image, ImageDraw, ImageFont
js = open(sys.argv[1]).read()
poses = json.loads(re.search(r"HAND_POSES = (\{.*\});", js, re.S).group(1))
SC, R = 12, 19
ball = Image.open("../../assets/avatar/ball_spin.webp").convert("RGBA").crop((0, 0, 192, 192)).resize((2*R*SC, 2*R*SC))
f = ImageFont.load_default(size=22)
tiles = []
for name, p in poses.items():
    W, H = 60 * SC, 70 * SC
    t = Image.new("RGBA", (W, H), (40, 34, 60, 255))
    ox, oy = W // 2, 12 * SC                      # wrist position on the tile
    bx, by = ox + p["ball"][0] * SC, oy + p["ball"][1] * SC
    t.alpha_composite(ball, (int(bx - R * SC), int(by - R * SC)))
    im = Image.open(f"../../assets/avatar/hand{name}.webp").convert("RGBA")
    im = im.resize((int(p["w"] * SC), int(p["h"] * SC)), Image.LANCZOS)
    t.alpha_composite(im, (int(ox + p["x"] * SC), int(oy + p["y"] * SC)))
    d = ImageDraw.Draw(t)
    d.ellipse((ox - 6, oy - 6, ox + 6, oy + 6), fill=(255, 40, 40))
    d.text((10, 8), f"{name}  ball {p['ball']}", fill="white", font=f)
    tiles.append(t)
s = Image.new("RGB", (sum(t.width for t in tiles), tiles[0].height), "black")
x = 0
for t in tiles: s.paste(t, (x, 0)); x += t.width
s.resize((s.width // 2, s.height // 2)).save(sys.argv[2])
