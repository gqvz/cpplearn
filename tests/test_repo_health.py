"""Repository invariants that used to be separate commands (audit, lint, source sync)."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blocksmith import core, lint_lessons  # noqa: E402


class RepoHealth(unittest.TestCase):
    def test_audit_is_complete(self):
        self.assertEqual(core.audit()["issues"], [])

    def test_lessons_lint_clean(self):
        self.assertEqual(lint_lessons.lint(ROOT, core.ORDER), {})

    def test_generated_sources_are_current(self):
        proc = subprocess.run([sys.executable, str(ROOT / "tools/sync_readings.py"), "--check"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_fingerprint_is_reader_independent(self):
        """The web snapshot reads through a cache; it must hash exactly like the plain path."""
        for stage, category in (("01", "lab"), ("14a", "compile"), ("09", "wire"), ("09", "review")):
            info = core.get_stage(stage)
            lesson = ROOT / info["lesson"]
            cache = {}

            def read_bytes(path):
                if not path.is_file():
                    return None
                return cache.setdefault(path, path.read_bytes())

            def read_text(path):
                payload = read_bytes(path)
                return None if payload is None else payload.decode()

            files = core.fingerprint_inputs(ROOT, stage, category,
                                            core.lesson_dependencies(lesson, ROOT, read_text))
            cached = core.fingerprint_digest(
                ROOT, core.compiler_identity(), info,
                core.read_json(ROOT / "course_data/checks.json", {}).get(stage, []),
                core.read_json(ROOT / "course_data/compile_checks.json", {}).get(stage, []),
                files, read_bytes)
            self.assertEqual(cached, core.fingerprint(stage, category))
            self.assertTrue(any(p.name.endswith(".sources.md") for p in files))

    def test_worker_audit_exits_zero(self):
        proc = subprocess.run([sys.executable, "-m", "blocksmith.worker", "audit"], cwd=ROOT,
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
