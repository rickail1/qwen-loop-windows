"""Build with Python 3.11+ and the project's unmodified preview.2 Windows ZIP."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


def component(name):
    for prefix, group in (("Plugins/DAVE/", "dave"), ("Plugins/PaddleOCR/", "ocr"),
                          ("Plugins/YOLOE/", "yolo"), ("Plugins/Crawl4AI/", "cloak"), ("Plugins/QwenWeb/lib/", "cloak"),
                          ("Plugins/QwenWeb/node_modules/playwright/", "cloak"),
                          ("Plugins/QwenWeb/node_modules/@playwright/", "cloak")):
        if name.startswith(prefix):
            return group
    if name in ("Plugins/QwenWeb/safe_browser.py", "Plugins/QwenWeb/browser_session.py",
                "Plugins/QwenWeb/cloak_cli.py"):
        return "cloak"


def build(base_path, output_path):
    with base_path.open("rb") as base_file:
        digest = hashlib.file_digest(base_file, "sha256").hexdigest()
    if digest != "70e81c9a5583ccb11419a0b13ab69efcfe3e0d5f6ace7737445d5df7603db9f2":
        raise ValueError("Expected the v0.1.0-preview.2 Windows installer ZIP")
    source = Path(__file__).resolve().parent / "installer"
    overrides = {p.relative_to(source).as_posix(): p for p in source.rglob("*") if p.is_file()}
    with ZipFile(base_path) as base, ZipFile(output_path, "x", ZIP_DEFLATED, compresslevel=3) as archive:
        names = set(base.namelist()) | overrides.keys()
        names.difference_update({"setup/Prepare.py", "Jan/PdfBridge/tool-inventory.js"})
        for group in (None, "cloak", "dave", "ocr", "yolo"):
            buffer = io.BytesIO() if group else None
            target = ZipFile(buffer, "w", ZIP_DEFLATED, compresslevel=3) if group else archive
            try:
                for name in sorted(n for n in names if component(n) == group):
                    data = overrides[name].read_bytes() if name in overrides else base.read(name)
                    target.writestr(name, data)
            finally:
                if group:
                    target.close()
            if group:
                archive.writestr(f"setup/optional/{group}.zip", buffer.getvalue(), ZIP_STORED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_zip", type=Path)
    parser.add_argument("output_zip", type=Path, help="a new, unused path")
    args = parser.parse_args()
    build(args.preview_zip, args.output_zip)
