from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
plan = runpy.run_path(str(ROOT / "skills/production-audit/scripts/audit.py"))["assemble"]


class Episode(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((ROOT / "examples/export-check/episode.json").read_bytes())

    def test_frame_accurate_cost(self):
        report = plan(self.doc)
        self.assertEqual(report["cost_cents"], 220)
        self.assertEqual([e["stop"] for e in report["edit"]], [24, 48])

    def test_reject_stale_or_unknown(self):
        for reason, mutate in (
            ("missing_or_stale_take", lambda d: d["shots"][1].update(take="old")),
            ("missing_or_stale_take", lambda d: d["attempts"].pop()),
            ("take_asset_drift", lambda d: d["attempts"][0]["assets"].update(coat="old")),
            ("asset_version", lambda d: d["shots"][1]["assets"].update(coat="other")),
            ("missing_or_late_dependency", lambda d: d["shots"][0].update(requires=["detail"])),
            ("timeline_gap_or_overlap", lambda d: d["shots"][1].update(start=25)),
            ("continuity", lambda d: d["shots"][1].update({"in": "open"})),
            ("over_budget", lambda d: d.update(budget_cents=219)),
            ("repeated_after_acceptance", lambda d: d["attempts"].append(dict(d["attempts"][0], id="retry"))),
            ("retry_before_reconciliation", lambda d: d["attempts"].insert(0, dict(d["attempts"][0], id="prior", state="unknown"))),
        ):
            with self.subTest(reason=reason):
                doc = deepcopy(self.doc)
                mutate(doc)
                result = plan(doc)
                self.assertEqual(result["edit"], [])
                self.assertIn(reason, [issue[1] for issue in result["issues"]])

    def test_failed_work_also_counts(self):
        self.doc["attempts"].insert(0, dict(self.doc["attempts"][0], id="prior", state="failed"))
        self.assertEqual(plan(self.doc)["cost_cents"], 320)
