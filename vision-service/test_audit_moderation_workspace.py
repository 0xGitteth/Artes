import json
import tempfile
import unittest
from pathlib import Path
from audit_moderation_workspace import FILES, GROUPED, inventory


class WorkspaceInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / ".git").mkdir()
        (self.root / ".tmp").mkdir()

    def create(self, key, content, grouped=False):
        relative = FILES[key]
        path = self.root / ".tmp" / (GROUPED + "modelonderzoek/" if grouped else "") / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_inventory_does_not_read_or_expose_private_cache(self):
        self.create("luke_scores", "PRIVATE_ID_NOT_JSON", grouped=True)
        self.create("luke_report", json.dumps({
            "status": "development_only_not_independent_no_release_authority",
            "images": 375, "sourceGroups": 103, "private_id": "PRIVATE_ID_NOT_JSON",
            "axes": {"nudity": {"accuracy": .91, "macroF1": "PRIVATE_ID_NOT_JSON"}},
        }))
        result = inventory(self.root)
        self.assertEqual(result["files"]["luke_scores"], "present")
        self.assertEqual(result["files"]["holdout_seal"], "missing")
        metrics = result["existingAggregateMetrics"]["luke_report"]
        self.assertEqual(metrics["images"], 375)
        self.assertEqual(metrics["axes"]["nudity"]["accuracy"], .91)
        self.assertIsNone(metrics["axes"]["nudity"]["macroF1"])
        self.assertNotIn("PRIVATE_ID_NOT_JSON", json.dumps(result))
        self.assertFalse(result["privateScoreReads"])
        self.assertFalse(result["writes"])

    def test_external_report_symlink_is_not_read(self):
        external = self.root / "outside.json"
        external.write_text("DO_NOT_READ")
        link = self.root / ".tmp" / FILES["luke_report"]
        link.parent.mkdir(parents=True)
        link.symlink_to(external)
        result = inventory(self.root)
        self.assertEqual(result["files"]["luke_report"], "unsafe_path")
        self.assertIsNone(result["existingAggregateMetrics"]["luke_report"])

    def test_missing_and_invalid_reports_are_distinct(self):
        self.create("fusion_report", "not-json")
        self.create("holdout_report", '{"status":"wrong"}')
        result = inventory(self.root)
        self.assertEqual(result["existingAggregateMetrics"]["fusion_report"]["status"], "unreadable")
        self.assertEqual(result["existingAggregateMetrics"]["holdout_report"]["status"], "unexpected_schema")
        self.assertIsNone(result["existingAggregateMetrics"]["three_way_report"])

    def test_grouped_and_legacy_links_work_without_double_counting(self):
        path = self.create("luke_scores", "unused", grouped=True)
        link = self.root / ".tmp" / "moderation-nsfw-pilot"
        link.symlink_to(path.parent, target_is_directory=True)
        self.assertEqual(inventory(self.root)["files"]["luke_scores"], "present")


if __name__ == "__main__":
    unittest.main()
