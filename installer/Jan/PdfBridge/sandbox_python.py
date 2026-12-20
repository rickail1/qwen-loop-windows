"""Prepare a self-contained interpreter for the Jan AppContainer."""
from pathlib import Path
import sys
import shutil
import zipfile

def prepare(dest):
    base=Path(sys.executable).parent
    version=f"python{sys.version_info.major}{sys.version_info.minor}"
    dest.mkdir()
    for name in ("python.exe","python3.dll",version+".dll","vcruntime140.dll","vcruntime140_1.dll","LICENSE.txt"):
        shutil.copyfile(base/name,dest/name)
    for path in (base/"DLLs").iterdir():
        if path.suffix in (".dll",".pyd"):
            shutil.copyfile(path,dest/path.name)
    lib=base/"Lib"
    with zipfile.ZipFile(dest/(version+".zip"),"w",zipfile.ZIP_DEFLATED) as archive:
        for path in lib.glob("*.py"):
            archive.write(path,path.name)
        for pkg in lib.iterdir():
            if (pkg/"__init__.py").is_file() and pkg.name not in ("test","idlelib","tkinter"):
                for path in pkg.rglob("*.py"):
                    archive.write(path,path.relative_to(lib))
    shutil.copytree(lib/"site-packages/PIL",dest/"PIL",ignore=shutil.ignore_patterns("__pycache__"))
    (dest/(version+"._pth")).write_text(version+".zip\n.\n",encoding="ascii")

if __name__=="__main__":
    prepare(Path(sys.argv[1]))

