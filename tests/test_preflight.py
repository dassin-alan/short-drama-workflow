from support import Fixture, EXAMPLE


class Episode(Fixture):
    def test_synthetic_episode(self):
        self.install("edit")
        self.cli("check", "--profile", "edit-plan", "--episode", EXAMPLE)

    def test_missing_materials(self):
        self.install("storyboard")
        out = self.cli("check", "--profile", "storyboard", "--episode", EXAMPLE / "incomplete", rc=2)
        self.assertEqual([i["item"] for i in out["issues"]], ["视觉设定.md"])

    def test_media_absent(self):
        self.install("edit")
        result = self.cli("check", "--profile", "render", "--episode", EXAMPLE, rc=2)
        self.assertIn("制作成果", [item["item"] for item in result["issues"]])

    def test_doctor_redacts(self):
        for name in ("storyboard", "assets", "review", "video-prompts", "edit"):
            self.install(name)
        self.cli("doctor")
