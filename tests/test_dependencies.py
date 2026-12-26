from support import Fixture


class Dependencies(Fixture):
    def test_no_media_tools_for_storyboard_or_paper_edit(self):
        self.install("storyboard")
        self.install("edit")
        for profile in ("storyboard", "edit-plan"):
            result = self.cli("check", "--profile", profile)
            self.assertFalse(result["tools"]["ffmpeg"])

    def test_render_requires_both(self):
        self.install("edit")
        result = self.cli("check", "--profile", "render", rc=2)
        self.assertEqual({i["item"] for i in result["issues"]}, {"ffmpeg", "ffprobe"})

    def test_optional_overlays(self):
        self.install("edit")
        result = self.cli("check", "--profile", "render", "--overlays", rc=2)
        self.assertIn("remotion", {i["item"] for i in result["issues"]})

    def test_missing_edit_script(self):
        d = self.install("edit")
        (d / "scripts/edit_tool.py").rename(d / "scripts/absent.py")
        self.cli("check", "--profile", "edit-plan", rc=2)
