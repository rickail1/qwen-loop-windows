"""Per-installation attachment tool settings shared by Strata and Jan."""

import json
from threading import Lock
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


# Only expose tool IDs owned by this service, never paths, prompts or other chat data.
_jobs = {}
_job_lock = Lock()


def workload_snapshot(svc):
    with _job_lock:
        jobs = [dict(job) for job in _jobs.values()]
    with svc.status_lock:
        return dict(sampled_at=time.strftime("%Y-%m-%d %H:%M:%S %z"),
                    attachment_jobs=jobs, running=len(svc.live_reqs) or int(bool(svc.status.get("busy"))),
                    queued=svc.status.get("queued",0), slots=max(1,int(getattr(svc.engine,"batch",0) or 0)))


def workload_note(snapshot):
    running, queued, slots = (snapshot[k] for k in ("running","queued","slots"))
    jobs = snapshot["attachment_jobs"]
    if not (running or queued or jobs):
        return ""
    capacity = ("当时没有空闲推理槽，新请求需要等槽位释放。" if running>=slots else "")
    tasks = ("本服务当时正在实际执行的附件任务："+"、".join(j["name"] for j in jobs)+"。" if jobs else "")
    return (f"历史采样 {snapshot['sampled_at']}（本请求入队前，回答时已过期）：{tasks}"
            f"总推理槽位 {slots}，其他推理请求正在运行 {running}，排队 {queued}。{capacity}"
            "本机请求共享推理资源，共用槽位可能增加等待时间或拖慢后续步骤。"
            "任务跨步骤可能暂不使用模型。仅在相关时用日常语言解释对用户的影响，"
            "当前状态须重新查询，无法保证任务持续执行或互不影响，也不推测归属、完成情况、暂停能力或剩余时间。")



@contextmanager
def tool_activity(tool, *, inference=None):
    entry = next((item for item in catalog() if item["id"] == tool and item.get("runtime") == "job"),None)
    if not entry:
        yield lambda *args: None
        return
    activity = STATE.parent / "activity"
    marker = activity / (uuid4().hex + ".json")
    temporary = marker.with_suffix(".tmp")
    job = {"name":entry.get("name") or tool}
    if inference:
        job["与聊天共享推理槽的步骤"] = inference
    next_update = 0
    def refresh(saved=None,total=None):
        nonlocal next_update
        if saved is not None:
            with _job_lock:
                job.update(saved_pages=int(saved),total_pages=int(total))
        if time.monotonic()<next_update:
            return
        next_update = time.monotonic()+60
        try:
            activity.mkdir(parents=True,exist_ok=True)
            tools = [tool,*entry.get("requires",[])]
            temporary.write_text(json.dumps({"pid":os.getpid(),"tools":tools,"expires":int(time.time())+180}),encoding="utf-8")
            temporary.replace(marker)
        except OSError:
            pass
    refresh()
    with _job_lock:
        _jobs[marker] = job
    try:
        yield refresh
    finally:
        with _job_lock:
            _jobs.pop(marker,None)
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


def attachment_status():
    disabled = disabled_tools()
    entries = {item["id"]:item for item in catalog()}
    root = STATE.parent.parent.resolve()
    def installed(path):
        target = (root / path).resolve()
        return target.is_relative_to(root) and target.is_file()

    states = {}
    for name in (*ATTACHMENT_TOOL.values(), "manga", "omni"):
        entry = entries.get(name)
        if not entry:
            status = "未安装"
        elif name in disabled:
            status = "已停用"
        elif any(not installed(path) for path in entry.get("requiresFiles", [])):
            status = "缺少文件"
        else:
            status = "可用"
        states[name] = status
    if states["paddleocr"] != "可用" and states["pp-structure"] == "可用":
        states["pp-structure"] = "依赖不可用"
    return states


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
