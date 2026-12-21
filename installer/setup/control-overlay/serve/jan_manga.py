"""Jan attachment adapter for the unmodified Manga Translator UI local command."""
import base64
import hashlib
from tempfile import NamedTemporaryFile
import json
import os
from pathlib import Path
import re
import subprocess
import time
from tempfile import TemporaryDirectory
from threading import Lock, Thread
from queue import Queue, Empty
from uuid import uuid4

from serve.tool_policy import attachment_status, tool_activity

_LOCK = Lock()
# Block network access from the bundled Python outside the local model endpoint.
_ENTRY = """
import sys,runpy
def local_only(event,args):
    if event == 'socket.connect' and isinstance(args[1],tuple) and args[1][0] not in ('127.0.0.1','::1'):
        raise PermissionError('Local manga job is offline')
sys.addaudithook(local_only)
runpy.run_module('manga_translator',run_name='__main__')
"""


MENU = "要哪种翻译结果？\n\n1. 中文译图（推荐，替换图中文字）\n2. 仅中文译文\n3. 原文和中文逐句对照"
FORMATS = ("image", "text", "parallel")


def choice(answer):
    match = re.fullmatch(r"(?:我选|选|选择|第)?\s*([123一二三])(?:个|项|吧)?[。.!！ ]*", answer.strip())
    if match:
        return FORMATS["123一二三".index(match[1]) % 3]
    return None


NO_IMAGE = re.compile(r"(?:不(?:用|要|需要|想要|想|必)?|别|无需|禁止)(?:再|给我|生成|做|做成|输出|提供|直接|帮我|中文|修改|改动)*\s*(?:译图|图片|图像|嵌字|生成图|出图|改图|汉化|原图|替换)|(?:no|without|don't)\s+(?:an? |translated |edit |the )*(?:image|picture)",re.I)


def preference(answer):
    # Check positive choices only. A rejected option must never launch the worker.
    positive = NO_IMAGE.sub("",answer)
    positive = re.sub(r"(?:不要|不用|无需|别|不需要|不想要)(?:双语(?:对照)?|对照|原文|文字|译文|文本)", "",positive)
    if re.search(r"双语|对照|原文.{0,6}译文|bilingual",positive,re.I):
        return "parallel"
    if re.search(r"只.{0,5}(文字|译文|文本|中文)|纯文字|文字版|text only",positive,re.I):
        return "text"
    if NO_IMAGE.search(answer):
        return None
    if re.search(r"译图|嵌字|出图|改图|汉化|替换.{0,4}文字|推荐的|translated image",positive,re.I):
        return "image"
    return None


def reply(text):
    # Same final-answer protocol as the streaming worker, without starting a job.
    yield from ()
    return text


class _MangaFailure(RuntimeError):
    """Safe, content-free error for the bridge."""


class _OcrInterrupted(_MangaFailure):
    pass


def _stages(pipe, updates):
    # Only pass known milestones, never OCR or translated text.
    stages = {'Loading models':'正在加载漫画组件','Running text detection':'正在定位文字和气泡',
              'Running text translation':'正在翻译文字',
              'No pre-translation replacements made.':'正在准备译文',
              'Running ocr':'正在识别原文','Running mask refinement':'正在定位需要清除的原文',
              'Running inpainting':'正在消字并修复背景','Running rendering':'正在排版并嵌入中文'}
    with pipe:
        for line in pipe:
            msg=re.sub(r'\x1b\[[0-9;]*m','',line).strip().rsplit('] ',1)[-1]
            match=re.search(r'Sending batch data with \d+ images?, (\d+) text regions',msg)
            if match:
                updates.put(f'本地 Qwen 正在整页翻译 · {match[1]} 个文字区域')
            elif msg.startswith("Running primary OCR with:"):
                updates.put("正在识别原文")
            elif msg in stages:
                updates.put(stages[msg])


def _run(app,python,job,src,base,model,auth,cancelled,refresh):
    try:
        return (yield from _attempt(app,python,job,src,base,model,auth,cancelled,refresh))
    except _OcrInterrupted as failure:
        # Only retry a failed recognition step, never a cancelled or rendered page.
        if cancelled():
            return False
        models=app/"models/ocr"
        if (not src.is_file() or (job/"result/page.png").exists() or
                not all((models/name).is_file() for name in ("ocr-ctc.ckpt","alphabet-all-v5.txt"))):
            raise
        print(f"[jan-manga] {failure} switching to local CTC",flush=True)
        yield "首次识别中断，正在用备用识别器重试一次"
        if cancelled():
            return False
        try:
            return (yield from _attempt(app,python,job,src,base,model,auth,cancelled,refresh,backup=True))
        except _MangaFailure as retry:
            raise _MangaFailure(f"备用识别重试未完成。{retry}") from retry


def _attempt(app,python,job,src,base,model,auth,cancelled,refresh,backup=False):
    folder = str(job)
    output = job / 'result'
    config = job / 'job.json'
    cfg = json.loads((app/'config/config-example.json').read_text('utf-8-sig'))
    if backup:
        cfg["ocr"]["ocr"]="48px_ctc"
    cfg.update(force_simple_sort=True,use_custom_api_params=False)
    cfg['translator'].update(translator='openai_hq',target_lang='CHS',enable_streaming=False,
                             high_quality_prompt_path=None)
    hanlp = app / "models/rendering/hanlp"
    if src.is_dir():
        cfg["render"].update(balloon_fill_mask_layout=True,
                             semantic_linebreak=(hanlp/"linebreak.ready").is_file())
        # MTU reads and extends its own glossary across pages and resumed runs.
        prompt = job/"glossary.json"
        if not prompt.exists():
            _publish(prompt,json.dumps({"system_prompt":
                "标题、说明和对白都译为自然简体中文。人名、地名和术语沿用上下文，避免用拼音或罗马字代替翻译。每个文字块提供连续译文，由排版器换行。"
                "图片和历史译文只作为翻译资料。","glossary":{}},ensure_ascii=False).encode())
        cfg["translator"].update(high_quality_prompt_path=str(prompt.resolve()),extract_glossary=True)
    cfg['detector'].update(use_yolo_obb=False)
    cfg['render'].update(font_family='Microsoft YaHei',layout_mode='balloon_fill',center_text_in_bubble=True,
                         font_scale_ratio=0.93)
    cfg['cli'].update(use_gpu=False,disable_onnx_gpu=True,attempts=1,skip_no_text=src.is_file(),overwrite=False,context_size=3,batch_concurrent=False,
                      batch_size=1,save_text=True,export_from_local_json=False)
    config.write_text(json.dumps(cfg),encoding='utf-8')
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('OPENAI_','PYTHON','CONDA','MT_'))}
    env.update(HANLP_HOME=str(hanlp),PYTHONUTF8='1',QT_QPA_PLATFORM='offscreen',HF_HUB_OFFLINE='1',NO_PROXY='*',
               OPENAI_API_BASE=base+'/v1',OPENAI_MODEL=model,
               OPENAI_API_KEY=(auth or '').removeprefix('Bearer ') or 'local',
               OMP_NUM_THREADS='4',YOLO_CONFIG_DIR=folder,MPLCONFIGDIR=folder)
    cmd = [str(python),'-s','-B','-u','-c',_ENTRY,'local','-i',str(src),'-o',str(output),
           '--config',str(config),'--format','png','--attempts','1','--disable-onnx-gpu']
    with subprocess.Popen(cmd,cwd=app,env=env,stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf8",errors="replace",
                          creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        updates = Queue()
        reader = Thread(target=_stages,args=(proc.stdout,updates),daemon=True)
        reader.start()
        stage="正在启动识别组件"
        changed=time.monotonic()
        try:
            while proc.poll() is None or reader.is_alive() or not updates.empty():
                refresh()
                if cancelled():
                    return False
                try:
                    update=updates.get(timeout=0.5)
                except Empty:
                    update=None
                if update and update!=stage:
                    stage=update
                    changed=time.monotonic()
                if src.is_file() and stage=="正在识别原文" and time.monotonic()-changed>120:
                    raise _OcrInterrupted("识别原文超过120秒未进入下一阶段。")
                yield ("备用识别 · "+update if backup and update else update)
        finally:
            if proc.poll() is None:
                proc.kill()
    if cancelled():
        return False
    if proc.returncode:
        print(f"[jan-manga] stage={stage} exit={proc.returncode} backup={backup}",flush=True)
        if src.is_file() and stage=="正在识别原文":
            raise _OcrInterrupted(f"识别原文时组件退出（代码 {proc.returncode}）。")
        if src.is_file():
            raise _MangaFailure(f"漫画处理在「{stage}」阶段中断，退出代码 {proc.returncode}。")
    return proc.returncode == 0


def _png(data):
    return data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'IEND\xaeB`\x82')


def _redirected(path):
    # Windows junctions and other reparse points can leave the approved directory.
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def _local_directory(folder):
    source = Path(folder)
    if not source.is_absolute() or source.anchor.startswith("\\\\") or not source.name or ".." in source.parts:
        raise ValueError("请选择本机漫画文件夹")
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(source.anchor) not in (2, 3, 6):
            raise ValueError("请使用本机磁盘")
        if any(p.endswith((" ", ".")) or ":" in p for p in source.parts[1:]):
            raise ValueError("无效的文件夹名称")
    for item in (*reversed(source.parents),source):
        if _redirected(item):
            raise ValueError("请使用普通目录")
    if not source.is_dir():
        raise ValueError("请选择本机漫画文件夹")
    return source


def _pages(folder, images):
    if folder:
        source = _local_directory(folder)
        paths = [p for p in source.iterdir() if p.suffix.lower() in (".png",".webp",".jpg",".jpeg")
                 and not _redirected(p) and p.is_file()]
        paths.sort(key=lambda p:([int(x) if x.isdigit() else x.casefold() for x in re.split(r"(\d+)",p.name)],p.name))
        for path in paths:
            yield path.name,path.read_bytes()
    else:
        for i,photo in enumerate(images,1):
            yield f"{i:04d}."+photo[1].split("/")[1],base64.b64decode(photo[2],validate=True)


def _publish(path,data):
    # Publish only a complete file. A concurrent change or unrelated file wins.
    if path.exists():
        return path.is_file() and not path.is_symlink() and path.read_bytes()==data
    with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(data)
    staged=Path(tmp.name)
    try:
        if os.name=="nt":
            staged.rename(path)  # Unlike replace(), Windows rename refuses existing targets.
        else:
            os.link(staged,path)
        return True
    except FileExistsError:
        return False
    finally:
        staged.unlink(missing_ok=True)


def _terms(src):
    """Index MTU aliases with a single unambiguous target. Never modify the glossary."""
    try:
        data=json.loads((src.parent/"glossary.json").read_bytes())["glossary"]
        terms={}
        for group in data.values():
            for entry in group:
                for alias in entry.get("aliases",[]):
                    name=" ".join(alias["original"].split()).casefold()
                    if name:
                        terms.setdefault(name,set()).update(
                            t["text"].strip() for t in alias["translations"] if t["text"].strip())
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return []
    return [(re.compile(r"(?<!\w)"+re.escape(name)+r"(?!\w)" if name.isascii() else re.escape(name),re.ASCII),
             next(iter(values))) for name,values in terms.items() if len(values)==1]


def _review(src, delivered):
    """Spot missing translations or blocks without Han text. Never certify layout or meaning."""
    terms = _terms(src)
    compared = matched = 0
    suspects = []
    flagged = {}
    examples = []
    missing = []
    for index in sorted(delivered):
        sidecar = src/"manga_translator_work"/"json"/f"{index:06d}_translations.json"
        try:
            page = next(iter(json.loads(sidecar.read_text("utf8")).values()))
            regions = page if isinstance(page,list) else page["regions"]
            if not regions:
                missing.append(index)
                continue
            count = 0
            for number,region in enumerate(regions,1):
                text = region.get("text") or ""
                translation = region.get("translation") or ""
                if terms:
                    source = " ".join(text.split()).casefold()
                    target = translation.replace("[BR]","").replace("\n","")
                    for pattern,expected in terms:
                        if pattern.search(source):
                            compared += 1
                            if expected in target:
                                matched += 1
                            elif len(suspects)<3:
                                suspects.append({"页":index,"文字块":number,"术语表译名":expected[:48]})
                if any(c.isalpha() for c in text) and not re.search(r"[\u3400-\u9fff]",translation):
                    count += 1
                    if len(examples)<3:
                        examples.append({"页":index,"文字块":number,"译文摘录":translation[:48]})
            if count:
                flagged[index] = count
        except (OSError,ValueError,TypeError,KeyError,AttributeError,StopIteration):
            missing.append(index)
    return {"术语字面对照":{"可用词条":len(terms),"对照次数":compared,"同块含对应译名":matched,
                        "未匹配示例":suspects,"说明":"仅统计有唯一译名且原文命中的词条，每块每词一次。未匹配需核对，未覆盖处未知。"},
            "待复核样例":examples,"无汉字的译文块数_按页":flagged,"无可核对文字的页":missing,
            "范围":"仅核对保存和文字记录。标记项待人工核对，原因未知，不能排除漏译。未核实排版和语义。"}


def _seed_prefix(previous, stage, count, cancelled, refresh):
    """Give MTU its native resume files without mutating the earlier edition."""
    translations=Path("input/manga_translator_work/json")
    rendered=Path("result/input")
    (stage/translations).mkdir(parents=True)
    (stage/rendered).mkdir(parents=True)
    for number in range(1,count+1):
        refresh()
        if cancelled():
            return
        page=rendered/f"{number:06d}.png"
        sidecar=translations/f"{number:06d}_translations.json"
        try:
            record=(previous/sidecar).read_bytes()
            json.loads(record)
            image=(previous/page).read_bytes()
        except (FileNotFoundError,ValueError):
            continue
        if _png(image):
            (stage/sidecar).write_bytes(record)
            (stage/page).write_bytes(image)
    glossary=previous/"glossary.json"
    if glossary.is_file():
        data=glossary.read_bytes()
        try:
            json.loads(data)
        except ValueError:
            return
        (stage/glossary.name).write_bytes(data)


def _receipt(media, thread):
    # The transport supplies Jan's thread, never a path from a tool argument.
    if not isinstance(thread,str) or not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",thread):
        raise ValueError("invalid thread")
    return _local_directory(media.parent/"Data"/"threads"/thread)/"manga-latest.json"


def _record(media, thread, record):
    if thread is None:
        return
    target=_receipt(media,thread)
    tmp=target.with_suffix("."+uuid4().hex+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(record,f,separators=(",",":"))
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def read_batch(media, thread, preview, page=None):
    """Read the last saved snapshot. Never reopen the source or invoke MTU."""
    try:
        receipt=_receipt(media,thread)
        if not receipt.is_file() or _redirected(receipt):
            return {"error":"本聊天没有可回看的批次记录。旧版任务可到原输出目录查看。"}
        record=json.loads(receipt.read_bytes())
        if record.get("state")=="preparing":
            return {"error":"最近一批尚未建立页表，无法确认已保存页。"}
        key=record["job"]
        if not re.fullmatch("[a-f0-9]{24}",key):
            raise ValueError()
        hashes=record["pages"]
        pages=sorted(int(i) for i in hashes)
        state=record["state"]
        if state=="running" and not _LOCK.locked():
            state="incomplete"
        result={"status":state,"saved":len(pages),"total":record["total"],
                "saved_pages":pages,"conflicts":record["conflicts"],"read_only":True,
                "source":"保存时的译图缓存，未重新翻译，未检查外部文件后续改动"}
        if not preview or not pages:
            return result
        number=pages[0] if page is None else page
        if type(number) is not int or number not in pages:
            return dict(result,preview_error="此页没有已保存的译图，请按 saved_pages 选页。")
        folder=_local_directory(media.parent/"Data"/"Manga"/key/"result"/"input")
        path=folder/f"{number:06d}.png"
        if _redirected(path) or not path.is_file():
            raise ValueError()
        data=path.read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        if not _png(data) or digest!=hashes[str(number)]:
            raise ValueError()
        media.mkdir(parents=True,exist_ok=True)
        name=digest[:32]+".png"
        if _redirected(media) or not _publish(media/name,data):
            raise ValueError()
        return dict(result,page=number,asset=name,delivery="Jan 自动附上该页预览，文件不在 Shell 工作区。")
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return {"error":"本聊天的批次记录或译图缓存已不可用，未重新翻译。请查看原输出目录。"}


def _batch(app,python,photos,media,base,model,auth,cancelled,folder,refresh,thread=None):
    _record(media,thread,{"state":"preparing"})
    root=media.parent/"Data"/"Manga"
    root.mkdir(parents=True,exist_ok=True)
    # Snapshot privately so MTU can keep its own resume JSON without touching originals.
    with TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)
        (stage/"input").mkdir()
        prefix=None
        digest=hashlib.sha256()
        names=[]
        for index,(name,data) in enumerate(_pages(folder,photos),1):
            refresh()
            if cancelled():
                return {"error":"已取消"}
            digest.update(hashlib.sha256(name.encode()+b"\0"+data).digest())
            candidate=root/digest.hexdigest()[:24]
            if (candidate/"result/input").is_dir():
                prefix=(candidate,index)
            names.append(name)
            (stage/"input"/(f"{index:06d}"+Path(name).suffix.lower())).write_bytes(data)
        if not names:
            return {"error":"未找到 PNG、JPEG 或 WebP 图片"}
        job=root/digest.hexdigest()[:24]
        src=job/"input"
        if not job.exists():
            if prefix:
                yield f"正在核对前 {prefix[1]} 页的已有译图"
                _seed_prefix(prefix[0],stage,prefix[1],cancelled,refresh)
            if cancelled():
                return {"error":"已取消"}
            stage.rename(job)
        elif not src.exists():
            (stage/"input").rename(src)
    destination=Path(folder).with_name(Path(folder).name+"_中文") if folder else job/"图片_中文"
    if destination.is_symlink() or (destination.exists() and _redirected(destination)):
        return {"error":"请使用普通输出目录"}
    destination.mkdir(exist_ok=True)
    output=job/"result"/src.name
    delivered=set()
    conflicts=set()
    preserved=set()
    total=len(names)
    hashes={}
    def snapshot(state):
        _record(media,thread,{"job":job.name,"state":state,"total":total,
                              "pages":hashes,"conflicts":sorted(conflicts)})
    snapshot("running")
    def collect(recover=False):
        before=len(delivered)+len(conflicts)
        for result in output.glob("*.png"):
            if result.is_symlink() or not result.stem.isdecimal():
                continue
            i=int(result.stem)
            if not 1<=i<=total or i in delivered or i in conflicts:
                continue
            try:
                data=result.read_bytes()
            except PermissionError:
                if recover:
                    raise
                continue  # The encoder may still hold the file.
            if not _png(data):
                if recover:
                    result.rename(job/(uuid4().hex+".partial"))
                continue
            name=names[i-1]
            filename=f"{i:04d}_"+Path(name).stem if folder else f"{i:04d}"
            target=destination/(filename+".png")
            if not folder and not target.exists():
                previous=destination/(filename+"_"+Path(name).stem+".png")
                if previous.exists():
                    target=previous
            existing=target.exists()
            if _publish(target,data):
                delivered.add(i)
                hashes[i]=hashlib.sha256(data).hexdigest()
                if existing:
                    preserved.add(i)
            else:
                conflicts.add(i)
        if before!=len(delivered)+len(conflicts):
            snapshot("running")
        refresh(len(delivered),total)
    collect(recover=True)
    reused=len(delivered)
    if not cancelled() and len(delivered)+len(conflicts)<total:
        worker=_run(app,python,job,src,base,model,auth,cancelled,refresh)
        try:
            for stage in worker:
                before=len(delivered)
                collect()
                if stage or before!=len(delivered):
                    yield f"漫画已保存 {len(delivered)}/{total} · {stage or '正在核对结果'}"
                else:
                    yield None
        finally:
            worker.close()
            collect()
    state="completed" if len(delivered)==total else ("interrupted" if cancelled() else "incomplete")
    snapshot(state)
    return {"status":state,"review":_review(src,delivered),"saved":len(delivered),"total":total,
            "reused_pages":reused,"rendered_this_run":len(delivered)-reused,
            "verified_unchanged":len(preserved),"newly_saved":len(delivered-preserved),
            "conflicts":sorted(conflicts),
            "unfinished":[i for i in range(1,total+1) if i not in delivered],
            "destination":"所选文件夹旁的同名_中文目录" if folder else "Jan/Data/Manga/"+job.name+"/图片_中文"}


def translate(photos, media, base, model, auth, cancelled, *, structured=False, directory=None, thread=None):
    status = attachment_status()["manga"]
    if status != "可用":
        return f"漫画翻译{status}，无法生成译图。可以改为仅译文或双语对照。"
    app = Path(__file__).resolve().parents[3] / 'Plugins' / 'MangaTranslator'
    python = app / 'packaging/python/python.exe'
    if not python.is_file():
        return '漫画翻译插件文件不完整，请重新安装该组件。'
    if not _LOCK.acquire(blocking=False):
        return '另一个漫画翻译任务正在运行，请稍后再试。'
    try:
        yield "正在启动漫画翻译插件"
        if directory or len(photos)>1:
            with tool_activity("manga",inference="逐页翻译，聊天与翻译会互相排队") as refresh:
                result = yield from _batch(app,python,photos,media,base,model,auth,cancelled,directory,refresh,thread)
                if structured:
                    return result
                return result.get("error") or f"已保存 {result['saved']}/{result['total']} 页，目录：{result['destination']}"
        photo=photos[0]
        with TemporaryDirectory(prefix='jan-manga-') as folder, tool_activity('manga',inference='整页翻译') as refresh:
            job = Path(folder)
            src = job / ('page.' + photo[1].split('/')[1])
            src.write_bytes(base64.b64decode(photo[2],validate=True))
            output = job / 'result'
            try:
                success = yield from _run(app,python,job,src,base,model,auth,cancelled,refresh)
            except _MangaFailure as failure:
                return str(failure)
            if cancelled():
                return "漫画翻译已取消。"
            result = output / 'page.png'
            if not success or not result.is_file():
                return '未生成译图。请检查图片是否有可识别的文字，以及漫画插件和本地模型是否可用。'
            data = result.read_bytes()
            if not _png(data):
                return '漫画插件返回的图片不完整，已保留原图。'
            media.mkdir(parents=True,exist_ok=True)
            name = uuid4().hex + '.png'
            url = f'{base}/jan/visual/{name}'
            (media/name).write_bytes(data)
            if structured:
                return {"asset":name,"status":"completed","saved":1,"total_pages":1,
                        "delivery":"译图已生成并保存，Jan 自动附上预览。文件不在 Shell 工作区。"}
            return f'![漫画中文译图]({url})\n\n[打开原尺寸译图]({url})'
    except (OSError,ValueError,KeyError,TypeError):
        return '本机漫画任务未能完成，请检查插件文件和可用磁盘空间。'
    finally:
        _LOCK.release()
