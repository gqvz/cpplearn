"""Background job runner: one cancellable subprocess at a time with bounded live output."""
from __future__ import annotations

import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid

from . import core as cli
from .project_checks import PROJECT_ORDER, record_project_check

ROOT = Path(__file__).resolve().parents[1]
MAX_JOB_OUTPUT = 128 * 1024
MAX_JOB_JSON = 8 * 1024 * 1024
JOB_TIMEOUT_SECONDS = 6 * 60 * 60
TEST_ACTIONS = {"test", "practice-test", "project-test"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _validate_build_dir(root: Path, raw: str | None) -> Path:
    value = raw or ".blocksmith/web-build"
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    # Resolve parents but allow a not-yet-created final build directory.
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError("Build directory must stay inside the course project")
    relative = resolved.relative_to(root.resolve()).as_posix()
    if relative == ".blocksmith/web-build" and not candidate.is_symlink():
        return resolved
    if (resolved.parent == root.resolve() and resolved.name.startswith("cmake-build") and
            resolved.is_dir() and not candidate.is_symlink()):
        return resolved
    raise ValueError("Choose .blocksmith/web-build or an existing top-level cmake-build-* directory")


class JobManager:
    """One subprocess job at a time, with bounded live output retained for polling."""

    def __init__(self, root: Path, mutation_lock: threading.Lock):
        self.root = root.resolve()
        self.mutation_lock = mutation_lock
        self.lock = threading.RLock()
        self.jobs: OrderedDict[str, dict] = OrderedDict()
        self.active_id: str | None = None
        self.full_output: dict[str, dict[str, str]] = {}
        self.output_overflow: set[str] = set()
        self.processes: dict[str, subprocess.Popen] = {}
        self.workers: dict[str, threading.Thread] = {}

    def submit(self, payload: dict):
        action = payload.get("action")
        if not isinstance(action, str) or action not in TEST_ACTIONS | {"doctor", "audit"}:
            raise ValueError("action must be test, practice-test, project-test, doctor, or audit")
        stage = None
        through_value = payload.get("through", False)
        if not isinstance(through_value, bool):
            raise ValueError("through must be a boolean")
        through = through_value
        build_dir = None
        if action in TEST_ACTIONS:
            raw_stage = payload.get("stage")
            if not isinstance(raw_stage, str):
                raise ValueError("test jobs require a stage")
            try:
                stage = cli.stage_id(raw_stage)
            except (argparse.ArgumentTypeError, TypeError) as error:
                raise ValueError(str(error)) from error
            if action == "project-test" and stage not in PROJECT_ORDER:
                raise ValueError("Unknown server milestone")
            build_dir = _validate_build_dir(self.root, payload.get("build_dir"))
        elif payload.get("stage") is not None or through:
            raise ValueError("stage/through are only valid for test jobs")
        modernization = payload.get("modernization", False)
        if not isinstance(modernization, bool):
            raise ValueError("modernization must be a boolean")
        if action != "doctor" and modernization:
            raise ValueError("modernization is only valid for doctor jobs")

        if not self.mutation_lock.acquire(blocking=False):
            raise RuntimeError("Another course mutation is already active")
        try:
            with self.lock:
                if self.active_id is not None:
                    active = self.jobs.get(self.active_id, {})
                    if active.get("status") in {"queued", "running"}:
                        raise RuntimeError("Another course job is already active")
                job_id = uuid.uuid4().hex
                job = {
                    "job_id": job_id, "action": action, "stage": stage, "through": through,
                    "modernization": modernization,
                    "status": "queued", "created_at": _now(), "started_at": None,
                    "finished_at": None, "exit_code": None, "stdout": "", "stderr": "",
                    "stdout_truncated": False, "stderr_truncated": False, "result": None,
                }
                self.jobs[job_id] = job
                self.full_output[job_id] = {"stdout": "", "stderr": ""}
                self.active_id = job_id
                while len(self.jobs) > 100:
                    old_id, old_job = next(iter(self.jobs.items()))
                    if old_job.get("status") in {"queued", "running"}:
                        break
                    self.jobs.pop(old_id)
                    self.full_output.pop(old_id, None)
                    self.output_overflow.discard(old_id)
                thread = threading.Thread(target=self._run, args=(job_id, build_dir, modernization),
                                          daemon=True, name=f"blocksmith-job-{job_id[:8]}")
                self.workers[job_id] = thread
                thread.start()
                return self._snapshot(job)
        except Exception:
            self.mutation_lock.release()
            raise

    def cancel(self, job_id: str):
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None:
                return None, "missing"
            if job.get("status") not in {"queued", "running", "cancelling"}:
                return self._snapshot(job), "finished"
            job["cancel_requested"] = True
            job["status"] = "cancelling"
            proc = self.processes.get(job_id)
            snapshot = self._snapshot(job)
        if proc is not None:
            self._signal_process(proc, signal.SIGTERM)
            threading.Thread(target=self._escalate_cancel, args=(proc,), daemon=True,
                             name=f"blocksmith-cancel-{job_id[:8]}").start()
        return snapshot, "cancelling"

    @staticmethod
    def _signal_process(proc: subprocess.Popen, sig):
        if proc.poll() is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(proc.pid, sig)
            elif sig == signal.SIGTERM:
                proc.terminate()
            else:
                proc.kill()
        except (ProcessLookupError, PermissionError):
            pass

    def _escalate_cancel(self, proc: subprocess.Popen):
        time.sleep(5)
        if proc.poll() is None:
            self._signal_process(proc, signal.SIGKILL)

    def shutdown(self, wait_seconds=8):
        with self.lock:
            active = self.active_id
            workers = list(self.workers.values())
        if active is not None:
            self.cancel(active)
        deadline = time.monotonic() + wait_seconds
        for worker in workers:
            worker.join(max(0, deadline - time.monotonic()))

    def _append(self, job_id: str, field: str, chunk: str):
        with self.lock:
            job = self.jobs.get(job_id)
            if job:
                updated = job.get(field, "") + chunk
                if len(updated) > MAX_JOB_OUTPUT:
                    job[f"{field}_truncated"] = True
                job[field] = updated[-MAX_JOB_OUTPUT:]
                full = self.full_output.setdefault(job_id, {"stdout": "", "stderr": ""})
                if len(full[field]) + len(chunk) <= MAX_JOB_JSON:
                    full[field] += chunk
                else:
                    self.output_overflow.add(job_id)

    def _snapshot(self, job: dict):
        return json.loads(json.dumps(job))

    def get(self, job_id: str):
        with self.lock:
            item = self.jobs.get(job_id)
            return self._snapshot(item) if item else None

    def _argv(self, job: dict, build_dir: Path | None, modernization: bool):
        argv = [sys.executable, "-m", "blocksmith.worker", job["action"]]
        if job["action"] in TEST_ACTIONS:
            if job["through"]:
                argv += ["--through", job["stage"]]
            else:
                argv += [job["stage"]]
            argv += ["--build-dir", str(build_dir), "--json"]
        else:
            argv.append("--json")
            if job["action"] == "doctor" and modernization:
                argv.append("--modernization")
        return argv

    def _reader(self, job_id: str, pipe, field: str):
        try:
            for line in iter(pipe.readline, ""):
                self._append(job_id, field, line)
        finally:
            pipe.close()

    def _run(self, job_id: str, build_dir: Path | None, modernization: bool):
        with self.lock:
            job = self.jobs[job_id]
            job["started_at"] = _now()
            if job.get("cancel_requested"):
                job["status"] = "cancelled"
                job["result"] = {"status": "cancelled", "reason": "cancelled before process start"}
                job["finished_at"] = _now()
                if self.active_id == job_id:
                    self.active_id = None
                self.full_output.pop(job_id, None)
                self.mutation_lock.release()
                self.workers.pop(job_id, None)
                return
            job["status"] = "running"
        proc = None
        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = os.pathsep.join(
                [str(ROOT), *([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])])
            local_prefix = self.root / ".blocksmith/deps"
            existing_prefix = env.get("CMAKE_PREFIX_PATH", "")
            prefix_list = [p for p in existing_prefix.split(os.pathsep) if p]
            if local_prefix.is_dir() and str(local_prefix) not in prefix_list:
                prefix_list.insert(0, str(local_prefix))
            if prefix_list:
                env["CMAKE_PREFIX_PATH"] = os.pathsep.join(prefix_list)
            kwargs = {"cwd": self.root, "env": env, "stdout": subprocess.PIPE,
                      "stderr": subprocess.PIPE, "text": True, "bufsize": 1}
            if os.name == "posix":
                kwargs["start_new_session"] = True
            proc = subprocess.Popen(self._argv(job, build_dir, modernization), **kwargs)
            with self.lock:
                self.processes[job_id] = proc
                cancel_requested = self.jobs[job_id].get("cancel_requested", False)
                if cancel_requested:
                    self.jobs[job_id]["status"] = "cancelling"
            if cancel_requested:
                self._signal_process(proc, signal.SIGTERM)
                threading.Thread(target=self._escalate_cancel, args=(proc,), daemon=True).start()
            out_reader = threading.Thread(target=self._reader, args=(job_id, proc.stdout, "stdout"), daemon=True)
            err_reader = threading.Thread(target=self._reader, args=(job_id, proc.stderr, "stderr"), daemon=True)
            out_reader.start(); err_reader.start()
            try:
                returncode = proc.wait(timeout=JOB_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    import signal
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        proc.wait()
                else:
                    proc.terminate()
                    proc.wait(timeout=5)
                returncode = proc.returncode
                self._append(job_id, "stderr", "\nWeb job timed out and was terminated.\n")
                out_reader.join(timeout=5); err_reader.join(timeout=5)
                result = {"status": "failed", "reason": "timeout"}
                final_status = "failed"
            else:
                out_reader.join(timeout=5); err_reader.join(timeout=5)
                with self.lock:
                    complete_output = dict(self.full_output.get(job_id, {}))
                    output_overflow = job_id in self.output_overflow
                    cancel_requested = self.jobs[job_id].get("cancel_requested", False)
                if cancel_requested:
                    result, final_status = ({"status": "cancelled", "reason": "cancelled by user"},
                                            "cancelled")
                elif output_overflow:
                    result, final_status = ({"status": "failed", "reason":
                                             "CLI JSON exceeded the 8 MiB job-result limit"}, "failed")
                else:
                    result, final_status = self._interpret(job["action"], returncode,
                                                           complete_output.get("stdout", ""),
                                                           complete_output.get("stderr", ""), job)
            with self.lock:
                final = self.jobs[job_id]
                if final.get("cancel_requested"):
                    result, final_status = {"status": "cancelled", "reason": "cancelled by user"}, "cancelled"
                elif job["action"] == "project-test":
                    report = result.get("data")
                    if isinstance(report, dict) and report.get("milestones") and "fingerprint" in report:
                        record_project_check(self.root, report, report["fingerprint"])
                final["exit_code"] = returncode
                final["result"] = result
                final["status"] = final_status
                final.pop("cancel_requested", None)
                final["finished_at"] = _now()
                if self.active_id == job_id:
                    self.active_id = None
                self.full_output.pop(job_id, None)
                self.output_overflow.discard(job_id)
                self.processes.pop(job_id, None)
                self.workers.pop(job_id, None)
            self.mutation_lock.release()
        except Exception as error:  # keep service alive and make failures visible in poll response
            if proc is not None and proc.poll() is None:
                self._signal_process(proc, signal.SIGTERM)
            with self.lock:
                final = self.jobs[job_id]
                cancelled = final.get("cancel_requested", False)
                final["status"] = "cancelled" if cancelled else "failed"
                final["finished_at"] = _now()
                final["result"] = ({"status": "cancelled", "reason": "cancelled by user"} if cancelled
                                   else {"status": "failed", "reason": f"job backend error: {error}"})
                final.pop("cancel_requested", None)
                final["stderr"] = (final["stderr"] + f"\n{error}\n")[-MAX_JOB_OUTPUT:]
                if self.active_id == job_id:
                    self.active_id = None
                self.full_output.pop(job_id, None)
                self.output_overflow.discard(job_id)
                self.processes.pop(job_id, None)
                self.workers.pop(job_id, None)
            try:
                self.mutation_lock.release()
            except RuntimeError:
                pass

    def _interpret(self, action: str, returncode: int, stdout: str, stderr: str, job: dict):
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError as error:
            result = {"status": "failed", "reason": "CLI returned invalid JSON",
                      "parse_error": str(error), "stdout": stdout[-4000:], "stderr": stderr[-4000:]}
            return result, "failed"
        result = {"cli_status": "passed" if returncode == 0 else "failed", "data": parsed}
        if action == "project-test":
            status = parsed.get("status") if isinstance(parsed, dict) else None
            if status not in {"failed", "unsupported"}:
                status = "passed" if status == "passed" and returncode == 0 else "failed"
        elif action == "audit":
            status = "passed" if returncode == 0 and isinstance(parsed, dict) and parsed.get("complete") else "failed"
        elif action == "doctor":
            caps = parsed.get("capabilities", {}) if isinstance(parsed, dict) else {}
            required = (caps.get("c++20", {}).get("status"), caps.get("zlib", {}).get("status"))
            status = "passed" if required == ("supported", "supported") else "unsupported"
            result["required_capabilities"] = {"c++20": required[0], "zlib": required[1]}
            result["unsupported_capabilities"] = [name for name, item in caps.items()
                                                   if isinstance(item, dict) and item.get("status") != "supported"]
            if job.get("modernization") and result["unsupported_capabilities"] and status == "passed":
                status = "unsupported"
        else:
            rows = parsed if isinstance(parsed, list) else []
            failed = not rows
            unsupported = False
            for row in rows:
                if not isinstance(row, dict):
                    failed = True
                    continue
                stage = row.get("stage")
                required = [row.get("lab", {}).get("status"),
                            row.get("compile", {}).get("status")]
                if action == "test":
                    if row.get("unit", {}).get("status") != "not-required":
                        required.append(row.get("unit", {}).get("status"))
                    if stage in cli.wire_stages() and row.get("wire", {}).get("status") != "not-required":
                        required.append(row.get("wire", {}).get("status"))
                for value in required:
                    if value == "unsupported":
                        unsupported = True
                    elif value not in {"passed", "not-required"}:
                        failed = True
            if failed:
                status = "failed"
            elif unsupported:
                status = "unsupported"
            elif returncode == 0:
                status = "passed"
            else:
                status = "failed"
        result["status"] = status
        if returncode != 0:
            result["cli_exit_code"] = returncode
        return result, status

