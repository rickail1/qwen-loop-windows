"""Apply settings to the portable engine profile and Jan's local provider."""

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXTS = (8192, 16384, 32768, 65536, 131072, 262144, 393216, 524288, 786432, 1048576)
KV_FORMATS = ("fp16", "int8", "fp8", "k8v4", "q4_0")
DEFAULTS = {"context": 8192, "kv": "int8", "cloak": False}
CLOAK_NAME = "Qwen CloakBrowser"
PYTHON = ROOT / "strata/control-0.2.29/python/python.exe"


def read_json(path, default=None):
    if default is not None and not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    stage = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        stage.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(stage, path)
    finally:
        stage.unlink(missing_ok=True)


def portable(value):
    if isinstance(value, str):
        return value.replace("@QWEN_ROOT@", str(ROOT))
    if isinstance(value, list):
        return [portable(item) for item in value]
    if isinstance(value, dict):
        return {key: portable(item) for key, item in value.items()}
    return value


def apply_reserves(engine, author, plan):
    args = engine["args"]
    vram, ram = plan.get("vramMiB"), plan.get("ramMiB")
    if any(type(v) is not int or not 0 <= v <= 2147483647 for v in (vram, ram)):
        raise ValueError("请重新运行 Install.cmd，选择预留显存和系统内存。")
    if author == "SC117":
        flags = {"--vram-reserve": vram, "--ram-reserve-mib": ram}
    elif author == "DealignAI":
        flags = {"--vram-reserve-mib": vram, "--ram-keep-gib": ram / 1024,
                 "--conversation-cache-min-free-mib": ram}
    else:
        raise ValueError(author)
    # Strata otherwise treats 512 MiB as its own Windows default and raises it.
    engine["user_args"] = [item for k, v in flags.items() for item in (k, str(v))]
    for flag, value in flags.items():
        if flag in args:
            args[args.index(flag) + 1] = str(value)
        else:
            args.extend([flag, str(value)])


def apply(selection):
    context, kv, cloak = (selection[name] for name in DEFAULTS)
    tier = (ROOT / "setup/model-tier.txt").read_text(encoding="utf-8-sig").strip()
    spec = read_json(ROOT / "setup/downloads.json")["tiers"][tier]
    author = spec["author"]
    template = (ROOT / "setup/qwen-config.json").read_text(encoding="utf-8-sig")
    engine = portable(json.loads(template.replace("@TIER@", tier).replace("@tier@", tier.lower())))
    from sc117_vision import prepare_picture_requests
    if author == "SC117":
        prepare_picture_requests(ROOT)
    plan = read_json(ROOT / "setup/install-options.json")
    if author == "DealignAI":
        from dealign_gguf import configure_gguf
        configure_gguf(ROOT, engine, spec, tier, context, kv, plan["vision"])
    else:
        # The native Strata server expects its converted vocabulary, merges and token types.
        control = ROOT / "strata/control-0.2.29"
        prepared = ROOT / "strata/sc117-prepared"
        tokenizer = prepared / "tokenizer"
        if not tokenizer.exists():
            import sys
            import tempfile
            sys.path.insert(0, str(control / "tools"))
            sys.path.insert(0, str(control))
            import strata_tokenizer
            from strata_control import qwen4_family
            prepared.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=prepared) as stage:
                strata_tokenizer.extract_hf(ROOT / "models/tokenizer", stage, pre=qwen4_family.TOKENIZER_PRE)
                (Path(stage) / "tokenizer").rename(tokenizer)
        engine["tokenizer"] = str(tokenizer)
    # Register the verified engine where Strata discovers native-pack capabilities.
    import shutil
    import tempfile
    component_parent = ROOT / "strata/components/shapes/q4_lite/engine"
    component = component_parent / "0.1.77"
    if not component.exists():
        component_parent.mkdir(parents=True, exist_ok=True)
        def link_or_copy(src, dst):
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
        with tempfile.TemporaryDirectory(dir=component_parent) as stage:
            staged = Path(stage) / "component"
            shutil.copytree(ROOT / "strata/engine-0.1.77", staged, copy_function=link_or_copy)
            staged.rename(component)
    args = engine["args"]
    apply_reserves(engine, author, plan)
    if not plan["loop"]:
        engine.pop("qwen4_loop", None)
    if author == "SC117" and not plan["vision"]:
        index = args.index("--vision")
        del args[index:index+2]

    if author == "SC117":
        args[args.index("--max-ctx") + 1] = str(context)
        args[args.index("--kv") + 1] = kv
    profile = portable(read_json(ROOT / "setup/strata-profile.json"))
    settings_path = ROOT / "Jan/Data/settings.json"
    settings = read_json(settings_path)
    settings.setdefault("setting-chat-shell", json.dumps({"state": {"shellEnabled": True}, "version": 0}))
    store = json.loads(settings["model-provider"])
    state = store["state"]

    def update_model(model):
        suffix = "1M" if context == 1048576 else f"{context // 1024}K"
        model["displayName"] = f"Qwen4-35B-A3B · {author} {tier}{' · Loop' if plan['loop'] else ''} · {suffix}"
        model["description"] = f"本机 Strata · {context:,} tokens · {kv.upper()} KV"
        settings = model["settings"]
        settings.setdefault("ctx_len", {"key": "ctx_len", "controller_type": "input"})
        for name in ("ctx_len", "max_context_tokens"):
            settings.setdefault(name, {}).setdefault("controller_props", {})["value"] = context

    local = next(item for item in state["providers"] if item["provider"] == "qwen-local")
    model = next(item for item in local["models"] if (item["id"] == "sc117-pending" or item["id"].startswith("qwen4-35b-a3b-")))
    model["id"] = engine["model_name"]
    update_model(model)
    selected = state.get("selectedModel")
    if state.get("selectedProvider") == "qwen-local" and selected and (selected.get("id") == "sc117-pending" or selected.get("id", "").startswith("qwen4-35b-a3b-")):
        selected["id"] = model["id"]
        update_model(selected)
    settings["model-provider"] = json.dumps(store, ensure_ascii=False)
    mcp_path = ROOT / "Jan/Data/mcp_config.json"
    mcp_config = read_json(mcp_path, {})
    servers = mcp_config.setdefault("mcpServers", {})
    servers[CLOAK_NAME] = {
        "command": str(PYTHON),
        "args": [str(ROOT / "Plugins/QwenWeb/safe_browser.py")],
        "env": {"QWEN_JAN_PROGRESS": "1", "PYTHONUTF8": "1",
                "QWEN_CRAWL4AI": "1" if plan.get("crawl", False) else "0"},
        "active": cloak,
    }

    if not plan["cloak"]:
        servers.pop(CLOAK_NAME, None)
    developer_name = "Qwen Developer Tools"
    if any(plan.get(name, False) for name in ("context7", "serena", "jadx")):
        previous = servers.get(developer_name, {})
        servers[developer_name] = {
            "command": str(ROOT / "Plugins/JanDevTools/env/Scripts/python.exe"),
            "args": ["-B", str(ROOT / "Plugins/JanDevTools/server.py")],
            "env": {**previous.get("env", {}), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
            "active": previous.get("active", True),
        }
    else:
        servers.pop(developer_name, None)
    catalog = read_json(ROOT / "setup/all-tools.json")
    catalog["installation"]["modelId"] = engine["model_name"]
    catalog["tools"] = [tool for tool in catalog["tools"]
                        if not tool.get("feature") or plan.get(tool["feature"], False)]
    if author == "DealignAI":
        for tool in catalog["tools"]:
            if tool["id"] == "vision":
                tool["caller"] = "DealignAI 的独立视觉编码器会在发图时加载，可从此处释放。"
                tool["requiresFiles"] = ["Plugins/QwenWeb/sc117.json", "strata/engine-0.1.77/strata-vision.exe",
                                         "models/mmproj-Qwen4-35B-A3B-BF16.gguf"]
    write_json(ROOT / "Plugins/tool-catalog.json",catalog)
    write_json(Path(profile["source_config"]), engine)
    write_json(ROOT / "strata/profiles/jan-qwen-loop.json", profile)
    write_json(settings_path, settings)
    write_json(mcp_path, mcp_config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=int, choices=CONTEXTS)
    parser.add_argument("--kv", choices=KV_FORMATS)
    parser.add_argument("--cloak", choices=("on", "off"))
    options = parser.parse_args()
    path = ROOT / "setup/user-settings.json"
    selection = DEFAULTS | read_json(path, {})
    mcp = read_json(ROOT / "Jan/Data/mcp_config.json", {})
    existing = mcp.get("mcpServers", {}).get(CLOAK_NAME)
    if existing is not None:
        selection["cloak"] = existing.get("active", False)
    if options.context is not None:
        selection["context"] = options.context
    if options.kv is not None:
        selection["kv"] = options.kv
    if options.cloak is not None:
        selection["cloak"] = options.cloak == "on"
    if selection["context"] not in CONTEXTS or selection["kv"] not in KV_FORMATS:
        parser.error("The saved context size or KV format is unsupported.")
    apply(selection)
    write_json(path, selection)


if __name__ == "__main__":
    main()
