import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills/short-drama-preflight/scripts/preflight.py"
EXAMPLE = ROOT / "examples/synthetic-episode"


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="private workspace ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.skills = self.root / "my skills"
        self.skills.mkdir()
        self.env = dict(os.environ, PATH="", HOME=tmp.name, USERPROFILE=tmp.name)

    def install(self, kind, root=None):
        path = (root or self.skills) / ("short-drama-" + kind)
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text("---\nname: " + path.name + "\ndescription: synthetic fixture\n---\n", encoding="utf8")
        if kind == "edit":
            (path / "scripts").mkdir()
            (path / "scripts/edit_tool.py").write_text("raise AssertionError", encoding="utf8")
        return path

    def cli(self, *args, rc=0):
        output = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", CLI, *args,
                                 "--format", "json", "--skills-root", self.skills],
                                text=True, capture_output=True, encoding="utf8", env=self.env, cwd=self.root)
        self.assertEqual(output.returncode, rc, output.stdout + output.stderr)
        self.assertNotIn(self.root.name, output.stdout + output.stderr)
        result = json.loads(output.stdout)
        self.assertEqual(result["status"], ["PASS", "REVIEW", "BLOCKED", "UNKNOWN"][rc])
        return result
