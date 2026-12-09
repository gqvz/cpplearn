"""Project-first runner inventory and receipt behavior."""
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blocksmith import project_checks as checks


class ProjectCheckTests(unittest.TestCase):
    def test_order_and_gate_union_are_explicit(self):
        self.assertEqual(checks.PROJECT_ORDER[:8],
                         ("01", "04", "10", "07", "08", "09", "11", "12"))
        manifest = checks.project_check_manifest()
        self.assertEqual(manifest["10"], [{"kind": "wire_project_step", "name": "wire_project_step", "stage": "10"}])
        self.assertEqual(manifest["07"], [{"kind": "unit", "name": "unit", "stage": "07"}])
        self.assertEqual(manifest["12"], [
            {"kind": "wire", "name": "wire", "stage": stage} for stage in ("07", "08", "09", "12")])
        self.assertEqual(manifest["26"], [
            {"kind": "offline", "name": "offline", "stage": "26"},
            {"kind": "wire", "name": "wire", "stage": "26"}])
        self.assertEqual(checks.GATES["01"], (("offline_project_step", "01"),))
        self.assertEqual(checks.GATES["29"], (("wire", "29"),))
        self.assertEqual(checks.GATES["30"], (("wire_project_step", "30"),))
        self.assertIn(("offline", "29"), checks.GATES["31"])
        self.assertIn(("wire", "28"), checks.GATES["32"])
        self.assertIn(("wire", "30"), checks.GATES["32"])
        self.assertIn(("offline", "31"), checks.GATES["54"])
        self.assertEqual(set(manifest), set(checks.PROJECT_ORDER))

    def test_focus_and_cumulative_stage_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / "server"
            binary.touch()
            with patch.object(checks, "_invoke_runner", return_value={"name": "offline", "status": "passed"}) as invoke:
                focused = checks.run_project_checks(binary, focus="26")
                self.assertEqual([row["stage"] for row in focused["milestones"]], ["26"])
                invoke.reset_mock()
                cumulative = checks.run_project_checks(binary, through="26")
                self.assertEqual([row["stage"] for row in cumulative["milestones"]],
                                 list(checks.PROJECT_ORDER[:checks.PROJECT_ORDER.index("26") + 1]))
                expected = sum(kind != "unit" for s in
                               checks.PROJECT_ORDER[:checks.PROJECT_ORDER.index("26") + 1]
                               for kind, _ in checks.GATES[s])
                self.assertEqual(invoke.call_count, expected)
                self.assertNotIn("results", cumulative)
                self.assertTrue(all("checks" in row for row in cumulative["milestones"]))

    def test_missing_server_and_missing_unit_never_pass(self):
        report = checks.run_project_checks(Path("/definitely/not/a/server"), focus="01")
        self.assertEqual(report["status"], "missing")
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / "server"
            report = checks.run_project_checks(binary, focus="07")
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["milestones"][0]["checks"][0]["status"], "missing")

    def test_unit_timeout_is_a_structured_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / "server"
            unit = Path(temp) / "protocol_unit"
            unit.touch()
            with patch("blocksmith.project_checks.subprocess.run",
                       side_effect=subprocess.TimeoutExpired("unit", 20)):
                report = checks.run_project_checks(binary, focus="07", protocol_unit=unit)
            self.assertEqual(report["status"], "failed")
            self.assertEqual(report["milestones"][0]["checks"][0]["name"], "unit")

    def test_runner_timeout_and_bad_json_fail(self):
        with patch("blocksmith.project_checks.subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 1)):
            result = checks._invoke_runner("wire", "12", Path("server"))
            self.assertEqual(result["status"], "failed")
        with patch("blocksmith.project_checks.subprocess.run", return_value=type("Proc", (), {
                "returncode": 0, "stdout": "not json", "stderr": ""})()):
            result = checks._invoke_runner("offline", "01", Path("server"))
            self.assertEqual(result["status"], "failed")

    def test_focused_receipt_and_stale_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "learner/src").mkdir(parents=True)
            source = root / "learner/src/server.cpp"
            source.write_text("v1")
            fingerprint = checks.project_fingerprint(root)
            report = {"mode": "focused", "milestones": [{"stage": "04", "status": "passed",
                        "checks": [{"name": "offline", "stage": "04", "status": "passed"}]}]}
            checks.record_project_check(root, report, fingerprint)
            self.assertEqual(checks.project_progress(root)["04"], "focused")
            source.write_text("v2")
            self.assertEqual(checks.project_progress(root)["04"], "stale")

    def test_cumulative_receipts_block_after_failed_prefix(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = {"mode": "cumulative", "milestones": [
                {"stage": "01", "checks": [{"status": "failed"}]},
                {"stage": "04", "checks": [{"status": "passed"}]},
            ]}
            checks.record_project_check(root, report, checks.project_fingerprint(root))
            self.assertEqual(report["milestones"][0]["acceptance"], "failed")
            self.assertEqual(report["milestones"][1]["acceptance"], "blocked")
            self.assertEqual(checks.project_progress(root)["04"], "blocked")


if __name__ == "__main__":
    unittest.main()
