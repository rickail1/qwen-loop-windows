"""在本机根目录与公开源码间检查或导入已明确登记的共用文件。"""

import hashlib
import json
import os
import re
import tempfile

from build_installer import LOCK, ROOT, require, safe


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lines(p):
    return p.read_text("utf-8-sig").encode("utf8")


def files(local):
    control = local / "strata" / ("control-" + LOCK["profiles"]["DealignAI"]["release"])
    for n in json.loads((ROOT / "source-files.json").read_text("utf8")):
        p = ROOT / n
        if n.startswith("installer/setup/control-overlay/"):
            rel = p.relative_to(ROOT / "installer/setup/control-overlay")
            other = ROOT / "overlays/DealignAI" / rel
            yield control / rel, other if other.exists() else p, "overlay"
        elif n.startswith("installer/") and p.suffix in {
            ".ps1",
            ".cjs",
            ".js",
            ".py",
            ".xaml",
            ".cmd",
        }:
            rel = p.relative_to(ROOT / "installer")
            if (
                rel.parts[0] not in ("Jan", "Plugins", "models", "Start-Jan.cmd")
                or "Data" in rel.parts
            ):
                continue
            if (local / rel).is_file():
                yield local / rel, p, "code"


def scan(local, apply=False):
    local = local.resolve()
    table = json.loads((ROOT / "shared-files.json").read_text("utf8"))
    pending = []
    errors = []
    for host, public, mode in files(local):
        name = public.relative_to(ROOT).as_posix()
        safe(name)
        require(
            host.resolve().is_relative_to(local)
            and public.resolve().is_relative_to(ROOT),
            name,
        )
        if name not in table:
            errors.append("未分类 " + name)
            continue
        row = table[name]
        original = lines(host)
        exported = lines(public)
        if row["mode"] == "adapter":
            if sha(original) != row["host"] or sha(exported) != row["source"]:
                errors.append("检查专用适配 " + name)
            continue
        if original == exported:
            continue
        if sha(exported) != row["source"] or mode == "overlay":
            errors.append("需合并或检查上游改动 " + name)
            continue
        require(
            not re.search(
                rb"(?i)([A-Z]:[\\/]|gh[pousr]_\w{30,}|github_pat_|sk-[a-z0-9_-]{32,}|BEGIN .*PRIVATE KEY)",
                original,
            ),
            name,
        )
        if name.endswith(".py"):
            compile(original, name, "exec")
        pending.append((name, public, original))
    seen = {f.relative_to(ROOT).as_posix() for _, f, _ in files(local)}
    errors.extend("缺少文件 " + n for n in set(table) - seen)
    for error in errors:
        print(error)
    for n, _, _ in pending:
        print("可导入", n)
    require(not errors, "专用适配或文件缺失，请核实差异")
    if apply:
        for name, path, data in pending:
            require(sha(lines(path)) == table[name]["source"], name + " 被其他进程修改")
            bom = (
                b"\xef\xbb\xbf"
                if path.read_bytes().startswith(b"\xef\xbb\xbf")
                else b""
            )
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(bom + data)
            os.replace(tmp.name, path)
            table[name]["source"] = sha(data)
        if pending:
            (ROOT / "shared-files.json").write_text(
                json.dumps(table, indent=2) + "\n", "utf8", newline="\n"
            )
    else:
        require(not pending, "有未同步文件")
    print(
        "共用源核对通过",
        sum(v["mode"] == "common" for v in table.values()),
        "专用适配",
        sum(v["mode"] == "adapter" for v in table.values()),
    )
