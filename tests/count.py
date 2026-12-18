import base64
import io
import json
import subprocess

from PIL import Image, ImageDraw

im = Image.new("RGB", (640, 640), "white")
d = ImageDraw.Draw(im)
boxes = []
for y in range(80, 640, 160):
    for x in range(80, 640, 160):
        box = (x - 42, y - 42, x + 42, y + 42)
        d.ellipse(box, fill="tomato", outline="darkred", width=3)
        boxes.append([v / 640 for v in box])
buf = io.BytesIO()
im.save(buf, "PNG")
r = subprocess.run(
    ["Plugins/YOLOE/runtime/Scripts/python.exe", "Plugins/DAVE/count.py"],
    input=json.dumps(
        {"image": base64.b64encode(buf.getvalue()).decode(), "examples": boxes[:3]}
    ).encode(),
    capture_output=True,
    timeout=160,
    check=True,
)
o = json.loads(r.stdout)
print(o.get("counts"), o.get("densityEstimate"), o.get("error"))
n = sum(o["counts"].values())
assert len(o["objects"]) == min(100, n) and o["capped"] == (n > 100)
Image.open(io.BytesIO(base64.b64decode(o["jpeg"]))).verify()
assert n == len(boxes)
print("PASS 16/16")
