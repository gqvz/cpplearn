import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blocksmith import progress_store, stats  # noqa: E402


class StatsTests(unittest.TestCase):
    def test_stats_from_history_and_hints(self):
        now = datetime(2026, 10, 15, 12, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / ".blocksmith/history.json"
            for minutes, status in ((0, "failed"), (5, "failed"), (10, "passed"), (300, "passed")):
                progress_store.append(path, {
                    "stage": "01", "category": "lab",
                    "time": (now - timedelta(days=1, minutes=-minutes)).isoformat(),
                    "result": {"status": status}})
            progress_store.append(path, {"stage": "01", "category": "review", "time": now.isoformat(),
                                         "result": {"status": "self-reported"}})
            stats.record_hint(root, "01", 2, now)
            result = stats.learning_stats(root, days=3, now=now)
        self.assertEqual(result["pass_rate"]["lab"], {"passed": 2, "total": 4, "rate": 0.5})
        self.assertNotIn("review", result["pass_rate"])
        self.assertEqual(result["active_seconds_by_stage"]["01"], 600)  # gap of 290 min is excluded
        self.assertEqual(result["hints_by_stage"], {"01": 1})
        self.assertEqual(len(result["activity"]), 3)
        self.assertEqual(sum(day["runs"] for day in result["activity"]), 5)


if __name__ == "__main__":
    unittest.main()
