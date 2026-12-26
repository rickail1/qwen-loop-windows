import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json

from build_installer import LOCK, ROOT, pack, safe
from release import validate_lock, version


class ReleaseTests(unittest.TestCase):
    def test_loop_rejects_generic_engine(self):
        from unittest.mock import patch
        for profile in LOCK["profiles"].values():
            with patch.dict(profile["engine"], file="strata-engine-0.1.91-windows-x86_64-cuda-cuda13.tar.gz"):
                with self.assertRaisesRegex(ValueError, "strata-q4-lite"):
                    validate_lock()

    def test_version(self):
        for impact, want in {
            "internal": "1.3.7",
            "fix": "1.3.8",
            "feature": "1.4.0",
            "major": "2.0.0",
            "breaking": "2.0.0",
        }.items():
            self.assertEqual(version("1.3.7", impact), want)

    def test_scope(self):
        for path in (
            "../a",
            "C:/users/test",
            "Jan/Data/threads/t.json",
            "Plugins/QwenWeb/profile/x",
            "license.key",
            "setup/x.log",
            ".team/state.sqlite3",
            "AGENTS.md",
            "Jan/WebView/id",
            "team.py",
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                safe(path)
        with self.assertRaises(ValueError):
            pack({"a/b": b"1", "A/B": b"1"})

    def test_payload(self):
        self.assertEqual(pack({"b": b"b", "a": b"a"}), pack({"a": b"a", "b": b"b"}))

    def test_rules(self):
        self.assertTrue(validate_lock())
        rules = json.loads((ROOT / "components.json").read_text())
        self.assertIn("count", rules["yoloe"])
        self.assertIn("scan", rules["paddleocr"])
        self.assertIn("ref", rules["strata"])

    def test_user_reserves(self):
        from installer.setup.configure import apply_reserves

        plan = {"vramMiB": 1536, "ramMiB": 3328}
        args = ["--vram-reserve-mib", "512"]
        apply_reserves({"args": args}, "DealignAI", plan)
        self.assertEqual(args, [
            "--vram-reserve-mib", "1536", "--ram-keep-gib", "3.25",
            "--conversation-cache-min-free-mib", "3328",
        ])
        args = []
        apply_reserves({"args": args}, "SC117", plan)
        self.assertEqual(args, ["--vram-reserve-mib", "1536", "--ram-keep-gib", "3.25",
                                "--conversation-cache-min-free-mib", "3328"])
        engine = {"args": ["--vram-reserve-mib", "512"]}
        apply_reserves(engine, "DealignAI", dict(plan, vramMiB=512))
        self.assertEqual(engine["user_args"], engine["args"])
        for author in ("SC117", "DealignAI"):
            args = []
            apply_reserves({"args": args}, author, dict.fromkeys(plan, 0))
            self.assertTrue(all(float(v) == 0 for v in args[1::2]))
            for bad in (None, -1, True, "5", 2**31):
                with self.assertRaises(ValueError):
                    apply_reserves({"args": []}, author, dict(plan, ramMiB=bad))

    def test_attachment_upgrade(self):
        """Reconfigure an isolated existing install with and without optional tools."""
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from installer.setup import configure as cfg
        setup = ROOT / "installer/setup"
        with TemporaryDirectory() as folder, patch.object(sys,"path",[str(setup),*sys.path]):
            root = Path(folder)
            with patch.object(cfg,"ROOT",root):
                for name in ("downloads","qwen-config","strata-profile","all-tools"):
                    cfg.write_json(root/f"setup/{name}.json",cfg.read_json(setup/f"{name}.json"))
                (root/"setup/model-tier.txt").write_text("Balanced")
                (root/"strata/sc117-prepared/tokenizer").mkdir(parents=True)
                (root/"strata/components/shapes/q4_lite/engine/0.1.77").mkdir(parents=True)
                server = root/"strata/control-0.2.29/serve/server.py"
                server.parent.mkdir(parents=True)
                server.write_bytes((setup/"control-overlay/serve/server.py").read_bytes())
                model = {"id":"sc117-pending","settings":{}}
                providers = [{"provider":"qwen-local","models":[model]},{"provider":"other"}]
                settings = root/"Jan/Data/settings.json"
                cfg.write_json(settings,{"model-provider":json.dumps({"state":{"providers":providers}})})
                keep = {"Jan/Data/threads/test/messages.jsonl":{"saved":True},
                        "Jan/Data/mcp_config.json":{"mcpServers":{"custom":{"active":False}}},
                        "Plugins/tool-state.json":{"schemaVersion":1,"disabled":["manga"]}}
                for name,data in keep.items():
                    cfg.write_json(root/name,data)
                key = "setting-chat-shell"
                template = cfg.read_json(ROOT/"installer/Jan/Data/settings.json")
                self.assertIs(json.loads(template[key])["state"]["shellEnabled"], True)
                for enabled, vision, expected_shell in ((False, True, True), (True, False, False), (False, False, False)):
                    cfg.write_json(root/"setup/install-options.json",dict(
                        vision=vision,loop=True,cloak=False,manga=enabled,ocr=enabled,pdf=enabled,
                        yolo=enabled,dave=enabled,omni=enabled,vramMiB=512,ramMiB=1024))
                    def fake_conversion(root, engine, spec, tier, context, kv, vision, loop):
                        engine["args"] = ["--vision"] if vision else []
                        if vision:
                            engine["vision"] = {"mmproj": str(root / "models/test.gguf")}
                    with patch("sc117_vision.configure_strata", side_effect=fake_conversion):
                        cfg.apply(cfg.DEFAULTS)
                    self.assertEqual("--vision" in cfg.read_json(root/"Plugins/QwenWeb/sc117.json")["args"],vision)
                    tools = {x["id"] for x in cfg.read_json(root/"Plugins/tool-catalog.json")["tools"]}
                    for name in ("manga","paddleocr","pp-structure","dave","yoloe","omni"):
                        self.assertEqual(name in tools,enabled)
                    for name,data in keep.items():
                        self.assertEqual(cfg.read_json(root/name),data)
                    saved = cfg.read_json(settings)
                    self.assertIs(json.loads(saved[key])["state"]["shellEnabled"], expected_shell)
                    if expected_shell:
                        saved[key] = json.dumps({"state":{"shellEnabled":False},"version":0})
                        cfg.write_json(settings, saved)
                    state = json.loads(saved["model-provider"])["state"]
                    self.assertEqual(state["providers"][1],providers[1])
                    compile(server.read_bytes(),str(server),"exec")

    def test_attachment_workload(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import tool_policy as tp
        with TemporaryDirectory() as folder, patch.object(tp,"STATE",Path(folder)/"state"), patch.object(
            tp,"catalog",return_value=[dict(id="manga",name="漫画翻译",runtime="job")]):
            from types import SimpleNamespace
            from threading import Lock
            svc = SimpleNamespace(status_lock=Lock(),live_reqs={},status={},engine=SimpleNamespace(batch=1))
            def note(running,queued,slots):
                svc.status.update(busy=running,queued=queued)
                svc.engine.batch=slots
                return tp.workload_note(tp.workload_snapshot(svc))
            svc.live_reqs[1] = {"private":folder}
            snapshot = tp.workload_snapshot(svc)
            svc.live_reqs.clear()
            self.assertEqual(snapshot["running"],1)
            self.assertNotIn(folder,json.dumps(snapshot))
            self.assertIn(snapshot["sampled_at"],tp.workload_note(snapshot))
            self.assertFalse(note(0,0,1))
            self.assertIn("排队 2",note(1,2,1))
            with self.assertRaises(RuntimeError), tp.tool_activity("manga",inference="翻译") as refresh:
                refresh(1,4)
                before=tp.workload_snapshot(svc)
                refresh(2,4)
                self.assertEqual(before["attachment_jobs"][0]["saved_pages"],1)
                self.assertEqual(tp.workload_snapshot(svc)["attachment_jobs"][0]["total_pages"],4)
                with tp.tool_activity("manga"):
                    self.assertNotIn(folder,note(0,0,1))
                self.assertIn("实际执行的附件任务：漫画翻译",note(0,0,1))
                self.assertNotIn("没有空闲",note(0,0,1))
                self.assertIn("没有空闲",note(1,0,1))
                raise RuntimeError()
            self.assertFalse(note(0,0,1))

    def test_native_attachments(self):
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_pictures as jp
        router = jp.JanPictures(Path("."))
        data = dict(tool="yoloe",image="data:image/png;base64,YQ==",labels=["bus"])
        def run(cancel=False,**params):
            return router.execute_attachment({**data,**params},"","",None,lambda:cancel)
        states={"yoloe":"已停用"}
        with patch.object(jp,"attachment_status",return_value=states),patch.object(router,"_detect") as detect:
            self.assertIn("error",run())
            states["yoloe"]="可用"
            with self.assertRaises(ValueError):
                run(image="file:///not-an-attachment")
            with self.assertRaises(ValueError):
                run(reference="https://example.org/")
            with self.assertRaises(OSError):
                run(cancel=True)
            detect.assert_not_called()
            detect.return_value=({"counts":{"bus":1}},"a"*32+".jpg")
            self.assertEqual(run()["counts"],{"bus":1})
            self.assertEqual(detect.call_args.args[2][2],"YQ==")
            self.assertEqual(detect.call_args.args[3]["labels"],["bus"])

    def test_manga_offline_layout(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys, "path", [str(ROOT/"installer/setup/control-overlay"), *sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            app = Path(tmp)
            home = app/"models/rendering/hanlp"
            home.mkdir(parents=True)
            (app/"config").mkdir()
            (app/"config/config-example.json").write_text(json.dumps(
                {k: {} for k in ("render", "translator", "detector", "cli")}))
            page = app/"page.png"
            page.touch()
            for src, ready, expected in [(app, False, False), (app, True, True), (page, True, False)]:
                if ready:
                    (home/"linebreak.ready").touch()
                with patch.object(manga.subprocess, "Popen", side_effect=OSError("probe")) as proc:
                    with self.assertRaisesRegex(OSError, "probe"):
                        list(manga._run(app, page, app, src, "http://127.0.0.1", "test", None, None, None))
                render = json.loads((app/"job.json").read_bytes())["render"]
                self.assertEqual(render.get("semantic_linebreak", False), expected)
                self.assertEqual(proc.call_args.kwargs["env"]["HANLP_HOME"], str(home))

    def test_manga_terms(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            src=Path(tmp)/"input"
            records=src/"manga_translator_work/json"
            records.mkdir(parents=True)
            glossary=src.parent/"glossary.json"
            def alias(name,*targets):
                return {"original":name,"translations":[{"text":s} for s in targets]}
            terms={"Person":[{"aliases":[alias("Mira","米拉"),alias("May","梅","五月")]}]}
            glossary.write_text(json.dumps({"glossary":terms}))
            rows=[("MIRA","米[BR]拉"),("Miracle","奇迹"),("May","梅"),("Mira!","米娜！")]
            page={"regions":[{"text":s,"translation":t} for s,t in rows]}
            (records/"000001_translations.json").write_text(json.dumps({"p":page}))
            review=manga._review(src,{1})["术语字面对照"]
            self.assertEqual((review["对照次数"],review["同块含对应译名"]),(2,1))
            self.assertEqual(review["未匹配示例"],[{"页":1,"文字块":4,"术语表译名":"米拉"}])
            glossary.write_text("{")
            self.assertEqual(manga._review(src,{1})["术语字面对照"]["可用词条"],0)

    def test_manga_review(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            src=Path(tmp)
            records=src/"manga_translator_work/json"
            records.mkdir(parents=True)
            regions=[{"text":"Hi","translation":"你好"}]+[{"text":"Chapter","translation":"A"*90}]*4
            (records/"000001_translations.json").write_text(json.dumps({"page":{"regions":regions}}))
            review=manga._review(src,{1,2})
            self.assertEqual(review["无汉字的译文块数_按页"],{1:4})
            self.assertEqual(review["无可核对文字的页"],[2])
            samples=review["待复核样例"]
            self.assertEqual(len(samples),3)
            self.assertEqual(samples[0],{"页":1,"文字块":2,"译文摘录":"A"*48})

    def test_manga_directory_scope(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            book=root/"漫画 1"
            book.mkdir()
            (book/"10.webp").write_bytes(b"10")
            (book/"2.png").write_bytes(b"2")
            (book/"note.txt").write_bytes(b"not an image")
            (book/"sub").mkdir()
            (book/"sub"/"1.png").write_bytes(b"sub")
            self.assertEqual(list(manga._pages(str(book),[])),[("2.png",b"2"),("10.webp",b"10")])
            for bad in (str(book.anchor),str(book/".."),"relative",r"\\server\share\folder"):
                with self.assertRaises(ValueError):
                    list(manga._pages(bad,[]))
            with patch.object(manga,"_redirected",side_effect=lambda p:p==book):
                with self.assertRaises(ValueError):
                    list(manga._pages(str(book),[]))

    def test_manga_append(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            book=root/"pages"
            book.mkdir()
            png=b"\x89PNG\r\n\x1a\n"+b"IEND\xaeB\x60\x82"
            jobs=[]
            def render(app,python,job,src,*args):
                jobs.append(job)
                result=job/"result/input"
                records=src/"manga_translator_work/json"
                result.mkdir(parents=True,exist_ok=True)
                records.mkdir(parents=True,exist_ok=True)
                if len(jobs)==2:
                    self.assertEqual((result/"000001.png").read_bytes(),png)
                    self.assertTrue((records/"000001_translations.json").is_file())
                    self.assertFalse((result/"000002.png").exists())
                    self.assertEqual((job/"glossary.json").read_text(),'{"v":1}')
                else:
                    self.assertEqual(list(result.glob("*.png")),[])
                (job/"glossary.json").write_text(json.dumps({"v":len(jobs)},separators=(",",":")))
                for page in src.glob("*.png"):
                    (result/page.name).write_bytes(png)
                    (records/(page.stem+"_translations.json")).write_text('{"page":{"regions":[]}}')
                yield None
            def run():
                with patch.object(manga,"_run",render):
                    worker=manga._batch(None,None,[],root/"media","","",None,lambda:False,str(book),lambda *args:None)
                    try:
                        while True:
                            next(worker)
                    except StopIteration as done:
                        return done.value
            (book/"1.png").write_bytes(b"one")
            (book/"2.png").write_bytes(b"two")
            self.assertEqual(run()["newly_saved"],2)
            (jobs[0]/"input/manga_translator_work/json/000002_translations.json").write_text("{")
            (book/"3.png").write_bytes(b"three")
            summary=run()
            self.assertEqual(summary["verified_unchanged"],2)
            # One sidecar was corrupt. That page was rendered again, although
            # the identical published file was left untouched.
            self.assertEqual(summary["reused_pages"],1)
            self.assertEqual(summary["rendered_this_run"],2)
            repeat=run()
            self.assertEqual(repeat["reused_pages"],3)
            self.assertEqual(repeat["rendered_this_run"],0)
            self.assertEqual((jobs[0]/"glossary.json").read_text(),'{"v":1}')
            (book/"1.png").write_bytes(b"changed")
            self.assertEqual(run()["saved"],3)
            self.assertEqual(len(set(jobs)),3)

    def test_manga_resume(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga as manga
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"book"
            source.mkdir()
            originals={"10.png":b"ten","2.jpg":b"two"}
            for name,data in originals.items():
                (source/name).write_bytes(data)
            dest=root/"book_中文"
            calls=[]
            counts=[]
            png=b"\x89PNG\r\n\x1a\n"+b"IEND\xaeB\x60\x82"
            def worker(app,python,job,src,*args):
                calls.append(job)
                self.assertEqual((src/"000001.jpg").read_bytes(),b"two")
                output=job/"result"/src.name
                output.mkdir(parents=True,exist_ok=True)
                if len(calls)==1:
                    (output/"000001.png").write_bytes(png)
                    (output/"000002.png").write_bytes(b"interrupted")
                else:
                    self.assertFalse((output/"000002.png").exists())
                    (output/"000002.png").write_bytes(png)
                yield "stage"
            def run():
                stream=manga._batch(None,None,[],root/"media","","",None,lambda:False,str(source),lambda *args:counts.append(args))
                try:
                    while True: next(stream)
                except StopIteration as end:
                    return end.value
            with patch.object(manga,"_run",worker):
                self.assertEqual(run()["unfinished"],[2])
                self.assertEqual((dest/"0001_2.png").read_bytes(),png)
                self.assertIn((1,2),counts)
                summary=run()
                self.assertEqual(summary["saved"],2)
                self.assertEqual(summary["verified_unchanged"],1)
                self.assertEqual(summary["newly_saved"],1)
                self.assertIn((2,2),counts)
                (dest/"0002_10.png").write_bytes(b"user")
                self.assertEqual(run()["conflicts"],[2])
                self.assertEqual((dest/"0002_10.png").read_bytes(),b"user")
            self.assertEqual(len(calls),2)
            self.assertEqual(calls[0],calls[1])
            self.assertEqual({p.name:p.read_bytes() for p in source.iterdir()},originals)

    def test_jan_profile_routes(self):
        sources=[(ROOT/path/"serve/server.py").read_text("utf8")
                 for path in ("installer/setup/control-overlay","overlays/DealignAI")]
        for code in sources:
            compile(code,"server.py","exec")
            self.assertIn("workload_note(workload_snapshot(svc))",code)
        for start,end in [('if path == "/jan/attachment":',"reserved = svc.reserve_inference()"),
                          ('if path in ("/jan/progress","/jan/workload"):',"multiple = len(jan_active)")]:
            def section(s):
                pos=s.index(start)
                return s[pos:s.index(end,pos)]
            self.assertEqual(*map(section,sources))

    def test_attachment_choices(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with patch.object(sys,"path",[str(ROOT/"installer/setup/control-overlay"),*sys.path]):
            from serve import jan_manga, jan_pictures, tool_policy
        photo = {"type":"input_image","image_url":"data:image/png;base64,YQ=="}
        source = {"role":"user","content":[photo,{"type":"input_text","text":"翻译中文"}]}
        menu = {"role":"assistant","content":[{"type":"output_text","text":jan_manga.MENU}]}
        def send(items):
            return router.prepare({"input":items},"http://127.0.0.1",None,"local",lambda:False)
        def user(text):
            return {"role":"user","content":text}
        with TemporaryDirectory() as folder, patch.object(tool_policy,"STATE",Path(folder)/"tool-state.json"):
            router = jan_pictures.JanPictures(Path(folder))
            # Native clients own execution. Missing declarations keep the existing route.
            native = {"input":[source],"tools":[{"type":"function","name":"local_yoloe"}],
                      "client_metadata":{"jan_attachment_tools":["local_yoloe"]}}
            with patch.object(router,"_plan",return_value=dict(vision=True,ocr="none",detection="none",labels=[],masks=False)) as plan:
                self.assertEqual(router.prepare(native,"",None,"local",lambda:False),(native,[],[]))
                plan.assert_not_called()
                router.prepare({**native,"tools":[]},"",None,"local",lambda:False)
                plan.assert_called_once()
            sdk=["local_workload","jan_manga_batch","jan_image_manga","jan_image_dave","jan_image_yoloe",
                 "jan_image_paddleocr","jan_image_pp_structure","unrelated"]
            with patch.object(router,"_plan",side_effect=AssertionError("unexpected planner")):
                req,_,_=router.prepare({"input":[source],"tools":[{"type":"function","name":n} for n in sdk]},
                                        "",None,"local",lambda:False)
                self.assertEqual([t["name"] for t in req["tools"]],["local_workload","unrelated"])
                current=["jan_translate_manga","local_workload","unrelated"]
                req,_,_=router.prepare({"input":[source],"tools":[{"type":"function","name":n} for n in current]},
                                        "",None,"local",lambda:False)
                self.assertEqual([t["name"] for t in req["tools"]],current[1:])
            self.assertEqual(tool_policy.attachment_status()["manga"],"未安装")
            catalog = {"tools":[{"id":"manga","toggle":True,"requiresFiles":["missing"]}]}
            (Path(folder)/"tool-catalog.json").write_text(json.dumps(catalog))
            self.assertEqual(tool_policy.attachment_status()["manga"],"缺少文件")
            tool_policy.STATE.write_text(json.dumps({"schemaVersion":1,"disabled":["manga"]}))
            self.assertEqual(tool_policy.attachment_status()["manga"],"已停用")
            for answer,mode in [("2","只给中文译文"),("第三项","原文和中文"),("我要双语对照","原文和中文")]:
                req,steps,links = send([source,menu,user(answer)])
                self.assertIn(mode,req["instructions"])
                self.assertEqual(links,[])
            _,worker,links = send([source,menu,user("1")])
            with self.assertRaises(StopIteration) as stop:
                next(worker)
            self.assertIn("已停用",stop.exception.value)
            self.assertEqual(send([user("1")])[1:],([],[]))
            self.assertEqual(send([source,menu,user("1"),{"type":"function_call_output"}])[1:],([],[]))
            self.assertEqual(send([source,menu,user("2"),{"role":"assistant","content":"ok"},user("1")])[1:],([],[]))

            for answer,mode in [("不要出图，只要译文","只给中文译文"),("不用改图，双语对照","原文和中文"),("不要译图","原文和中文")]:
                req,_,links = send([source,menu,user(answer)])
                self.assertIn(mode,req["instructions"])
                self.assertEqual(links,[])
            self.assertEqual(send([source,menu,user("新任务，继续写作")])[1:],([],[]))
            self.assertIsNone(jan_manga.preference("不想要译图"))
            done = {"role":"assistant","content":"ok"}
            previous = [source,menu,user("2"),done]
            self.assertIn("只给中文译文",send(previous+[user("继续")])[0]["instructions"])
            self.assertEqual(send(previous+[user("天气如何"),done,user("继续")])[1:],([],[]))
            with patch.object(router,"_plan",return_value=dict(vision=True,ocr="none",detection="none",labels=[],masks=False)) as plan:
                send(previous+[source])
                self.assertEqual(plan.call_args.args[-1],"")
            router = jan_pictures.JanPictures(Path(folder),vision=False)
            with patch.object(router,"_request",return_value={"choices":[{"message":{"content":json.dumps({"delivery":"translate"})}}]}) as child:
                req,steps,_ = send([source])
                self.assertNotIn("base64",str(child.call_args))
                self.assertNotIn("base64",str(req))
                self.assertIn("原生视觉不可用",str(steps))
                self.assertNotIn("Qwen 原生视觉",str(steps))
            with patch.object(jan_pictures,"attachment_status",return_value={"manga":"未安装","paddleocr":"可用"}), patch.object(router,"_ocr",return_value="OCR sample"):
                req,steps,_ = send([source,menu,user("2")])
                self.assertIn("OCR sample",str(req))
                self.assertNotIn("base64",str(req))

    def test_families(self):
        self.assertEqual(set(LOCK["profiles"]), {"DealignAI", "SC117"})
        self.assertEqual(
            LOCK["profiles"]["DealignAI"]["engine"]["sha256"],
            LOCK["profiles"]["SC117"]["engine"]["sha256"],
        )


if __name__ == "__main__":
    unittest.main()
