"""Per-installation attachment tool settings shared by Strata and Jan."""

import json
import os
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

STATE = Path(__file__).resolve().parents[3] / "Plugins" / "tool-state.json"
ATTACHMENT_TOOL = {
    "count":"dave", "detect":"yoloe", "photo":"paddleocr", "photo-layout":"pp-structure",
}


def catalog():
    try:
        data = json.loads((STATE.parent / "tool-catalog.json").read_text(encoding="utf-8-sig"))
        return [tool for tool in data["tools"] if isinstance(tool,dict) and isinstance(tool.get("id"),str)]
    except (OSError,ValueError,KeyError,TypeError):
        return []


def plugin_path(relative):
    if not isinstance(relative,str):
        raise ValueError("Plugin path must be relative to the Qwen installation.")
    base = STATE.parent.resolve()
    resolved = (base.parent / relative).resolve()
    if not resolved.is_relative_to(base):
        raise ValueError("Plugin path must stay inside Plugins.")
    return resolved


def plugin_directory(tool,fallback):
    entry = next((entry for entry in catalog() if entry["id"]==tool),None)
    return plugin_path(entry["directory"] if entry else fallback)


def attachment_command(kind,local_pdf):
    tool = ATTACHMENT_TOOL[kind]
    entry = next((entry for entry in catalog() if entry["id"]==tool),None)
    if not entry or not isinstance(entry.get("worker"),dict):
        raise ValueError(f"No worker configured for {tool}")
    worker = entry["worker"]
    paths = [plugin_path(worker.get(key)) for key in ("python","script")]
    if any(not item.is_file() for item in paths):
        raise ValueError(f"Missing worker files for {tool}")
    if kind == "photo-layout":
        paths.append(local_pdf)
    return [str(item) for item in paths]


@contextmanager
def tool_activity(tool):
    entry = next((item for item in catalog() if item["id"] == tool and item.get("runtime") == "job"),None)
    if not entry:
        yield
        return
    activity = STATE.parent / "activity"
    marker = activity / (uuid4().hex + ".json")
    temporary = marker.with_suffix(".tmp")
    try:
        activity.mkdir(parents=True,exist_ok=True)
        tools = [tool,*entry.get("requires",[])]
        temporary.write_text(json.dumps({"pid":os.getpid(),"tools":tools,"expires":int(time.time())+180}),encoding="utf-8")
        temporary.replace(marker)
    except OSError:
        pass
    try:
        yield
    finally:
        for path in (marker,temporary):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


def disabled_tools():
    try:
        state = json.loads(STATE.read_text(encoding="utf-8-sig"))
        if state.get("schemaVersion") != 1 or not isinstance(state.get("disabled"),list):
            return frozenset()
        configured = [tool for tool in catalog() if tool.get("toggle")]
        allowed = {tool["id"] for tool in configured}
        disabled = {item for item in state["disabled"] if isinstance(item,str) and item in allowed}
    except (OSError,ValueError,AttributeError):
        return frozenset()
    disabled.update(set(ATTACHMENT_TOOL.values()) - allowed)
    for _ in configured:
        before = len(disabled)
        for tool in configured:
            if any(dep in disabled for dep in tool.get("requires",[])):
                disabled.add(tool["id"])
        if len(disabled) == before:
            break
    return frozenset(disabled)


def picture_plan(plan, disabled):
    result = dict(plan)
    if plan["ocr"] == "layout" and "pp-structure" in disabled:
        result["ocr"] = "text"
        result["vision"] = True
    if result["ocr"] == "text" and "paddleocr" in disabled:
        result.update(ocr="none",vision=True)
    if plan["detection"] == "count" and "dave" in disabled:
        result["detection"] = "labels" if plan["labels"] else "automatic"
    if result["detection"] in ("labels","reference","automatic") and "yoloe" in disabled:
        result.update(detection="none",vision=True)
    return result
