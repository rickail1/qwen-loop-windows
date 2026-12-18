import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json

from build_installer import LOCK, ROOT, pack, safe
from release import validate_lock, version


class ReleaseTests(unittest.TestCase):
    def test_version(self):
        for impact, want in {
            "internal": "1.3.7",
            "fix": "1.3.8",
            "feature": "1.4.0",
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
        self.assertEqual(args, ["--vram-reserve", "1536", "--ram-reserve-mib", "3328"])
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

    def test_families(self):
        self.assertEqual(set(LOCK["profiles"]), {"DealignAI", "SC117"})
        self.assertNotEqual(
            LOCK["profiles"]["DealignAI"]["engine"]["sha256"],
            LOCK["profiles"]["SC117"]["engine"]["sha256"],
        )


if __name__ == "__main__":
    unittest.main()
