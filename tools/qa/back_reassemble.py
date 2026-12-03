"""Back-view cut check: put every piece from cut_back.py back at its joint and compare with the painting.
Usage: python3 tools/qa/back_reassemble.py assets/avatar/back art/source/back/rig_v2.png
Writes /tmp/reasm_grey.png, /tmp/reasm_dark.png (on the court colour) and /tmp/reasm_diff.png.
Run it after any change to cut_back.py and look at the dark one zoomed: seams, socks, hair, collar."""
import json, sys, numpy as np
from PIL import Image
OUT = sys.argv[1]; src = Image.open(sys.argv[2]).convert("RGB")
rg = json.load(open(f"{OUT}/rig_back.json")); S = rg["scale"]; P = rg["pieces"]; body = rg["body"]
fl, cx = rg["floor_px"], rg["cx"]
def px(p): return (p[0] / S + cx, (p[1] - 258) / S + fl)
piv = {"head": "neck", "torso": "pelvis", "hips": "pelvis", "pitL": "pelvis", "pitR": "pelvis"}
for sd in "LR":
    piv.update({"thigh" + sd: "hip" + sd, "shin" + sd: "kn" + sd, "foot" + sd: "an" + sd, "upper" + sd: "sh" + sd, "fore" + sd: "el" + sd, "hand" + sd: "wr" + sd})
order = ["pitL", "pitR", "upperL", "upperR", "foreL", "foreR", "handL", "handR", "head", "thighL", "thighR", "shinL", "shinR", "footL", "footR", "hips", "torso"]
for bgname, bgc in (("grey", (212, 212, 212)), ("dark", (30, 24, 40))):
    canvas = Image.new("RGBA", src.size, bgc + (255,))
    for n in [o for o in order if o in P]:
        pv = px(body[piv[n]]); x0 = round(pv[0] + P[n]["x"] / S); y0 = round(pv[1] + P[n]["y"] / S)
        im = Image.open(f"{OUT}/{n}.webp").convert("RGBA"); canvas.alpha_composite(im, (x0, y0))
    canvas.convert("RGB").save(f"/tmp/reasm_{bgname}.png")
a = np.asarray(Image.open("/tmp/reasm_grey.png")).astype(int); b = np.asarray(src).astype(int)
diff = np.abs(a - b).sum(-1); print("pixels differing >40:", int((diff > 40).sum()), "mean diff", round(diff.mean(), 2))
Image.fromarray(np.clip(diff * 2, 0, 255).astype("uint8")).save("/tmp/reasm_diff.png")
