"""只生成本地候选包。此程序不写入远端。"""

import argparse
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

from build_installer import (
    LOCK,
    ROOT,
    build,
    component,
    digest,
    pack,
    read_source,
    render,
    require,
    safe,
)
from shared import scan


def get(path):
    return json.loads((ROOT / path).read_text("utf-8-sig"))


def version(base, impact):
    require(re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", base), base)
    nums = list(map(int, base.split(".")))
    if impact == "internal":
        return base
    k = {"major": 0, "breaking": 0, "feature": 1, "fix": 2}[impact]
    nums[k] += 1
    return ".".join(map(str, nums[: k + 1] + [0] * (2 - k)))


def validate_lock():
    require(
        version(LOCK["baseRelease"], get("changes.json")["impact"])
        == LOCK["candidate"],
        "变更类型与候选版本冲突",
    )
    for group, profile in LOCK["profiles"].items():
        engine = profile["engine"]
        require(
            re.fullmatch(r"strata-q4-lite-[0-9]+[.][0-9]+[.][0-9]+-windows-x86_64-cuda-cuda13[.]tar[.]gz", engine["file"])
            and engine["url"].endswith("/" + engine["file"]),
            f"{group} requires the Qwen4 strata-q4-lite CUDA engine for Loop",
        )
        required = {"strata.exe", "strata-vision.exe"}
        require(required <= {f["path"] for f in profile["engine"]["files"]}, group)

    def visit(x):
        if isinstance(x, list):
            for item in x:
                visit(item)
        elif isinstance(x, dict):
            if "url" in x and "file" in x:
                require(
                    x["url"].startswith("https://")
                    and re.fullmatch("[a-f0-9]{64}", x["sha256"])
                    and x.get("bytes", 1) > 0,
                    x["file"],
                )
            for v in x.values():
                visit(v)

    visit(LOCK)
    visit(get("installer/setup/downloads.json"))
    visit(get("installer/setup/public-dependencies.json"))
    rules = get("components.json")
    ids = [i["id"] for i in get("installer/setup/all-tools.json")["tools"]]
    require(
        len(set(ids)) == len(ids) and all(rules.get(k) for k in ids), "组件缺失测试规则"
    )
    for k in get("changes.json")["components"]:
        require(k in rules, k)
    notes = {f"RELEASE-v{LOCK['candidate']}{ext}" for ext in (".md", ".en.md")}
    listed = {n for n in get("maintainer-files.json") if n.startswith("RELEASE-v")}
    require({p.name for p in ROOT.glob("RELEASE-v*.md")} == notes == listed,
            "请在主目录和 maintainer-files.json 中仅保留本版中英文更新说明")
    source = read_source()
    for n, b in source.items():
        if n.endswith(".py"):
            compile(b, n, "exec")
        if n.endswith(".json"):
            json.loads(b)
    actual = {
        p.relative_to(ROOT).as_posix()
        for d in ("overlays", "installer")
        for p in (ROOT / d).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    require(actual == set(source), f"有未审核的文件 {actual - set(source)}")
    return sorted(set().union(*(rules[k] for k in get("changes.json")["components"])))


def verify(data, cache):
    expected = render(cache)
    seen = set()

    def unpack(payload, group=None):
        with ZipFile(io.BytesIO(payload)) as z:
            require(
                len(z.namelist()) == len({n.casefold() for n in z.namelist()}),
                "路径重复",
            )
            for n in z.namelist():
                safe(n)
                b = z.read(n)
                if n.startswith("setup/optional/"):
                    require(
                        group is None
                        and n
                        in [
                            "setup/optional/" + x + ".zip"
                            for x in ("cloak", "ocr", "dave", "yolo")
                        ],
                        n,
                    )
                    unpack(b, Path(n).stem)
                else:
                    require(
                        n not in seen
                        and n in expected
                        and component(n) == group
                        and expected[n] == b,
                        n,
                    )
                    seen.add(n)

    unpack(data)
    require(seen == set(expected), str(set(expected) - seen))

    def load(n):
        return json.loads(expected["setup/" + n + ".json"])

    matrix = load("profiles")
    tiers = load("downloads")["tiers"]
    require({x["author"] for x in tiers.values()} == set(matrix), "模型家族不匹配")
    for tier, spec in tiers.items():
        family = spec["author"]
        pr = matrix[family]
        pre = "setup/variants/" + family + "/files/"
        launcher = expected[pre + "models/Start-Strata-Loop.cmd"].decode("utf-8-sig")
        require("control-" + pr["release"] in launcher, tier)
        cfg = json.loads(expected[pre + "setup/qwen-config.json"])
        require(
            ("engine-" + pr["engineVersion"]) in cfg["exe"]
            and cfg["exe"].split("\\")[-1]
            in {i["path"] for i in pr["engine"]["files"]},
            tier,
        )
        require(
            len(json.loads(expected[pre + "setup/all-tools.json"])["tools"])
            == len(load("all-tools")["tools"]),
            tier,
        )
        require(
            spec["file"].endswith(".gguf" if family == "DealignAI" else ".strata"), tier
        )
    for n, b in expected.items():
        if n.startswith("setup/") and n.endswith("-wheels.txt"):
            names = set()
            for l in b.decode("utf-8-sig").splitlines():
                if not l.strip() or l.startswith("#"):
                    continue
                key = l.split()[0].lower().replace("_", "-")
                require(
                    key not in names and re.search(r"--hash=sha256:[a-f0-9]{64}", l),
                    n + " " + key,
                )
                names.add(key)
    print(f"验证通过，{len(seen)} 个文件，{len(tiers)} 种模型配置。")


def sources():
    files = read_source()
    for n in get("maintainer-files.json"):
        safe(n)
        p = ROOT / n
        require(p.resolve().is_relative_to(ROOT) and p.is_file(), n)
        files[n] = p.read_bytes()
    return files


def compare(local):
    local = local.resolve()
    profile = LOCK["profiles"]["DealignAI"]
    base = local / "strata" / ("control-" + profile["release"])
    require(
        (base / "VERSION").read_text().strip() in profile["control"]["file"],
        "控制层版本漂移",
    )
    for row in profile["engine"]["files"]:
        f = (
            local
            / "strata"
            / ("engine-" + profile["engine"]["file"].split("-")[3])
            / row["path"]
        )
        require(digest(f) == row["sha256"], row["path"])
    roots = {
        "browser": "QwenWeb/lib",
        "PaddleOCR": "PaddleOCR/runtime/Lib/site-packages",
        "YOLOE": "YOLOE/runtime/Lib/site-packages",
    }
    for name, item in LOCK["wheels"].items():
        folder = local / "Plugins" / roots[item["group"]]
        require(
            (
                folder
                / (name.replace("-", "_") + "-" + item["version"] + ".dist-info")
                / "METADATA"
            ).is_file(),
            name,
        )
    jar = LOCK["jadxJar"]
    require(digest(local / "Plugins/JADX" / jar["file"]) == jar["sha256"], "JADX")
    node = subprocess.check_output(
        [local / "Plugins/QwenWeb/runtime/node.exe", "-v"], text=True
    ).strip()
    require(node in LOCK["node"]["root"], "Node")
    for p in (ROOT / "installer/setup/control-overlay").rglob("*"):
        if not p.is_file() or p.suffix == ".pyc":
            continue
        r = p.relative_to(ROOT / "installer/setup/control-overlay")
        override = ROOT / "overlays/DealignAI" / r
        require(
            (base / r).read_text("utf8")
            == (override if override.exists() else p).read_text("utf8"),
            f"适配发生变化 {r}",
        )
    print("本机引擎、控制层覆盖文件、Node、JADX 和变更依赖匹配")


def report_inputs():
    return {n: hashlib.sha256(data).hexdigest() for n, data in sources().items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["plan", "compare", "sync", "package", "verify"]
    )
    parser.add_argument("--local", type=Path)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    tests = validate_lock()
    print("版本建议", LOCK["candidate"], "按变更选测", ", ".join(tests))
    if args.action == "plan":
        return
    if args.action in {"compare", "sync"} or args.local:
        require(args.local is not None, "--local")
        scan(args.local, apply=args.action == "sync")
        if args.action == "sync":
            return
        compare(args.local)
        if args.action == "compare":
            return
    require(args.out is not None, "--out")
    dest = args.out.resolve()
    require(not dest.is_relative_to(ROOT / "installer"), "不能写入安装器源目录")
    name = "Qwen-Loop-Windows-v" + LOCK["candidate"]
    paths = [
        dest / (name + "-windows-x64.zip"),
        dest / (name + "-installer-source.zip"),
    ]
    sums = dest / "SHA256SUMS.txt"
    if args.action == "package":
        before = report_inputs()
        data = build(args.cache)
        verify(data, args.cache)
        require(before == report_inputs(), "构建期间源文件有变动")
        dest.mkdir(parents=True, exist_ok=True)
        require(not list(dest.iterdir()), "请指定空输出目录")
        for p, b in zip(paths, [data, pack(sources())]):
            with p.open("xb") as stream:
                stream.write(b)
        sums.write_text(
            "".join(digest(p) + "  " + p.name + "\n" for p in paths),
            "ascii",
            newline="\n",
        )
    require(set(dest.iterdir()) == {*paths, sums}, "发布目录文件不符")
    require(
        sums.read_text("ascii")
        == "".join(digest(p) + "  " + p.name + "\n" for p in paths),
        "哈希不符",
    )
    verify(paths[0].read_bytes(), args.cache)
    with ZipFile(paths[1]) as z:
        expected = sources()
        require(
            sorted(expected) == sorted(z.namelist())
            and all(z.read(n) == b for n, b in expected.items()),
            "源码归档不符",
        )
    print(sums.read_text("ascii"))


if __name__ == "__main__":
    main()
