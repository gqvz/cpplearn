import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blocksmith import progress_store as store


class ProgressStoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / ".blocksmith/history.json"

    def tearDown(self):
        self.dir.cleanup()

    def test_append_numbers_attempts_per_stage_and_category(self):
        a = store.append(self.path, {"stage": "01", "category": "lab"})
        b = store.append(self.path, {"stage": "01", "category": "lab"})
        c = store.append(self.path, {"stage": "01", "category": "wire"})
        self.assertEqual((a["attempt"], b["attempt"], c["attempt"]), (1, 2, 1))
        self.assertEqual(store.load(self.path)["schema_version"], 2)

    def test_v1_state_is_migrated(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"schema_version": 1, "runs": [
            {"stage": "01", "category": "lab"}, {"stage": "01", "category": "lab"}]}))
        runs = store.load(self.path)["runs"]
        self.assertEqual([r["attempt"] for r in runs], [1, 2])

    def test_corrupt_file_is_kept_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{not json")
        self.assertEqual(store.load(self.path)["runs"], [])
        self.assertTrue(self.path.with_suffix(".corrupt").is_file())


if __name__ == "__main__":
    unittest.main()
