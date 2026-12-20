"""对独立测试安装执行选择的验收。避免在个人数据目录创建测试会话。"""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path as P

repo = P(__file__).resolve().parents[1]
tests = repo / "tests"
parser = argparse.ArgumentParser()
parser.add_argument("installation", type=P)
parser.add_argument("components", nargs="*")
parser.add_argument("--apk", type=P)
parser.add_argument(
    "--online-model", action="store_true", help="已从测试安装启动本地模型"
)
parser.add_argument(
    "--changed", action="store_true", help="只跑 changes.json 涉及的组件"
)
args = parser.parse_args()
if args.changed:
    if args.components:
        parser.error("不能同时指定组件与 --changed")
    args.components = json.loads((repo / "changes.json").read_text("utf8"))[
        "components"
    ]

root = args.installation.resolve()


def read(file):
    return json.loads((root / file).read_text("utf-8-sig"))


def check(value, message):
    if not value:
        raise RuntimeError(message)


def run(*cmd, **kw):
    print("RUN", P(cmd[0]).name, *[P(i).name for i in cmd[1:]], flush=True)
    return subprocess.run(
        cmd,
        cwd=root,
        check=True,
        timeout=420,
        env={
            **os.environ,
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONOPTIMIZE": "0",
            "TEST_CONTROL": P(control).name,
        },
        **kw,
    )


check((root / "setup/ready").is_file(), "未安装完成")
plan = read("setup/install-options.json")
profile = read("setup/profiles.json")[
    read("setup/downloads.json")["tiers"][plan["tier"]]["author"]
]
control = "strata/control-" + profile["release"]
py = root / control / "python/python.exe"
node = root / "Plugins/QwenWeb/runtime/node.exe"
dev = root / "Plugins/JanDevTools/env/Scripts/python.exe"
yolo = root / "Plugins/YOLOE/runtime/Scripts/python.exe"
catalog = read("Plugins/tool-catalog.json")["tools"]
rules = json.loads((repo / "components.json").read_text())
selected = args.components or ["jan"] + [t["id"] for t in catalog]
todo = set().union(*(rules[k] for k in selected))
run(node,tests / "attachment-session.cjs")
if plan.get("omni"):
    run(root / "Plugins/QwenWeb/runtime/node.exe", tests / "omni.cjs")
    if plan.get("advanced"):
        check((root / "Plugins/Omni/env/Lib/site-packages/comfyui_embedded_docs/docs/KSampler/zh.md").is_file(), "缺少节点帮助")
        check((root / "Plugins/Omni/ComfyUI-0.39.0/user/default/workflows/Omni.json").is_file(), "缺少工作流")
for t in catalog:
    for f in t.get("requiresFiles", []):
        check((root / f).exists(), f)
engine = root / "strata" / ("engine-" + profile["engineVersion"])
for f in profile["engine"]["files"]:
    with (engine / f["path"]).open("rb") as h:
        check(hashlib.file_digest(h, "sha256").hexdigest() == f["sha256"], f["path"])
check(
    (root / control / "VERSION").read_text().strip() in profile["control"]["file"],
    "控制层版本有误",
)
run(node, "Jan/PdfBridge/check-ui-build.cjs", stdout=subprocess.DEVNULL)
if "browser" in todo and plan["cloak"]:
    run(
        py,
        "-c",
        'import sys;sys.path.insert(0,"Plugins/QwenWeb");import browser_session;from importlib.metadata import version;print(version("cloakbrowser"),version("playwright"))',
    )
if "crawl" in todo and plan["crawl"]:
    r = run(
        py,
        "Plugins/Crawl4AI/extract.py",
        input=json.dumps(
            {
                "html": "<article><h2>识别测试</h2><table><tr><td>奥克兰</td><td>5080</td></tr></table></article>",
                "url": "https://example.org/",
            }
        ).encode(),
        capture_output=True,
    )
    text = json.loads(r.stdout)["markdown"]
    check("奥克兰" in text and "5080" in text, "网页正文")
if "devtools" in todo and dev.exists():
    run(dev, "Plugins/JanDevTools/server.py", "--check")
for mode in ["jadx", "serena"]:
    if mode in todo and plan[mode]:
        if mode == "jadx":
            check(args.apk and args.apk.is_file(), "请用 --apk 指定 ApiDemos-debug.apk")
        run(
            dev,
            tests / "developer.py",
            mode,
            *([args.apk.resolve()] if mode == "jadx" else []),
        )
modes = [
    a
    for a, feature in [
        ("photo", "ocr"),
        ("layout", "ocr"),
        ("scan", "ocr"),
        ("automatic", "yolo"),
        ("labels", "yolo"),
        ("reference", "yolo"),
        ("dave", "dave"),
    ]
    if a in todo and plan[feature]
]
if modes:
    run(
        yolo if plan["yolo"] else root / "Plugins/PaddleOCR/runtime/Scripts/python.exe",
        tests / "attachments.py",
        *["pdf" if k == "scan" else k for k in modes],
    )
if "count" in todo and plan["dave"]:
    run(yolo, tests / "count.py")
if args.online_model:
    check(plan["yolo"], "完整模型测试需使用全选测试安装的 requests 和 Pillow")
    run(
        yolo,
        tests / "chat.py",
        "8091",
        str(plan["context"]),
        *[
            x
            for x in ["chat", "ref", "tool", "pic", "pdf"]
            if x in todo
            and (x != "pic" or plan["vision"])
            and (x != "pdf" or plan["pdf"])
        ],
    )
else:
    print("未运行推理测试")
print("PASS", selected)
