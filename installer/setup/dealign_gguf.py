"""Prepare each GGUF independently using the converters shipped with Strata."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def configure_gguf(root, engine, spec, tier, context, kv, vision):
    control = root / "strata/control-0.2.29"
    sys.path.insert(0, str(control))
    from strata_control import qwen4_family as family

    prepared = root / "strata/prepared-dealignai" / tier
    prepared.mkdir(parents=True, exist_ok=True)
    source = root / "models" / spec["file"]
    trunk = prepared / "trunk.gguf"
    pack = prepared / "pack"
    if not trunk.is_file():
        print(f"Preparing {tier} for Strata...", flush=True)
        pending = prepared / "trunk.partial.gguf"
        subprocess.run([sys.executable, str(control / "tools/qwen4_split_gguf.py"),
                        "--gguf", str(source), "--out", str(pending)], check=True)
        os.replace(pending, trunk)
    if not pack.exists():
        with tempfile.TemporaryDirectory(dir=prepared) as stage:
            staged = Path(stage) / "pack"
            subprocess.run([sys.executable, str(control / "tools/iq_pack.py"),
                            "--gguf", str(trunk), "--out", str(staged), "--compat-bf16"], check=True)
            for file in ("native_experts.txt", "tokenizer/vocab.json", "tokenizer/merges.txt",
                         "tokenizer/token_type.json"):
                if not (staged / file).is_file():
                    raise RuntimeError(f"Strata pack is missing {file}")
            staged.rename(pack)
    profile = prepared / family.GGUF_PROFILE_FILE
    if not profile.exists():
        pending = profile.with_suffix(".tmp")
        family.write_uniform_profile(pending)
        os.replace(pending, profile)
    arguments = family.gguf_engine_args(trunk, source, pack=pack, profile=profile,
                                        ctx=context, kv=kv, backend="cuda")
    if context >= 65536:
        arguments += ["--kv-resident", "32768"]
    engine.update(exe=str(root / "strata/engine-0.1.77/strata.exe"),
                  args=arguments + ["--ple-io", "mmap"],
                  tokenizer=str(pack / "tokenizer"), log=str(root / "logs/dealignai-engine.log"),
                  env={"STRATA_UNBUFFERED_LOAD": "1"})
    if vision:
        engine["vision"] = {"exe": str(root / "strata/engine-0.1.77/strata-vision.exe"),
                                "mmproj": str(root / "models/mmproj-Qwen4-35B-A3B-BF16.gguf"),
                                "model": str(trunk), "gpu": False, "max_tokens": 1024, "threads": 8,
                                "elastic": True, "elastic_idle_s": 30}
