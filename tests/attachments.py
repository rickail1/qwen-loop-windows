import json
import os
import shutil
import sys
import tempfile
from pathlib import Path as P

pl = P("Plugins")
temp = tempfile.TemporaryDirectory()
w = P(temp.name)

import base64
import subprocess

from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1100, 700), "white")
d = ImageDraw.Draw(im)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 48)
d.text((80, 30), "中文识别 测试 2026", font=font, fill="black")
for j, row in enumerate([["名称", "数量"], ["苹果", "125"], ["香蕉", "348"]]):
    for i, x in enumerate(row):
        a = 80 + i * 440
        b = 150 + j * 130
        d.rectangle((a, b, a + 440, b + 130), outline="black", width=3)
        d.text((a + 60, b + 30), x, font=font, fill="black")
im.save(w / "table.png")
im.save(w / "table.pdf", resolution=145)
bus = pl / "YOLOE/runtime/Lib/site-packages/ultralytics/assets/bus.jpg"
if bus.is_file():
    shutil.copy2(bus, w / "bus.jpg")


def enc(f):
    return base64.b64encode(f.read_bytes()).decode()


def job(kind):
    y = kind in ("automatic", "labels", "reference", "dave")
    name = "YOLOE" if y else "PaddleOCR"
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    path = pl / name
    args = [
        path / "runtime/Scripts/python.exe",
        path / ("detect.py" if y else "photo_text.py"),
    ]
    pdf = P(
        "strata/{}/serve/server_parts/local_pdf.py".format(os.environ["TEST_CONTROL"])
    ).resolve()
    if kind == "layout":
        args.append(pdf)
    if kind == "pdf":
        args[1] = pdf
    data = (w / ("table.pdf" if kind == "pdf" else "table.png")).read_bytes()
    if y:
        if kind == "dave":
            args[1] = pl / "DAVE/count.py"
        Image.open(w / "bus.jpg").crop((48, 400, 243, 905)).save(w / "ref.jpg")
        data = json.dumps(
            {
                "mode": kind,
                "image": enc(w / "bus.jpg"),
                "labels": ["person", "bus"],
                "reference": enc(w / "ref.jpg"),
            }
        ).encode()
    r = subprocess.run(
        args, check=False, input=data, capture_output=True, env=env, timeout=125
    )
    (w / (kind + ".err")).write_bytes(r.stderr)
    if r.returncode or not r.stdout or "error" in json.loads(r.stdout):
        print(r.stderr.decode("utf8", "replace")[-900:])
    o = json.loads(r.stdout)
    print(
        kind, str(o.get("counts") or o.get("text") or o.get("error"))[:340], flush=True
    )
    if y:
        assert (
            o["objects"]
            and min(100, sum(o["counts"].values())) == len(o["objects"])
            and o["capped"]
            == (
                sum(o["counts"].values()) > 100
                if kind == "dave"
                else len(o["objects"]) >= 100
            )
            and base64.b64decode(o["jpeg"]).startswith(b"\xff\xd8")
        )
        if kind == "labels":
            assert o["counts"]["person"] >= 1 and o["counts"]["bus"] >= 1
    else:
        assert all(x in o["text"] for x in ["苹果", "125", "香蕉", "348"])


for k in sys.argv[1:]:
    job(k)
print("PASS")
