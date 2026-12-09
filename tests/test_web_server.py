"""HTTP contract and security tests for the stdlib course web backend."""
from __future__ import annotations

from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blocksmith import server as web_server  # noqa: E402


class WebApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = web_server.WebApplication(ROOT)
        cls.server = web_server.create_server("127.0.0.1", 0, cls.app)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request(self, method="GET", path="/", body=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request_headers = dict(headers or {})
        if payload is not None:
            request_headers.setdefault("Content-Type", "application/json")
            request_headers.setdefault("Content-Length", str(len(payload)))
        connection.request(method, path, body=payload, headers=request_headers)
        response = connection.getresponse()
        data = response.read()
        status = response.status
        response_headers = dict(response.getheaders())
        connection.close()
        return status, response_headers, data

    def session(self):
        status, headers, data = self.request("GET", "/api/course")
        self.assertEqual(status, 200)
        payload = json.loads(data)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        return cookie, payload["csrf_token"]

    def post_headers(self, cookie, token, origin=True):
        values = {"Cookie": cookie, web_server.CSRF_HEADER: token}
        if origin:
            values["Origin"] = f"http://127.0.0.1:{self.port}"
        return values

    def test_stats_endpoint_and_hint_validation(self):
        status, _, data = self.request("GET", "/api/stats")
        self.assertEqual(status, 200)
        body = json.loads(data)
        self.assertIn("activity", body)
        self.assertIn("pass_rate", body)
        cookie, token = self.session()
        headers = self.post_headers(cookie, token)
        for payload in ({"stage": "nope", "level": 1}, {"stage": "01", "level": 9}):
            status, _, _ = self.request("POST", "/api/hints", payload, headers)
            self.assertEqual(status, 400)
        with patch.object(web_server.learning, "record_hint", return_value={"ok": True}) as record:
            status, _, _ = self.request("POST", "/api/hints",
                                        {"stage": "01", "level": 2}, headers)
        self.assertEqual(status, 201)
        record.assert_called_once()

    def test_course_and_lesson_views_separate_readings_and_hints(self):
        cookie, token = self.session()
        status, _, data = self.request("GET", "/api/course")
        self.assertEqual(status, 200)
        course = json.loads(data)
        self.assertEqual(len(course["stage_order"]), 80)
        self.assertTrue(course["reading_index"])
        document_paths = {item["path"] for item in course["documents"]}
        self.assertIn("docs/SERVER_CHECKS.md", document_paths)
        self.assertNotIn("docs/INSTRUCTOR.md", document_paths)
        first_stage = next(row for row in course["stages"] if row["id"] == "01")
        self.assertEqual(first_stage["required_categories"], ["lab", "unit"])
        status, _, data = self.request("GET", "/api/stages/27")
        self.assertEqual(status, 200)
        stage = json.loads(data)["stage"]
        self.assertEqual(stage["id"], "27")
        self.assertEqual([hint["level"] for hint in stage["hints"]], [1, 2, 3])
        self.assertTrue(stage["lesson_path"].endswith("27.md"))
        self.assertNotIn("Required review investigations", stage["lesson_markdown"])
        self.assertNotIn("Reading and exact source traceability", stage["lesson_markdown"])
        self.assertNotIn("lc8_1.objective", stage["lesson_markdown"])
        self.assertIn("27.review", {row["id"] for row in stage["reviews"]})

    def test_progress_reports_required_categories_without_rewriting_status(self):
        status, _, data = self.request("GET", "/api/progress")
        self.assertEqual(status, 200)
        result = json.loads(data)
        first = next(row for row in result["stages"] if row["stage"] == "01")
        self.assertEqual(first["required_categories"], ["lab", "unit"])
        self.assertIn(first["lab"], {"passed", "failed", "unsupported", "not-required",
                                     "not-run", "stale", "missing"})
        self.assertIn("review", result["summary"])

    def test_project_path_serves_integrated_labs_and_exact_source_work(self):
        status, _, data = self.request("GET", "/api/project")
        self.assertEqual(status, 200)
        project = json.loads(data)
        milestones = project["milestones"]
        self.assertEqual(len(milestones), 22)
        self.assertEqual([row["id"] for row in milestones[:4]], ["01", "04", "10", "07"])
        self.assertEqual(set(project["progress"]), {row["id"] for row in milestones})
        self.assertEqual(sum(len(row["labs"]) for row in milestones), 80)
        self.assertEqual(project["coverage"]["covered_count"], 640)
        self.assertEqual(project["coverage"]["source_objective_count"], 2127)
        status, _, content = self.request("GET", "/content/" + milestones[0]["path"])
        self.assertEqual(status, 200)
        self.assertIn(b"check-config", content)
        self.assertEqual(content.count(b"<details>"), 3)
        status, _, content = self.request("GET", "/api/project/labs/02")
        self.assertEqual(status, 200)
        lab = json.loads(content)
        self.assertEqual(lab["milestone"], "01")
        self.assertGreater(len(lab["objectives"]), 100)
        self.assertEqual({o["source"] for o in lab["objectives"]}, {"learncpp", "riptutorial"})
        status, _, content = self.request("GET", "/content/" + lab["path"])
        self.assertEqual(status, 200)
        self.assertIn(b"startup formatter", content)
        status, _, _ = self.request("GET", "/api/project/labs/99")
        self.assertEqual(status, 404)

    def test_project_jobs_reject_practice_stage_ids_and_preserve_results(self):
        cookie, token = self.session()
        status, _, _ = self.request("POST", "/api/jobs", {"action": "project-test", "stage": "65a"},
                                    self.post_headers(cookie, token))
        self.assertEqual(status, 400)
        report = {"status": "passed", "mode": "cumulative",
                  "milestones": [{"stage": "01", "status": "passed"}]}
        job = {"action": "project-test", "stage": "01", "through": True}
        args = self.app.jobs._argv(job, ROOT / ".blocksmith/web-build", False)
        self.assertEqual(args[3:6], ["project-test", "--through", "01"])
        result, status = self.app.jobs._interpret("project-test", 0, json.dumps(report), "", job)
        self.assertEqual(status, "passed")
        self.assertEqual(result["data"], report)
        _, status = self.app.jobs._interpret("project-test", 1, json.dumps(report), "", job)
        self.assertEqual(status, "failed")

    def test_batched_progress_preserves_cli_current_values(self):
        result = web_server.progress_snapshot(ROOT)
        for row in result["stages"]:
            for category in ("lab", "compile", "unit", "wire", "review", "client"):
                with self.subTest(stage=row["stage"], category=category):
                    self.assertEqual(row[category], web_server.cli.current(row["stage"], category))

    def test_source_objectives_are_paginated_and_include_traceability(self):
        status, _, data = self.request("GET", "/api/stages/07a/sources?source=learncpp&limit=7")
        self.assertEqual(status, 200)
        result = json.loads(data)
        self.assertGreater(result["total"], 7)
        self.assertEqual(len(result["objectives"]), 7)
        self.assertEqual(result["next_offset"], 7)
        row = result["objectives"][0]
        self.assertTrue(row["id"])
        self.assertTrue(row["exercises"] or row["review_evidence"] or row["practice"] or row["reflection"])
        self.assertIn("source_evidence", row)
        status, _, data = self.request("GET", "/api/sources?source=riptutorial&offset=0&limit=3")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(data)["objectives"]), 3)

    def test_stage_exercise_text_is_not_dropped_when_source_ids_link_to_it(self):
        status, _, data = self.request("GET", "/api/stages/39")
        self.assertEqual(status, 200)
        exercises = json.loads(data)["stage"]["exercises"]
        task = next((item for item in exercises if item.get("id") == "39.consteval.01"), None)
        self.assertIsNotNone(task)
        self.assertTrue(task.get("description") or task.get("prompt") or task.get("task"))

    def test_content_allowlist_blocks_code_private_and_traversal(self):
        allowed, _, body = self.request("GET", "/content/docs/SERVER_CHECKS.md")
        self.assertEqual(allowed, 200)
        self.assertTrue(body)
        for target in ("/content/learner/src/server.cpp", "/content/docs/INSTRUCTOR.md",
                       "/content/%2e%2e/etc/passwd", "/content/.blocksmith/history.json",
                       "/content/CMakeLists.txt"):
            with self.subTest(target=target):
                status, _, _ = self.request("GET", target)
                self.assertEqual(status, 404)
        with self.assertRaises(ValueError):
            web_server.create_server("0.0.0.0", 0)

    def test_mutations_require_same_origin_session_and_valid_token(self):
        cookie, token = self.session()
        status, _, _ = self.request("POST", "/api/jobs", {"action": "audit"},
                                    self.post_headers(cookie, token, origin=False))
        self.assertEqual(status, 403)
        status, _, _ = self.request("POST", "/api/jobs", {"action": "audit"},
                                    self.post_headers(cookie, "wrong"))
        self.assertEqual(status, 403)
        status, _, _ = self.request("POST", "/api/jobs", {"action": "unknown"},
                                    self.post_headers(cookie, token))
        self.assertEqual(status, 400)

    def test_explicit_interface_host_allows_requests_but_keeps_origin_and_csrf_checks(self):
        cookie, token = self.session()
        interface = "100.74.67.52"
        headers = {**self.post_headers(cookie, token), "Host": f"{interface}:{self.port}",
                   "Origin": f"http://{interface}:{self.port}"}
        with patch.object(self.server, "loopback_only", False), \
                patch.object(self.server, "bound_host", interface):
            status, _, body = self.request("GET", "/api/course", headers={"Host": headers["Host"]})
            self.assertEqual(status, 200)
            self.assertEqual(len(json.loads(body)["stages"]), 80)
            status, _, _ = self.request("GET", "/api/course", headers={"Host": f"100.74.67.53:{self.port}"})
            self.assertEqual(status, 403)
            # Invalid action reaches payload validation only after passing CSRF.
            status, _, _ = self.request("POST", "/api/jobs", {"action": "unknown"}, headers)
            self.assertEqual(status, 400)
            status, _, _ = self.request("POST", "/api/jobs", {"action": "unknown"},
                                        {**headers, "Origin": f"http://127.0.0.1:{self.port}"})
            self.assertEqual(status, 403)
            status, _, _ = self.request("POST", "/api/jobs", {"action": "unknown"},
                                        {**headers, web_server.CSRF_HEADER: "wrong"})
            self.assertEqual(status, 403)

    def test_bind_policy_requires_an_explicit_interface(self):
        for host in ("0.0.0.0", "::", "224.0.0.1", "example.com"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                web_server.create_server(host, 0, self.app)
        with patch.object(web_server, "CourseServer") as server_class:
            server_class.return_value.server_address = ("100.74.67.52", 8040)
            server = web_server.create_server("100.74.67.52", 8040, self.app)
            self.assertFalse(server.loopback_only)
            self.assertEqual(server.bound_host, "100.74.67.52")
            self.assertEqual(server_class.call_args.args[0], ("100.74.67.52", 8040))

    def test_oversize_body_is_rejected_before_read_and_connection_closes(self):
        cookie, token = self.session()
        connection = HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = self.post_headers(cookie, token)
        headers.update({"Content-Type": "application/json",
                        "Content-Length": str(web_server.MAX_BODY_BYTES + 1)})
        connection.request("POST", "/api/jobs", body=None, headers=headers)
        response = connection.getresponse()
        self.assertEqual(response.status, 413)
        response.read()
        self.assertIsNone(connection.sock)
        connection.close()

    def test_evidence_is_explicitly_self_reported_and_never_automated(self):
        cookie, token = self.session()
        status, _, _ = self.request("POST", "/api/evidence",
                                    {"stage": "27", "category": "review", "text": "too short"},
                                    self.post_headers(cookie, token))
        self.assertEqual(status, 400)
        with patch.object(web_server.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = "27: review evidence recorded as self-reported, with a content hash.\n"
            run.return_value.stderr = ""
            status, _, data = self.request("POST", "/api/evidence", {
                "stage": "27", "category": "review",
                "text": "I compared position-only and rotation-only updates, then verified that malformed input leaves the complete player snapshot unchanged.",
            }, self.post_headers(cookie, token))
        self.assertEqual(status, 201)
        result = json.loads(data)
        self.assertEqual(result["status"], "self-reported")
        self.assertFalse(result["automated_pass"])
        (ROOT / result["report_path"]).unlink(missing_ok=True)

    def test_full_job_json_can_exceed_display_preview_without_truncation(self):
        app = web_server.WebApplication(ROOT)
        manager = app.jobs
        padding = "x" * (web_server.MAX_JOB_OUTPUT + 32)
        payload = [{"stage": "01", "lab": {"status": "passed"},
                    "compile": {"status": "passed"}, "unit": {"status": "not-required"},
                    "wire": {"status": "not-required"}, "padding": padding}]
        output = json.dumps(payload)
        job = {"through": False}
        identifier = "a" * 32
        manager.jobs[identifier] = {"stdout": "", "stdout_truncated": False}
        manager.full_output[identifier] = {"stdout": "", "stderr": ""}
        manager._append(identifier, "stdout", output)
        self.assertTrue(manager.jobs[identifier]["stdout_truncated"])
        self.assertEqual(len(manager.jobs[identifier]["stdout"]), web_server.MAX_JOB_OUTPUT)
        self.assertEqual(manager.full_output[identifier]["stdout"], output)
        result, status = manager._interpret("test", 0, output, "", job)
        self.assertEqual(status, "passed")
        self.assertGreater(len(output), web_server.MAX_JOB_OUTPUT)
        self.assertEqual(result["status"], "passed")

    def test_job_interpretation_keeps_unsupported_distinct(self):
        row = {"stage": "65a", "lab": {"status": "passed"},
               "compile": {"status": "unsupported"}, "unit": {"status": "not-required"},
               "wire": {"status": "not-required"}}
        result, status = self.app.jobs._interpret("test", 1, json.dumps([row]), "", {})
        self.assertEqual(status, "unsupported")
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["cli_exit_code"], 1)

    def test_modernization_doctor_does_not_hide_unsupported_features(self):
        data = {"capabilities": {"c++20": {"status": "supported"},
                                 "zlib": {"status": "supported"},
                                 "c++23-modules": {"status": "unsupported"}}}
        result, status = self.app.jobs._interpret("doctor", 0, json.dumps(data), "",
                                                  {"modernization": True})
        self.assertEqual(status, "unsupported")
        self.assertEqual(result["unsupported_capabilities"], ["c++23-modules"])

    def test_async_audit_job_runs_cli_and_returns_parsed_result(self):
        cookie, token = self.session()
        status, _, data = self.request("POST", "/api/jobs", {"action": "audit"},
                                       self.post_headers(cookie, token))
        self.assertEqual(status, 202)
        job_id = json.loads(data)["job_id"]
        import time
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            status, _, data = self.request("GET", f"/api/jobs/{job_id}")
            self.assertEqual(status, 200)
            job = json.loads(data)
            if job["status"] not in {"queued", "running"}:
                break
            time.sleep(0.05)
        self.assertEqual(job["status"], "passed", job)
        self.assertTrue(job["result"]["data"]["complete"])
        self.assertIsNone(self.app.jobs.active_id)

    def test_cancel_terminates_a_controlled_job_without_calling_it_a_pass(self):
        cookie, token = self.session()
        manager = self.app.jobs
        original_argv = manager._argv
        manager._argv = lambda *args: [sys.executable, "-c",
                                       "import time; print('controlled job started', flush=True); time.sleep(30)"]
        try:
            status, _, data = self.request("POST", "/api/jobs", {"action": "audit"},
                                           self.post_headers(cookie, token))
            self.assertEqual(status, 202)
            job_id = json.loads(data)["job_id"]
            import time
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                status, _, data = self.request("GET", f"/api/jobs/{job_id}")
                job = json.loads(data)
                if job["status"] == "running":
                    break
                time.sleep(0.02)
            self.assertEqual(job["status"], "running")
            second_status, _, _ = self.request("POST", "/api/jobs", {"action": "audit"},
                                                self.post_headers(cookie, token))
            self.assertEqual(second_status, 409)
            evidence_status, _, _ = self.request("POST", "/api/evidence", {
                "stage": "27", "category": "review", "text": "This evidence write is deliberately blocked while another course operation is active."
            }, self.post_headers(cookie, token))
            self.assertEqual(evidence_status, 409)
            status, _, data = self.request("POST", f"/api/jobs/{job_id}/cancel", {},
                                           self.post_headers(cookie, token))
            self.assertEqual(status, 202)
            self.assertEqual(json.loads(data)["status"], "cancelling")
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                status, _, data = self.request("GET", f"/api/jobs/{job_id}")
                job = json.loads(data)
                if job["status"] not in {"queued", "running", "cancelling"}:
                    break
                time.sleep(0.02)
            self.assertEqual(job["status"], "cancelled", job)
            self.assertEqual(job["result"]["status"], "cancelled")
            self.assertNotEqual(job["status"], "passed")
            self.assertIsNone(manager.active_id)
        finally:
            manager._argv = original_argv
            manager.shutdown()


if __name__ == "__main__":
    unittest.main()
