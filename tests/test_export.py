import hashlib
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/export-check"
audit = runpy.run_path(str(ROOT / "skills/production-audit/scripts/audit.py"))["audit"]


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((EX / "manifest.json").read_bytes())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_major_brand(self):
        import subprocess
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "media"
            runpy.run_path(str(EX / "generate.py"))["generate"](root)
            for actual in ("mp4", "mov", "3gp"):
                p = root / ("ok." + actual)
                if actual != "mp4":
                    subprocess.run(["ffmpeg", "-v", "error", "-i", str(root / "ok.mp4"),
                                    "-c", "copy", str(p)], check=True)
                for declared in ("mp4", "mov", "3gp"):
                    self.doc["export"]["container"] = declared
                    report = audit(self.doc, p, "full")
                    self.assertEqual(report["technical_export_verified"], actual == declared,
                                     (actual, declared, report))

    def test_state(self):
        for field, value, error in [("start", 23, "timeline_gap_or_overlap"),
                                    ("assets", {"set": "old"}, "asset_version"),
                                    ("in", "open", "continuity"), ("state", "draft", "resume_shot")]:
            doc = json.loads((EX / "manifest.json").read_bytes())
            doc["shots"][1][field] = value
            with patch("shutil.which", return_value=None):
                report = audit(doc, EX / "manifest.json", "full")
            self.assertIn(error, [f[1] for f in report["findings"]])

    def test_missing_tools(self):
        with patch("shutil.which", return_value=None):
            self.assertEqual(audit(self.doc, EX / "manifest.json", "full")["status"], "UNKNOWN")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_real_decode(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "media"
            runpy.run_path(str(EX / "generate.py"))["generate"](root)
            for name, mode, code in [("ok", "full", "PASS"), ("mute", "full", "BLOCKED"),
                                     ("short-audio", "full", "BLOCKED"),
                                     ("wide", "metadata", "BLOCKED"), ("broken", "metadata", "BLOCKED"),
                                     ("tail", "sample", "PASS"), ("tail", "full", "BLOCKED")]:
                with self.subTest(name=name, mode=mode):
                    p = root / (name + ".mp4")
                    before = hashlib.sha256(p.read_bytes()).digest()
                    report = audit(self.doc, p, mode)
                    self.assertEqual(report["status"], code, report)
                    if name == "short-audio":
                        self.assertIn("audio_duration_mismatch", [i[1] for i in report["findings"]])
                    self.assertEqual(report["technical_export_verified"], name == "ok")
                    self.assertEqual(hashlib.sha256(p.read_bytes()).digest(), before)
