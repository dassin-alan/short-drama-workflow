import json
import shutil
from support import Fixture, CLI, ROOT


class Upstream(Fixture):
    def test_lock(self):
        lock = json.loads((CLI.parents[1] / "references/upstream.lock.json").read_text(encoding="utf8"))
        self.assertEqual(lock["version"], "v0.14.0")
        self.assertEqual(sum(map(len, lock["skills"].values())), 64)

    def test_modified(self):
        self.install("storyboard")
        result = self.cli("check", "--profile", "storyboard", "--verify", rc=1)
        self.assertGreater(result["skills"]["short-drama-storyboard"]["changed"], 0)

    def test_damaged_lock_is_unknown(self):
        dst = self.root / "standalone"
        shutil.copytree(CLI.parents[1], dst)
        (dst / "references/upstream.lock.json").write_text("{}", encoding="utf8")
        from unittest.mock import patch
        with patch("support.CLI", dst / "scripts/preflight.py"):
            self.cli("skills", "--verify", rc=3)
