import asyncio
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("Plugins/JanDevTools").resolve()))
import server


async def run():
    if "serena" in sys.argv:
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "pyproject.toml").write_text(
                '[project]\nname="symbol-check"\nversion="0.1"\n'
            )
            (p / "one.py").write_text("def double_value(x):\n    return x*2\n")
            (p / "two.py").write_text(
                "from one import double_value\nresult=double_value(21)\n"
            )
            result = await server.serena_code_lookup(
                folder, "references", "one.py", "double_value"
            )
            if "two.py" not in result:
                raise ValueError(result[:300])
            print("Serena references OK")
    if "jadx" in sys.argv:
        for view in ("summary", "manifest"):
            result = await server.jadx_apk_info(
                sys.argv[sys.argv.index("jadx") + 1], view
            )
            if "io.appium.android.apis" not in result or "28" not in result:
                raise ValueError(view)
        print("ApiDemos package and SDK OK")


asyncio.run(run())
