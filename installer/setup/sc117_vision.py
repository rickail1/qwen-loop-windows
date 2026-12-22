"""Prepare the existing SC117 weights for the unified CUDA engine."""
import sys


def configure_strata(root, engine, spec, tier, context, kv, vision, loop):
    control = root / "strata/control-0.2.29"
    sys.path.insert(0, str(control))
    from strata_control import qwen4_family as family
    from setup import qwen4_main_prepare

    models = root / "models"
    source = models / spec["file"]
    ple = models / "Qwen4-35B-A3B-PLE-Q4.gguf"
    picture = models / "Qwen4-35B-A3B-Vision.strata" if vision else None
    paths = family.main_paths(root / "strata/sc117-prepared", tier)
    tokens = {name: models / "tokenizer" / name for name in family.HF_DIR_LAYOUT}
    result = qwen4_main_prepare(paths, source, ple, tokens, vision_strata=picture, build=tier)
    if not result["ok"] or (vision and not result["vision_ok"]):
        raise RuntimeError(result.get("message") or "SC117 conversion failed")
    runtime = root / "strata/engine-0.1.77"
    args = family.main_engine_args(paths, ple, ctx=context, kv=kv, vision=vision,
                                   loop=engine["qwen4_loop"] if loop else None,
                                   build=tier, backend="cuda")
    engine.update(exe=str(runtime / "strata.exe"), args=args,
                  tokenizer=str(paths["pack"] / "tokenizer"), env=dict(family.MAIN_ENV))
    if vision:
        engine["vision"] = family.main_vision_section(
            runtime / "strata-vision.exe", paths, 1024, gpu=False)
