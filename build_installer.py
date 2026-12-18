"""Build with Python 3.11+ and the project's unmodified preview.2 Windows ZIP."""

import argparse
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


def component(name):
    for prefix, group in (
        ("Plugins/DAVE/", "dave"),
        ("Plugins/PaddleOCR/", "ocr"),
        ("Plugins/YOLOE/", "yolo"),
        ("Plugins/Crawl4AI/", "cloak"),
        ("Plugins/QwenWeb/lib/", "cloak"),
        ("Plugins/QwenWeb/node_modules/playwright/", "cloak"),
        ("Plugins/QwenWeb/node_modules/@playwright/", "cloak"),
    ):
        if name.startswith(prefix):
            return group
    if name in (
        "Plugins/QwenWeb/safe_browser.py",
        "Plugins/QwenWeb/browser_session.py",
        "Plugins/QwenWeb/cloak_cli.py",
    ):
        return "cloak"


ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "versions.lock.json").read_text("utf8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def digest(file):
    with file.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def artifact(cache, item):
    dest = cache / item["file"]
    require(dest.parent.resolve() == cache.resolve(), str(dest))
    cache.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        import subprocess

        with tempfile.TemporaryDirectory(dir=cache) as t:
            partial = Path(t) / "part"
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--proto",
                    "=https",
                    "--proto-redir",
                    "=https",
                    "--retry",
                    "2",
                    item["url"],
                    "-o",
                    partial,
                ],
                check=True,
            )
            require(digest(partial) == item["sha256"], item["file"])
            os.replace(partial, dest)
    require(digest(dest) == item["sha256"], item["file"])
    return dest


def safe(name):
    if name == "Plugins/QwenWeb/lib/certifi/cacert.pem":
        return
    require(
        not (
            set(name.split("/"))
            & {
                "",
                ".",
                "..",
                ".team",
                ".git",
                "__pycache__",
                "threads",
                "WebView",
                "profile",
            }
        ),
        name,
    )
    require(
        not re.search(
            r"[:\\]|(?i:\.(key|log|pyc|sqlite3|pem|env)$|(^|/)(AGENTS.md|STATUS.md|team.py)$)",
            name,
        ),
        name,
    )


def read_source():
    files = {}
    paths = json.loads((ROOT / "source-files.json").read_text("utf8"))
    for n in paths:
        safe(n)
        p = ROOT / n
        require(p.resolve().is_relative_to(ROOT) and p.is_file(), n)
        data = p.read_bytes()
        if p.suffix in {".ps1", ".py", ".cjs", ".js", ".cmd", ".json", ".md", ".txt"}:
            text = data.decode("utf-8-sig")
            require(
                not re.search(
                    r"(?i)(?:[a-z]:[\\/]+(?:users[\\/]|Qwen4-Local|Codex[\\/])|gh[pousr]_[\w]{30,}|github_pat_[\w]{30,}|-----BEGIN .*PRIVATE KEY|sk-[A-Za-z0-9_-]{32,})",
                    text,
                ),
                n,
            )
        if n.startswith("installer/Jan/Data/"):
            require(
                hashlib.sha256(data).hexdigest() == LOCK["cleanTemplates"].get(n),
                "Review changed Jan template " + n,
            )
        files[n] = data
    return files


def render(cache):
    src = read_source()
    base = artifact(cache, LOCK["baseArchive"])
    with ZipFile(base) as z:
        files = {
            n: z.read(n)
            for n in z.namelist()
            if not n.endswith("/")
            and n not in ("setup/Prepare.py", "Jan/PdfBridge/tool-inventory.js")
            and not re.match(
                r"Plugins/QwenWeb/lib/(?:playwright|cloakbrowser)(?:/|-[0-9])", n
            )
        }
    files.update({n[10:]: v for n, v in src.items() if n.startswith("installer/")})
    profiles = LOCK["profiles"]
    pub = json.loads(files["setup/public-dependencies.json"])
    pub.update(
        node=LOCK["node"], jadxJar=LOCK["jadxJar"], control=profiles["SC117"]["control"]
    )
    files["setup/public-dependencies.json"] = encode(pub)
    downloads = json.loads(files["setup/downloads.json"])
    downloads["engine"] = profiles["SC117"]["engine"]
    files["setup/downloads.json"] = encode(downloads)
    sizes = json.loads(files["setup/wheel-sizes.json"])
    versions = {}
    for name, item in LOCK["wheels"].items():
        group = item["group"]
        versions[name] = item["version"]
        if group == "browser":
            with ZipFile(artifact(cache, item)) as wh:
                for part in wh.namelist():
                    if not part.endswith("/"):
                        files["Plugins/QwenWeb/lib/" + part] = wh.read(part)
            continue
        path = "setup/" + group + "-wheels.txt"
        lines = files[path].decode().splitlines()
        remove = [l for l in lines if l.lower().startswith(name + " @ ")]
        for line in remove:
            lines.remove(line)
            sizes[group].pop(line.split()[2], None)
        lines.append(name + " @ " + item["url"] + " --hash=sha256:" + item["sha256"])
        sizes[group][item["url"]] = item["bytes"]
        files[path] = ("\n".join(sorted(lines)) + "\n").encode()
    files["setup/wheel-sizes.json"] = encode(sizes)
    browser = "Plugins/QwenWeb/browser_session.py"
    files[browser] = files[browser].replace(
        b"license_key=license_key,",
        b'license_key=license_key, browser_version="'
        + LOCK["chromium"].encode()
        + b'",',
    )
    jar = LOCK["jadxJar"]["file"].split("-")[-2]
    for path in ("setup/all-tools.json", "Plugins/tool-catalog.json"):
        text = (
            files[path]
            .decode("utf-8-sig")
            .replace("0.8.0", jar)
            .replace("CloakBrowser 0.7.3", "CloakBrowser " + versions["cloakbrowser"])
        )
        files[path] = (
            text.replace("3.7.0", versions["paddleocr"])
            .replace("8.4.174", versions["ultralytics"])
            .encode()
        )
    entries = {}
    for family, spec in profiles.items():
        ver = spec["engine"]["file"].split("-")[3]
        entries[family] = {**spec, "engineVersion": ver}
        prefix = "setup/variants/" + family + "/"
        for path, data in list(files.items()):
            if (
                path.startswith("setup/variants/")
                or path in ("setup/downloads.json", "setup/public-dependencies.json")
                or not path.endswith((".py", ".cmd", ".ps1", ".cjs", ".json"))
            ):
                continue
            if b"0.2.29" not in data and b"0.1.77" not in data:
                continue
            out = data.replace(b"0.2.29", spec["release"].encode()).replace(
                b"0.1.77", ver.encode()
            )
            if family == "DealignAI":
                out = out.replace(b"strata-q4-lite.exe", b"strata.exe")
            if path in ("setup/all-tools.json", "Plugins/tool-catalog.json"):
                data_catalog = json.loads(out)
                for tool in data_catalog["tools"]:
                    if tool["id"] == "strata":
                        tool["installedVersion"] = (
                            f"Strata {spec['release']} · 控制层 {spec['control']['file'].split('-')[2]} · 引擎 {ver}"
                        )
                out = encode(data_catalog)
            files[prefix + "files/" + path] = out
        for n, data in src.items():
            if n.startswith("overlays/" + family + "/"):
                files[prefix + "overlay/" + n.split("/", 2)[2]] = data
    files["setup/profiles.json"] = encode(entries)
    files["setup/build.json"] = encode(
        {"candidate": LOCK["candidate"], "lock": digest(ROOT / "versions.lock.json")}
    )
    return files


def pack(items):
    buf = io.BytesIO()
    used = set()
    with ZipFile(buf, "w") as z:
        for n, data in sorted(items.items()):
            safe(n)
            require(n.casefold() not in used, n)
            used.add(n.casefold())
            z.writestr(
                ZipInfo(n),
                data,
                ZIP_STORED if n.endswith(".zip") else ZIP_DEFLATED,
                compresslevel=3,
            )
    return buf.getvalue()


def build(cache):
    files = render(cache)
    outer = {n: v for n, v in files.items() if not component(n)}
    for group in ("cloak", "dave", "ocr", "yolo"):
        outer["setup/optional/" + group + ".zip"] = pack(
            {n: v for n, v in files.items() if component(n) == group}
        )
    return pack(outer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = build(args.cache)
    with args.output.open("xb") as handle:
        handle.write(data)
    print(digest(args.output))
