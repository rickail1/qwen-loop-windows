"""Run the bundled CloakBrowser wrapper's own license setup command."""

import runpy
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
sys.argv[1:] = ["login"]
runpy.run_module("cloakbrowser", run_name="__main__")
