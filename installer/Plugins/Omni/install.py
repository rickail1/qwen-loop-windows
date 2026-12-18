"""Install the optional offline engine using the bundled Python and uv."""
from pathlib import Path
import json
import hashlib
import subprocess
import sys
import zipfile
import shutil

base = Path(__file__).resolve().parent
root = base.parents[1]
runtime = base / "env/Scripts/python.exe"
comfy = base / "ComfyUI-0.39.0"


def fetch(spec):
    dest = base / spec["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    source = dest if dest.exists() else dest.with_suffix(".part")
    if not source.exists() or source.stat().st_size != spec["bytes"]:
        if source == dest:
            raise ValueError(f"Unexpected file size: {dest}")
        subprocess.run(["curl.exe", "--fail", "--location", "--proto", "=https",
                        "--retry", "3", "-C", "-", "-o", str(source), spec["url"]], check=True)
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != spec["sha256"]:
            raise ValueError(f"Checksum mismatch: {source}")
    if source != dest:
        source.rename(dest)
    return dest


def install():
    specs = json.loads((root/"setup/downloads.json").read_text("utf-8-sig"))["omni"]
    archive = fetch(specs[0])
    if not (comfy/"main.py").exists():
        with zipfile.ZipFile(archive) as z:
            z.extractall(base)
    if not runtime.exists():
        subprocess.run([sys.executable,"-m","venv","--without-pip",str(base/"env")],check=True)
    args = [str(root/"Jan/App/uv.exe"),"--no-config","pip","install","--python",str(runtime),
            "--no-deps","--only-binary",":all:","-r",str(base/"locked.txt")]
    if "--web" in sys.argv:
        args.extend(["-r",str(base/"web.txt")])
    subprocess.run(args,check=True)
    for spec in specs[1:]:
        fetch(spec)
    subprocess.run([str(runtime),"-X","utf8","-c","import draw; assert draw.torch.cuda.is_available()"],cwd=base,check=True)
    if "--web" in sys.argv:
        folder = comfy/"user/default/workflows"
        folder.mkdir(parents=True,exist_ok=True)
        if not (folder/"Omni.json").exists():
            shutil.copyfile(base/"Omni.json",folder/"Omni.json")
    (base/"ready").write_text("web" if "--web" in sys.argv else "core")


if __name__ == "__main__":
    install()
