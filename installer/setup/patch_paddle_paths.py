"""Adapt the pinned PaddleX CPU model loader to Unicode Windows paths."""

from pathlib import Path
import os


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / (
    "Plugins/PaddleOCR/runtime/Lib/site-packages/paddlex/inference/"
    "models/runners/paddle_static/runner.py"
)
MARKER = "# Qwen Loop: use relative filenames for the native Windows loader."


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError(f"Unexpected PaddleX runner, could not patch {old.strip()!r}")
    return source.replace(old, new)


def main():
    source = RUNNER.read_text(encoding="utf-8")
    if MARKER in source:
        return
    source = replace_once(source, "from os import PathLike\n",
                          "from contextlib import chdir\nfrom os import PathLike, name as platform_name\n")
    source = replace_once(
        source,
        '        model_file, params_file = model_paths["paddle"]\n\n',
        '        model_file, params_file = model_paths["paddle"]\n'
        "        model_root = None\n\n",
    )
    source = replace_once(
        source,
        '            config = paddle_inference.Config(str(model_file), str(params_file))\n'
        '            if self._config["device_type"] == "gpu":\n',
        f"            {MARKER}\n"
        '            if (platform_name == "nt" and self._config["device_type"] == "cpu"\n'
        "                    and not str(model_file).isascii() and model_file.parent == params_file.parent):\n"
        "                model_root = model_file.parent\n"
        "                with chdir(model_root):\n"
        "                    config = paddle_inference.Config(model_file.name, params_file.name)\n"
        "            else:\n"
        "                config = paddle_inference.Config(str(model_file), str(params_file))\n"
        '            if self._config["device_type"] == "gpu":\n',
    )
    source = replace_once(
        source,
        "        predictor = paddle_inference.create_predictor(config)\n\n        return predictor\n",
        "        if model_root is not None:\n"
        "            with chdir(model_root):\n"
        "                return paddle_inference.create_predictor(config)\n"
        "        return paddle_inference.create_predictor(config)\n",
    )
    compile(source, str(RUNNER), "exec")
    pending = RUNNER.with_suffix(".patched")
    pending.write_text(source, encoding="utf-8")
    os.replace(pending, RUNNER)


if __name__ == "__main__":
    main()
