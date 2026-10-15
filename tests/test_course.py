"""Infrastructure regression tests; these do not certify learner/server solutions."""
import importlib.util
import json
from pathlib import Path
import sys
import shutil
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blocksmith import core as cli
from blocksmith.check_lab import run_cases
wire_spec = importlib.util.spec_from_file_location("blocksmith_wire", ROOT / "tests/wire.py")
wire = importlib.util.module_from_spec(wire_spec)
wire_spec.loader.exec_module(wire)


class InventoryTests(unittest.TestCase):
    def test_generated_crosswalk_lives_outside_the_lesson_file(self):
        stage = cli.get_stage("09")
        lesson = (ROOT / stage["lesson"]).read_text()
        sources = ROOT / stage["lesson"].replace(".md", ".sources.md")
        self.assertTrue(sources.is_file())
        self.assertNotIn("Source identity", lesson)
        self.assertLess(len(lesson), 20000)
        self.assertIn("Source identity", cli.lesson_view(stage, include_sources=True))
        self.assertNotIn("Source identity", cli.lesson_view(stage))

    def test_unsupported_calibration_requires_reviewed_analysis(self):
        original = cli.read_json
        calibration = original(ROOT / "course_data/calibration.json")
        calibration.update(validated_stages=cli.ORDER,
                           stage_validations=[{"stage": stage, "status": "passed"}
                                              for stage in cli.ORDER])
        row = next(row for row in calibration["stage_validations"] if row["stage"] == "65a")
        row.update(status="qualified", unsupported_cases=["65a.standard-modules"],
                   analysis_reviewed=False)
        def fake(path, default=None):
            return calibration if path.name == "calibration.json" else original(path, default)
        with patch.object(cli, "read_json", side_effect=fake):
            issue = "65a: unsupported checks lack reviewed analysis evidence"
            self.assertIn(issue, cli.audit()["issues"])
            row["analysis_reviewed"] = True
            self.assertNotIn(issue, cli.audit()["issues"])

    def test_real_client_acceptance_requires_matching_source(self):
        original = cli.read_json
        calibration = original(ROOT / "course_data/calibration.json")
        calibration["current_server_cumulative_gates"] = {"server_source_sha256": "current"}
        calibration["real_client_acceptance"] = {
            "status": "observed", "client_count": 2, "receipt": "acceptance.json",
            "server_source_sha256": "stale"}
        def fake(path, default=None):
            return calibration if path.name == "calibration.json" else original(path, default)
        with patch.object(cli, "read_json", side_effect=fake):
            issue = "Two real-client instructor acceptance lacks current-source evidence"
            self.assertIn(issue, cli.audit()["issues"])
            calibration["real_client_acceptance"]["server_source_sha256"] = "current"
            self.assertNotIn(issue, cli.audit()["issues"])

    def test_audit_requires_shared_concept_reconciliation(self):
        original = cli.read_json
        def fake(path, default=None):
            if path.name == "coverage-concepts.json":
                return {"status": "incomplete", "cross_source_reconciliation_status": "pending",
                        "concepts": [{"coverage_state": "covered"}]}
            return original(path, default)
        with patch.object(cli, "read_json", side_effect=fake):
            self.assertIn("Shared distinct-concept inventory/equivalence reconciliation incomplete",
                          cli.audit()["issues"])

    def test_position_layout_matches_frozen_protocol_340(self):
        schema = cli.read_json(ROOT / "sources/protocol/protocol.json")
        fields = schema["types"]["position"][1]
        self.assertEqual([(f["name"], f["size"]) for f in fields],
                         [("x", 26), ("y", 12), ("z", 26)])
        self.assertEqual(wire.position_pack(-1, 64, -1).hex(), "ffffffc103ffffff")
        for xyz in [(-1, 64, -1), (0, -1, 0), (-64, 255, 79)]:
            self.assertEqual(wire.block_change(wire.position_pack(*xyz) + b"\x10"),
                             (xyz, 16, True))

    def test_pre_compression_login_remains_valid(self):
        class Sender:
            def sendall(self, data):
                self.sent = data
        sender = Sender()
        success = wire.string("00000000-0000-0000-0000-000000000001") + wire.string("Ada")
        import struct
        spawn = struct.pack(">dddffB", .5, 64.0, .5, 0.0, 0.0, 0) + b"\x01"
        replies = [(2, success), (0x23, b"\0\0\0\1\1" + bytes(8)),
                   (0x46, bytes.fromhex("00000000fc000000")), (0x2c, b"\x0d" + bytes(8)),
                   (0x2f, spawn)]
        with patch.object(wire, "recv_packet", side_effect=replies):
            self.assertIsNone(wire.begin_login(sender, "127.0.0.1", 25565, "Ada"))
        self.assertEqual(wire.compressed_packet(b"\x01hello", None), wire.packet(b"\x01hello"))
        with patch.object(wire, "recv_packet", side_effect=[(2, success)]):
            with self.assertRaisesRegex(AssertionError, "stage 59"):
                wire.begin_login(sender, "127.0.0.1", 25565, "Ada", require_compression=True)

    def test_fixed_suffix_order(self):
        self.assertEqual(len(cli.ORDER), 80)
        self.assertEqual(cli.ORDER[cli.ORDER.index("06"):cli.ORDER.index("08") + 1],
                         ["06", "06a", "06b", "07", "07a", "08"])
        self.assertEqual([stage["id"] for stage in cli.catalog()], cli.ORDER)

    def test_fixed_server_milestone_boundaries(self):
        titles = {stage["id"]: stage["title"] for stage in cli.catalog()}
        self.assertEqual([titles[f"{n:02}"] for n in range(21, 33)], [
            "Container indexes", "Deterministic generation", "NBT subset",
            "Chunk serialization", "Login, spawn, and keepalives",
            "Chunk streaming and world boundaries", "Movement events",
            "Player replication", "Creative inventory and block editing",
            "Chat and commands", "Persistence", "Statistics and collection algorithms",
        ])

    def test_no_lesson_or_hint_missing(self):
        for stage in cli.catalog():
            with self.subTest(stage=stage["id"]):
                self.assertTrue((ROOT / stage["lesson"]).is_file())
                self.assertEqual(len(stage["hints"]), 3)
                self.assertTrue(stage["reviews"])
                self.assertTrue((ROOT / "learner/labs" / (stage["id"] + ".cpp")).is_file())

    def test_fixture_inventory_has_no_ambiguous_input(self):
        fixtures = cli.read_json(ROOT / "course_data/checks.json")
        self.assertEqual(set(fixtures), set(cli.ORDER))
        for stage, cases in fixtures.items():
            with self.subTest(stage=stage):
                self.assertGreaterEqual(len(cases), 3)
                seen = {}
                for case in cases:
                    self.assertIsInstance(case["input"], str)
                    self.assertIsInstance(case["expected"], str)
                    if case["input"] in seen:
                        self.assertEqual(seen[case["input"]], case["expected"])
                    seen[case["input"]] = case["expected"]

    def test_empty_case_list_is_not_pass(self):
        self.assertEqual(run_cases(Path("/does/not/exist"), [])["status"], "missing")

    def test_missing_binary_fails(self):
        self.assertEqual(run_cases(Path("/does/not/exist"), [{"name": "x", "input": "", "expected": ""}])["status"], "failed")

    def test_stage_normalization_and_unknown_rejection(self):
        self.assertEqual(cli.stage_id("6a"), "06a")
        with self.assertRaises(Exception):
            cli.stage_id("67")

    def test_runner_status_and_exit_code_must_agree(self):
        bad = {"stdout": '{"status":"passed"}', "returncode": 1}
        self.assertEqual(cli.check_runner_result(bad, "Wire")["status"], "failed")
        malformed = {"stdout": '[]', "returncode": 0}
        self.assertEqual(cli.check_runner_result(malformed, "Wire")["status"], "failed")
        unavailable = {"stdout": '{"status":"unsupported","reason":"EPERM"}', "returncode": 1}
        self.assertEqual(cli.check_runner_result(unavailable, "Wire")["status"], "unsupported")


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="blocksmith-progress-test-")
        self.root = Path(self.temp.name)
        for directory in ("learner/labs", "learner/include", "learner/src", "course_data/lessons",
                          "learner/investigations/01", "tests", "tools"):
            (self.root / directory).mkdir(parents=True)
        self.lab = self.root / "learner/labs/01.cpp"
        self.lab.write_text("unfinished\n")
        self.server = self.root / "learner/src/main.cpp"
        self.server.write_text("server unfinished\n")
        self.header = self.root / "learner/include/api.hpp"
        self.header.write_text("api\n")
        (self.root / "course_data/lessons/01.md").write_text("lesson\n")
        (self.root / "course_data/stages.json").write_text(json.dumps([
            {"id": "01", "title": "test", "lesson": "course_data/lessons/01.md"}]))
        self.patcher = patch.object(cli, "ROOT", self.root)
        self.patcher.start()
        self.compiler = patch.object(cli, "compiler_identity", return_value="test compiler")
        self.compiler.start()

    def tearDown(self):
        self.compiler.stop()
        self.patcher.stop()
        self.temp.cleanup()

    def test_source_change_preserves_history_and_invalidates_current(self):
        cli.record("01", "lab", {"status": "passed"})
        self.assertEqual(cli.current("01", "lab"), "passed")
        self.lab.write_text("changed\n")
        self.assertEqual(cli.current("01", "lab"), "stale")
        self.assertEqual(len(cli.history()["runs"]), 1)
        self.lab.write_text("unfinished\n")
        self.assertEqual(cli.current("01", "lab"), "passed")

    def test_latest_failure_wins(self):
        cli.record("01", "lab", {"status": "passed"})
        cli.record("01", "lab", {"status": "failed"})
        self.assertEqual(cli.current("01", "lab"), "failed")
        self.assertEqual(len(cli.history()["runs"]), 2)

    def test_server_change_invalidates_wire_but_not_independent_lab(self):
        cli.record("01", "lab", {"status": "passed"})
        cli.record("01", "wire", {"status": "passed"})
        self.server.write_text("changed server\n")
        self.assertEqual(cli.current("01", "wire"), "stale")
        self.assertEqual(cli.current("01", "lab"), "passed")

    def test_shared_header_invalidates_lab(self):
        cli.record("01", "lab", {"status": "passed"})
        self.header.write_text("different API\n")
        self.assertEqual(cli.current("01", "lab"), "stale")

    def test_companion_requirement_change_invalidates_validation(self):
        docs = self.root / "docs"
        docs.mkdir()
        companion = docs / "requirements.md"
        companion.write_text("original requirement\n")
        (self.root / "course_data/lessons/01.md").write_text(
            "[Required investigation](../../docs/requirements.md)\n")
        cli.record("01", "lab", {"status": "passed"})
        companion.write_text("changed requirement\n")
        self.assertEqual(cli.current("01", "lab"), "stale")
        self.assertEqual(len(cli.history()["runs"]), 1)

    def test_investigation_change_invalidates_compile(self):
        probe = self.root / "learner/investigations/01/probe.cpp"
        probe.write_text("old probe\n")
        cli.record("01", "compile", {"status": "passed"})
        probe.write_text("new probe\n")
        self.assertEqual(cli.current("01", "compile"), "stale")

    def test_evidence_is_hashed_and_separate(self):
        evidence = self.root / "review.md"
        evidence.write_text("I reviewed the invariant and alternatives in this implementation.")
        cli.record("01", "review", {"status": "self-reported"}, evidence)
        self.assertEqual(cli.current("01", "review"), "self-reported")
        self.assertEqual(cli.current("01", "lab"), "not-run")
        evidence.write_text("changed")
        self.assertEqual(cli.current("01", "review"), "stale")

    def test_unsupported_result_remains_unsupported(self):
        cli.record("01", "wire", {"status": "unsupported", "reason": "EPERM"})
        self.assertEqual(cli.current("01", "wire"), "unsupported")

    def test_compile_starter_never_counts_as_expected_rejection(self):
        probe = self.root / "learner/investigations/01/probe.cpp"
        probe.write_text("// BLOCKSMITH_TODO\n")
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": [
            {"name": "expected rejection", "file": "probe.cpp", "expect": "reject"}]}))
        self.assertEqual(cli.compile_cases("01")["cases"][0]["status"], "missing")

    def test_required_header_starter_cannot_satisfy_compile_case(self):
        directory = self.root / "learner/investigations/01"
        (directory / "probe.cpp").write_text("int main(){return 0;}\n")
        (directory / "api.hpp").write_text("// BLOCKSMITH_TODO\n")
        checks = [{"name": "header contract", "file": "probe.cpp", "expect": "accept",
                   "required_headers": ["api.hpp"]}]
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": checks}))
        self.assertEqual(cli.compile_cases("01")["cases"][0]["status"], "missing")
        (directory / "api.hpp").unlink()
        self.assertEqual(cli.compile_cases("01")["cases"][0]["status"], "missing")

    @unittest.skipUnless(shutil.which("c++"), "C++ compiler unavailable")
    def test_rejection_reason_cannot_match_filename_or_source_echo(self):
        directory = self.root / "learner/investigations/01"
        (directory / "narrowing.cpp").write_text("int main( { return 0; }\n")
        checks = [{"name": "narrowing", "file": "narrowing.cpp", "expect": "reject",
                   "diagnostic_regex": "narrow"}]
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": checks}))
        self.assertEqual(cli.compile_cases("01")["cases"][0]["status"], "failed")
        diagnostic = "const_view.cpp:1: error: expected ';'\n1 | const invalid code\n"
        self.assertNotIn("const", cli.compiler_diagnostic_messages(diagnostic))
        self.assertIn("constraints not satisfied", cli.compiler_diagnostic_messages(
            "  • constraints not satisfied\n  • /tmp/const_view.cpp:1:3\n"))

    def test_unsupported_capability_does_not_mask_failed_case(self):
        directory = self.root / "learner/investigations/01"
        (directory / "probe.cpp").write_text("int main(){return 0;}\n")
        checks = [{"name": "toolchain", "file": "unused.cpp", "expect": "accept",
                   "capability_id": "missing-feature"},
                  {"name": "rejection", "file": "probe.cpp", "expect": "reject",
                   "diagnostic_regex": "narrow"}]
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": checks}))
        with patch.object(cli, "doctor", return_value={"capabilities": {}}), \
             patch.object(cli, "run_command", return_value={"status": "failed", "returncode": 1,
                                                            "stderr": "probe.cpp:1: error: expected ';'"}):
            result = cli.compile_cases("01")
        self.assertEqual(result["status"], "failed")
        self.assertEqual([case["status"] for case in result["cases"]], ["unsupported", "failed"])

    @unittest.skipUnless(shutil.which("cc") and shutil.which("c++") and shutil.which("ar"),
                         "mixed-language compiler tools unavailable")
    def test_mixed_language_static_and_shared_link(self):
        directory = self.root / "learner/investigations/01"
        (directory / "main.c").write_text("int answer(void);\nint main(void){return answer()==7?0:1;}\n")
        (directory / "implementation.cpp").write_text('extern "C" int answer(void){return 7;}\n')
        checks = [{"name": mode, "file": "main.c", "additional_sources": ["implementation.cpp"],
                   "expect": "accept", "link_mode": mode, "stdout": ""} for mode in ("static", "shared")]
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": checks}))
        result = cli.compile_cases("01")
        self.assertEqual(result["status"], "passed", result)

    @unittest.skipUnless(shutil.which("cc") and shutil.which("c++"), "compiler tools unavailable")
    def test_translation_unit_error_is_not_a_successful_link(self):
        directory = self.root / "learner/investigations/01"
        (directory / "main.cpp").write_text("int main(){return 0;}\n")
        (directory / "broken.c").write_text("this is deliberately invalid C;\n")
        checks = [{"name": "invalid auxiliary source", "file": "main.cpp", "expect": "accept",
                   "additional_sources": ["broken.c"]}]
        (self.root / "course_data/compile_checks.json").write_text(json.dumps({"01": checks}))
        result = cli.compile_cases("01")
        self.assertEqual(result["status"], "failed")
        json.dumps(result)  # Failed build details must remain journal/JSON serializable.


if __name__ == "__main__":
    unittest.main()
