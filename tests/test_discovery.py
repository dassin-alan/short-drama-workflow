from support import Fixture


class Discovery(Fixture):
    def test_missing(self):
        self.assertEqual(len(self.cli("skills", rc=2)["issues"]), 5)

    def test_duplicate(self):
        self.install("storyboard")
        self.install("storyboard", self.root / "second")
        report = self.cli("check", "--profile", "storyboard", "--skills-root", self.root / "second", rc=1)
        self.assertEqual(report["issues"][0]["code"], "duplicate")

    def test_repeated_root(self):
        self.install("storyboard")
        self.cli("check", "--profile", "storyboard", "--skills-root", self.skills)

    def test_invalid_entry(self):
        d = self.install("storyboard")
        (d / "SKILL.md").write_text("unrelated", encoding="utf8")
        self.cli("check", "--profile", "storyboard", rc=2)

    def test_empty_description_does_not_consume_next_field(self):
        path = self.install("storyboard") / "SKILL.md"
        for description in ("", '""', "''", "# no description"):
            with self.subTest(description=description):
                path.write_text("---\nname: short-drama-storyboard\ndescription: " + description
                                + "\nlicense: MIT\n---\n", encoding="utf8")
                report = self.cli("check", "--profile", "storyboard", rc=2)
                self.assertEqual(report["issues"][0]["code"], "invalid-entry")
