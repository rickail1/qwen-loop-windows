"""Offline regression checks for execution and delivery in the installer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from io import BytesIO
from email.message import Message
import sys
import hashlib

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "installer/Jan/PdfBridge"
sys.path.insert(0, str(BRIDGE))
sys.path.insert(0, str(ROOT))
import public_files as delivery
from build_installer import read_source


class DeliveryTests(TestCase):
    def test_sources_included(self):
        files = read_source()
        for name in ("execution.cjs", "sandbox_python.py", "public_files.py", "intake.cjs", "intake.py", "intake-ui.js"):
            data = files["installer/Jan/PdfBridge/" + name]
            local = ROOT.parent / "Jan/PdfBridge" / name
            if local.is_file():
                self.assertEqual(hashlib.sha256(data).digest(), hashlib.sha256(local.read_bytes()).digest())

    def test_untrusted_names(self):
        for name in ("..", "a/b", "x\\y", "C:example", "name.", "a ", "x\0", "x\u202egpj"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                delivery.component(name)

    def test_network_boundary(self):
        for url in ("https://127.0.0.1", "https://192.168.1.2", "http://example.org",
                    "file:///x", "https://x:y@example.org", "https://example.org:4433"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                delivery.request(url)

    def test_workspace_retry_partial_and_conflict(self):
        def source(thread, name):
            if name == "missing.txt":
                raise FileNotFoundError(2, "missing", "private-workspace")
            stream = BytesIO(name.encode())
            stream.length = len(name)
            return stream

        data = dict(folder="batch", thread="test", files=[dict(name="missing.txt")])
        with TemporaryDirectory() as directory, patch.object(delivery, "workspace_file", source):
            root = Path(directory)
            result = delivery.download(data, root)
            self.assertIsNone(result["directory"])
            self.assertFalse((root/"batch").exists())
            self.assertNotIn("private-workspace", str(result))
            data["files"].extend(dict(name=n) for n in ("a.txt", "b.txt"))
            result = delivery.download(data, root)
            self.assertEqual(result["directory"], "batch")
            self.assertEqual([f["name"] for f in result["saved"]], ["a.txt", "b.txt"])
            self.assertEqual(len(result["failed"]), 1)
            self.assertNotIn(directory, str(result))
            self.assertFalse(delivery.download(data, root)["saved"])
            self.assertEqual((root/"batch/a.txt").read_bytes(), b"a.txt")

    def test_new_only_and_verified(self):
        def response(url):
            buf = BytesIO(b"hello")
            buf.length = 5
            buf.headers = Message()
            return buf
        data = dict(folder="delivery", files=[dict(name=n, url="https://example.org/a")
                    for n in ("one.txt", "two.txt", "fake.pdf")])
        with TemporaryDirectory() as directory, patch.object(delivery, "request", response):
            root = Path(directory)
            result = delivery.download(data, root)
            self.assertEqual(result["saved"], [{"name":"one.txt","bytes":5}])
            self.assertEqual(len(result["failed"]), 2)
            with self.assertRaises(FileExistsError):
                delivery.download(data, root)
            self.assertEqual((root/"delivery/one.txt").read_bytes(), b"hello")
            self.assertEqual(len(list((root/"delivery").iterdir())), 1)


if __name__ == "__main__":
    main()
