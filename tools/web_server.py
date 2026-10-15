"""Local web/API backend for the Blocksmith course, loopback by default.

The server is a read-only lesson browser plus a narrow adapter over the existing
course CLI. It never edits learner C++ files and only exposes an explicit set of
lesson/document resources.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit
import uuid

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import course_cli as cli  # noqa: E402

WEB_ROOT = ROOT / "web"
MAX_BODY_BYTES = 1024 * 1024
MAX_CONTENT_BYTES = 12 * 1024 * 1024
MAX_JOB_OUTPUT = 128 * 1024
MAX_JOB_JSON = 8 * 1024 * 1024
JOB_TIMEOUT_SECONDS = 6 * 60 * 60
SESSION_COOKIE = "blocksmith_session"
CSRF_HEADER = "X-Blocksmith-CSRF"
STAGE_RE = re.compile(r"\d{1,2}[ab]?")
JOB_RE = re.compile(r"[0-9a-f]{32}")
PRIVATE_PARTS = {
    ".git", ".blocksmith", "instructor_artifacts", "instructor-artifacts",
    "private_refs", "private-refs", "root-validation", "historical-snapshots",
    "client-evidence", "build", "build-debug", "build-release", "cmake-build-debug",
}
PRIVATE_DOC_PATTERNS = re.compile(r"^INSTRUCTOR\.md$", re.IGNORECASE)
STATIC_SUFFIXES = {".html", ".js", ".css", ".svg", ".png", ".jpg", ".jpeg",
                   ".webp", ".ico", ".woff", ".woff2", ".ttf", ".map"}
_SOURCE_CACHE: dict[str, tuple[tuple[int, int, int], dict]] = {}
_SOURCE_CACHE_LOCK = threading.RLock()


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def _source_inventory(source: str):
    path = ROOT / f"course_data/coverage-{source}.json"
    for _ in range(2):
        try:
            before = path.stat()
        except FileNotFoundError:
            return {}
        signature = (before.st_mtime_ns, before.st_size, before.st_ino)
        with _SOURCE_CACHE_LOCK:
            cached = _SOURCE_CACHE.get(source)
            if cached and cached[0] == signature:
                return cached[1]
            try:
                payload = path.read_bytes()
                after = path.stat()
            except FileNotFoundError:
                continue
            if (after.st_mtime_ns, after.st_size, after.st_ino) != signature:
                continue
            inventory = json.loads(payload)
            _SOURCE_CACHE[source] = (signature, inventory)
            return inventory
    raise RuntimeError(f"Source inventory changed while reading: {path.name}")


def _as_list(raw):
    if isinstance(raw, dict):
        return raw.get("supported_stages", [])
    return raw if isinstance(raw, list) else []


def _contract(path: Path, stage: str):
    raw = _read_json(path, {})
    contracts = raw.get("contracts", {}) if isinstance(raw, dict) else {}
    return {
        "supported": stage in _as_list(raw),
        "contract": contracts.get(stage),
    }


def _required_category_map(stage_ids, compile_checks=None, offline=None, wire=None):
    if compile_checks is None:
        compile_checks = _read_json(ROOT / "course_data/compile_checks.json", {})
    if offline is None:
        offline = _as_list(_read_json(ROOT / "tests/offline_stages.json", []))
    if wire is None:
        wire = _as_list(_read_json(ROOT / "tests/wire_stages.json", []))
    result = {}
    for stage_id in stage_ids:
        required = ["lab"]
        if compile_checks.get(stage_id):
            required.append("compile")
        if stage_id in {"07", "08", "09"} or stage_id in offline:
            required.append("unit")
        if stage_id in wire:
            required.append("wire")
        result[stage_id] = required
    return result


def _required_categories(stage_id: str):
    return _required_category_map([stage_id])[stage_id]


def _strip_markdown_sections(text: str) -> str:
    """Remove generated navigation sections while preserving authored lesson text."""
    remove_names = {
        "reading", "reading and exact source traceability", "hints", "progressive hints",
        "evidence status", "validation status", "automated evidence status",
        "required review investigations", "generated source-objective crosswalk",
        "learncpp exception-boundary reading", "learncpp exception-relocation reading",
    }
    lines = text.splitlines()
    kept: list[str] = []
    skip_level: int | None = None
    for line in lines:
        heading = re.match(r"^(#{2,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            level = len(heading.group(1))
            title = re.sub(r"[`*_]", "", heading.group(2)).strip().casefold()
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and title in remove_names:
                skip_level = level
                continue
        if skip_level is None:
            kept.append(line)
    return "\n".join(kept).strip() + "\n"


def _source_objectives(stage_id: str):
    result = []
    for source in ("learncpp", "riptutorial"):
        inventory = _source_inventory(source)
        for entry in inventory.get("entries", []):
            for objective in entry.get("objectives", []):
                if (objective.get("teaching_stage") != stage_id and
                        stage_id not in objective.get("application_stages", [])):
                    continue
                evidence = objective.get("source_evidence", {})
                location = {key: evidence[key] for key in
                            ("url", "chapter", "section", "printed_page", "pdf_page",
                             "toc_title", "content_sha256") if evidence.get(key) is not None}
                if source == "learncpp":
                    location.setdefault("url", entry.get("url"))
                    location.setdefault("title", entry.get("title"))
                else:
                    location.setdefault("chapter", entry.get("chapter"))
                    if entry.get("pdf_page") is not None:
                        location.setdefault("pdf_page", entry["pdf_page"])
                    location.setdefault("title", entry.get("title"))
                result.append({
                    "source": source,
                    "id": objective.get("id"),
                    "title": evidence.get("toc_title", entry.get("title")),
                    "description": objective.get("description", ""),
                    "exercises": objective.get("exercises", []),
                    "checks": objective.get("checks", []),
                    "review_evidence": objective.get("review_evidence", []),
                    "location": location,
                    "version": objective.get("version"),
                    "duplicates": objective.get("duplicates", []),
                    "authoring_state": objective.get("authoring_state"),
                    "concept_id": objective.get("concept_id"),
                    "concept_label": objective.get("concept_label"),
                    "reconciliation_state": objective.get("reconciliation_state"),
                    "reconciliation_rationale": objective.get("reconciliation_rationale"),
                    "related_concept_ids": objective.get("related_concept_ids", []),
                    "correction": objective.get("correction"),
                    "body_review": objective.get("body_review"),
                    "source_evidence": evidence,
                    "required_review_evidence": objective.get("required_review_evidence"),
                    "exercise": objective.get("exercise"),
                })
    return result


def _all_source_objectives(source: str):
    inventory = _source_inventory(source)
    rows = []
    for entry in inventory.get("entries", []):
        for objective in entry.get("objectives", []):
            evidence = objective.get("source_evidence", {})
            rows.append({
                "source": source,
                "id": objective.get("id"),
                "title": evidence.get("toc_title", entry.get("title")),
                "description": objective.get("description", ""),
                "stage": objective.get("teaching_stage"),
                "teaching_stage": objective.get("teaching_stage"),
                "application_stages": objective.get("application_stages", []),
                "exercises": objective.get("exercises", []),
                "checks": objective.get("checks", []),
                "review_evidence": objective.get("review_evidence", []),
                "concept_id": objective.get("concept_id"),
                "concept_label": objective.get("concept_label"),
                "related_concept_ids": objective.get("related_concept_ids", []),
                "version": objective.get("version"),
                "duplicates": objective.get("duplicates", []),
                "correction": objective.get("correction"),
                "body_review": objective.get("body_review"),
                "required_review_evidence": objective.get("required_review_evidence"),
                "exercise": objective.get("exercise"),
                "source_evidence": evidence,
                "location": {
                    "url": evidence.get("url", entry.get("url")),
                    "chapter": evidence.get("chapter", entry.get("chapter")),
                    "section": evidence.get("section"),
                    "printed_page": evidence.get("printed_page"),
                    "pdf_page": evidence.get("pdf_page", entry.get("pdf_page")),
                    "content_sha256": evidence.get("content_sha256"),
                },
            })
    return rows


def _pagination(query, default_limit=100, max_limit=200):
    try:
        offset = int(query.get("offset", ["0"])[0])
        limit = int(query.get("limit", [str(default_limit)])[0])
    except (TypeError, ValueError) as error:
        raise ValueError("offset and limit must be integers") from error
    if offset < 0 or not 1 <= limit <= max_limit:
        raise ValueError(f"offset must be nonnegative and limit must be 1..{max_limit}")
    return offset, limit


def _readings(stage_id: str):
    readings: dict[tuple[str, str], dict] = {}
    for source in ("learncpp", "riptutorial"):
        inventory = _source_inventory(source)
        for entry in inventory.get("entries", []):
            assigned = [obj for obj in entry.get("objectives", [])
                        if obj.get("teaching_stage") == stage_id or
                        stage_id in obj.get("application_stages", [])]
            if not assigned:
                continue
            key = (source, entry.get("id", entry.get("url", str(entry.get("chapter")))))
            pages = sorted({obj.get("source_evidence", {}).get("pdf_page", entry.get("pdf_page"))
                            for obj in assigned} - {None})
            row = readings.setdefault(key, {
                "source": source,
                "title": entry.get("title", ""),
                "url": entry.get("url") if source == "learncpp" else None,
                "chapter": entry.get("chapter") if source == "riptutorial" else None,
                "pages": [],
                "objective_count": 0,
            })
            row["pages"] = sorted(set(row["pages"]) | set(pages))
            row["objective_count"] += len(assigned)
    return list(readings.values())


def _reviews(stage):
    return stage.get("reviews", [])


def _stage_payload(stage_id: str):
    stage = cli.get_stage(stage_id)
    lesson_path = ROOT / stage.get("lesson", f"course_data/lessons/{stage_id}.md")
    lesson = cli.lesson_view(stage, include_sources=False)
    lesson = _strip_markdown_sections(lesson)
    summaries = {key: stage.get(key) for key in
                 ("id", "title", "module", "prerequisites", "concepts", "objective", "version")
                 if key in stage}
    raw_hints = stage.get("hints", [])
    if isinstance(raw_hints, dict):
        hints = [{"level": index, "text": raw_hints.get(key, "")}
                 for index, key in enumerate(("conceptual", "structural", "pseudocode"), 1)]
    else:
        hints = [{"level": index, "text": hint if isinstance(hint, str) else hint.get("text", "")}
                 for index, hint in enumerate(raw_hints, 1)]
    compile_cases = _read_json(ROOT / "course_data/compile_checks.json", {}).get(stage_id, [])
    compile_contracts = [{key: case.get(key) for key in
                          ("name", "file", "additional_sources", "required_headers", "task",
                           "standard", "c_standard", "expect", "capability_id") if key in case}
                         for case in compile_cases]
    return {
        "stage": {
            **summaries,
            "lesson_path": stage.get("lesson", f"course_data/lessons/{stage_id}.md"),
            "lesson_markdown": lesson,
            "hints": hints,
            "exercises": stage.get("exercises", []),
            "reviews": stage.get("reviews", []),
        },
        "readings": _readings(stage_id),
        "contracts": {
            "compile": compile_contracts,
            "offline": _contract(ROOT / "tests/offline_stages.json", stage_id),
            "wire": _contract(ROOT / "tests/wire_stages.json", stage_id),
        },
        "lesson_exists": lesson_path.is_file(),
    }


def _build_choices():
    choices = [{"path": ".blocksmith/web-build", "label": "Blocksmith web build", "exists":
                (ROOT / ".blocksmith/web-build").is_dir(), "default": True}]
    for path in sorted(ROOT.glob("cmake-build*")):
        if path.is_dir() and not path.is_symlink():
            choices.append({"path": path.relative_to(ROOT).as_posix(),
                            "label": path.name + " (existing CLion build)", "exists": True,
                            "default": False})
    return choices


def _public_documents(root: Path = ROOT):
    candidates = [root / "README.md", root / "learner/README.md", root / "cplusplus.pdf",
                  root / "sources/cplusplus.pdf"]
    candidates.extend((root / "docs").glob("*.md"))
    candidates.extend((root / "docs").glob("*.pdf"))
    candidates.extend((root / "sources/protocol").glob("*.json"))
    rows = []
    for candidate in sorted(set(candidates)):
        relative = candidate.relative_to(root).as_posix()
        if allowed_content_path(root, relative) is None:
            continue
        suffix = candidate.suffix.lower()
        title = candidate.stem.replace("_", " ").replace("-", " ").title()
        if suffix == ".md":
            try:
                first_heading = next((line.lstrip("# ").strip()
                                      for line in candidate.read_text(encoding="utf-8").splitlines()
                                      if line.startswith("# ")), None)
                if first_heading:
                    title = first_heading
            except (OSError, UnicodeDecodeError):
                continue
        rows.append({"path": relative, "title": title, "type": suffix.lstrip("."),
                     "href": "/content/" + quote(relative, safe="/")})
    return rows


def _course_payload(csrf_token: str):
    stages = cli.catalog()
    stage_order = [stage["id"] for stage in stages]
    required_map = _required_category_map(stage_order)
    prefix = os.environ.get("CMAKE_PREFIX_PATH", "")
    local_prefix = ROOT / ".blocksmith/deps"
    prefixes = [p for p in prefix.split(os.pathsep) if p]
    if local_prefix.is_dir() and str(local_prefix) not in prefixes:
        prefixes.insert(0, str(local_prefix))
    reading_index = []
    for source in ("learncpp", "riptutorial"):
        inventory = _source_inventory(source)
        for entry in inventory.get("entries", []):
            by_stage: dict[str, list] = {}
            for obj in entry.get("objectives", []):
                assignments = [obj.get("teaching_stage"), *obj.get("application_stages", [])]
                for identifier in assignments:
                    if identifier in stage_order:
                        by_stage.setdefault(identifier, []).append(obj)
            for identifier, assigned in by_stage.items():
                pages = sorted({obj.get("source_evidence", {}).get("pdf_page", entry.get("pdf_page"))
                                for obj in assigned} - {None})
                reading_index.append({"stage": identifier, "source": source,
                                      "id": entry.get("id", entry.get("url")),
                                      "title": entry.get("title", ""),
                                      "url": entry.get("url") if source == "learncpp" else None,
                                      "chapter": entry.get("chapter") if source == "riptutorial" else None,
                                      "pages": pages})
    return {
        "title": "Blocksmith",
        "stage_order": stage_order,
        "stages": [{**{key: stage.get(key) for key in
                        ("id", "title", "module", "objective", "prerequisites", "concepts")},
                    "required_categories": required_map[stage["id"]],
                    "self_reported_categories": ["review", "client"]}
                   for stage in stages],
        "reading_index": reading_index,
        "documents": _public_documents(),
        "project": {
            "root": str(ROOT),
            "cmake_file": "CMakeLists.txt",
            "default_build_dir": ".blocksmith/web-build",
            "build_dirs": _build_choices(),
            "cmake_prefix_path": prefixes,
        },
        "categories": {"automated": ["lab", "compile", "unit", "wire"],
                       "self_reported": ["review", "client"]},
        "csrf_token": csrf_token,
    }


def _private_or_build_component(parts: tuple[str, ...]) -> bool:
    for part in parts:
        low = part.casefold()
        if low in PRIVATE_PARTS or low.startswith(("build-", "cmake-build")):
            return True
    return False


def allowed_content_path(root: Path, relative: str) -> Path | None:
    """Resolve only explicitly public content classes, never source/build/private trees."""
    if not relative or "\x00" in relative:
        return None
    decoded = unquote(relative)
    pure = Path(decoded)
    if pure.is_absolute() or ".." in pure.parts or _private_or_build_component(pure.parts):
        return None
    try:
        path = (root / pure).resolve(strict=True)
        root_resolved = root.resolve()
        if not path.is_relative_to(root_resolved) or not path.is_file():
            return None
        rel = path.relative_to(root_resolved)
        parts = rel.parts
        rel_posix = rel.as_posix()
        allowed = (
            len(parts) >= 3 and parts[0] == "course_data" and parts[1] == "lessons" and
            path.suffix.lower() == ".md"
        ) or (
            len(parts) >= 2 and parts[0] == "docs" and path.suffix.lower() in {".md", ".pdf"} and
            not PRIVATE_DOC_PATTERNS.search(path.name)
        ) or rel_posix in {"README.md", "learner/README.md", "cplusplus.pdf", "sources/cplusplus.pdf"} or (
            parts[:2] == ("sources", "protocol") and path.suffix.lower() == ".json" and
            path.name in {"protocol.json", "version.json", "freeze.json"}
        )
        return path if allowed else None
    except (OSError, ValueError):
        return None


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


def _valid_loopback_host(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class _ChangingProjectSnapshot(Exception):
    pass


def progress_snapshot(root: Path = ROOT):
    """Compute CLI-equivalent current() statuses with request-local parsed-data caches.

    No fingerprint result is cached across requests. Files are checked for a stable stat
    signature while read; a concurrent source edit triggers one whole-snapshot retry.
    """
    root = root.resolve()
    for attempt in range(2):
        try:
            byte_cache: dict[Path, bytes | None] = {}
            watched: dict[Path, tuple | None] = {}

            def signature(path: Path):
                try:
                    stat = path.stat()
                except FileNotFoundError:
                    return None
                return (stat.st_mtime_ns, stat.st_size, stat.st_ino, stat.st_mode)

            def watch(path: Path):
                if path not in watched:
                    watched[path] = signature(path)

            def stable_bytes(path: Path):
                if path in byte_cache:
                    return byte_cache[path]
                watch(path)
                before = watched[path]
                if before is None:
                    byte_cache[path] = None
                    return None
                payload = path.read_bytes()
                after = signature(path)
                if before != after:
                    raise _ChangingProjectSnapshot(str(path))
                byte_cache[path] = payload
                return payload

            def stable_json(path: Path, default):
                payload = stable_bytes(path)
                return default if payload is None else json.loads(payload)

            def lesson_dependencies(lesson: Path):
                pending, visited = [lesson], set()
                while pending:
                    path = pending.pop().resolve()
                    if path in visited or not path.is_relative_to(root):
                        continue
                    visited.add(path)
                    if path.suffix != ".md":
                        continue
                    payload = stable_bytes(path)
                    if payload is None:
                        continue
                    for target in re.findall(r"\]\(([^)]+)\)", payload.decode("utf-8")):
                        target = target.split("#", 1)[0].strip().strip("<>")
                        if not target or "://" in target or target.startswith("mailto:"):
                            continue
                        linked = path.parent / target
                        if linked.suffix == ".md":
                            pending.append(linked)
                return visited

            compiler = cli.compiler_identity()
            raw_stages = stable_json(root / "course_data/stages.json", [])
            stages = raw_stages if isinstance(raw_stages, list) else raw_stages.get("stages", [])
            stage_map = {stage["id"]: stage for stage in stages}
            checks = stable_json(root / "course_data/checks.json", {})
            compile_checks = stable_json(root / "course_data/compile_checks.json", {})
            offline = _as_list(stable_json(root / "tests/offline_stages.json", []))
            wire = _as_list(stable_json(root / "tests/wire_stages.json", []))
            state = stable_json(root / ".blocksmith/history.json",
                                {"schema_version": 1, "runs": []})
            runs_by_key: dict[tuple[str, str], list] = {}
            for run in state.get("runs", []):
                runs_by_key.setdefault((run.get("stage"), run.get("category")), []).append(run)
            fingerprint_cache = {}

            def fingerprint(stage_id: str, category: str):
                key = (stage_id, category)
                if key in fingerprint_cache:
                    return fingerprint_cache[key]
                stage = stage_map[stage_id]
                files = {root / "CMakeLists.txt", root / "tools/course_cli.py",
                         root / "tools/modernization.py", root / "sources/dependencies.lock.json",
                         root / "learner/labs" / f"{stage_id}.cpp"}
                files.update((root / "learner/include").rglob("*"))
                lesson = root / stage.get("lesson", f"course_data/lessons/{stage_id}.md")
                files.update(lesson_dependencies(lesson))
                if category == "lab":
                    files.update((root / "tests/lab_driver.cpp", root / "tools/check_lab.py"))
                elif category == "compile":
                    files.update((root / "learner/investigations" / stage_id).rglob("*"))
                else:
                    files.update((root / "learner/src").rglob("*"))
                    files.update({root / "tests/wire.py", root / "tests/offline.py",
                                  root / "tests/wire_stages.json", root / "tests/offline_stages.json",
                                  root / "tests/protocol_unit.cpp"})
                    files.update((root / "sources/protocol").rglob("*"))
                if category in ("review", "client"):
                    files.update((root / "learner/src").rglob("*"))
                digest = hashlib.sha256()
                digest.update(compiler.encode())
                digest.update(json.dumps(stage, sort_keys=True).encode())
                digest.update(json.dumps(checks.get(stage_id, []), sort_keys=True).encode())
                digest.update(json.dumps(compile_checks.get(stage_id, []), sort_keys=True).encode())
                for path in sorted(files):
                    watch(path)
                    payload = stable_bytes(path) if path.is_file() else None
                    if payload is not None:
                        digest.update(str(path.relative_to(root)).encode())
                        digest.update(payload)
                value = digest.hexdigest()
                fingerprint_cache[key] = value
                return value

            def current(stage_id, category):
                runs = runs_by_key.get((stage_id, category), [])
                if not runs:
                    return "not-run"
                latest = runs[-1]
                if latest.get("fingerprint") != fingerprint(stage_id, category):
                    return "stale"
                if "evidence_path" in latest:
                    evidence = Path(latest["evidence_path"])
                    if not evidence.is_file():
                        return "stale"
                    if hashlib.sha256(stable_bytes(evidence) or b"").hexdigest() != latest.get("evidence_sha256"):
                        return "stale"
                return latest.get("result", {}).get("status", "stale")

            required_map = _required_category_map(cli.ORDER, compile_checks, offline, wire)
            statuses = [
                {"stage": identifier,
                 "required_categories": required_map[identifier],
                 **{category: current(identifier, category)
                    for category in ("lab", "compile", "unit", "wire", "review", "client")}}
                for identifier in cli.ORDER
            ]
            counts = {}
            for category in ("lab", "compile", "unit", "wire", "review", "client"):
                bucket = {}
                for item in statuses:
                    bucket[item[category]] = bucket.get(item[category], 0) + 1
                counts[category] = bucket
            for path, before in watched.items():
                if signature(path) != before:
                    raise _ChangingProjectSnapshot(str(path))
            return {"stages": statuses, "summary": counts,
                    "evidence_note": "Review and real-client entries are self-reported evidence, never automated passes."}
        except (OSError, json.JSONDecodeError, UnicodeDecodeError, _ChangingProjectSnapshot):
            if attempt == 1:
                raise
    raise RuntimeError("Unable to obtain a stable progress snapshot")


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
        if action not in {"test", "doctor", "audit"}:
            raise ValueError("action must be test, doctor, or audit")
        stage = None
        through_value = payload.get("through", False)
        if not isinstance(through_value, bool):
            raise ValueError("through must be a boolean")
        through = through_value
        build_dir = None
        if action == "test":
            raw_stage = payload.get("stage")
            if not isinstance(raw_stage, str):
                raise ValueError("test jobs require a stage")
            try:
                stage = cli.stage_id(raw_stage)
            except (argparse.ArgumentTypeError, TypeError) as error:
                raise ValueError(str(error)) from error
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
        script = self.root / "tools/course_cli.py"
        argv = [sys.executable, str(script), job["action"]]
        if job["action"] == "test":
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
        if action == "audit":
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
            failed = False
            unsupported = False
            for row in rows:
                if not isinstance(row, dict):
                    failed = True
                    continue
                stage = row.get("stage")
                required = [row.get("lab", {}).get("status"),
                            row.get("compile", {}).get("status")]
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


def _now():
    return datetime.now(timezone.utc).isoformat()


class WebApplication:
    def __init__(self, root: Path = ROOT):
        self.root = root.resolve()
        self.web_root = self.root / "web"
        self.sessions: dict[str, str] = {}
        self.session_lock = threading.RLock()
        self.mutation_lock = threading.Lock()
        self.jobs = JobManager(self.root, self.mutation_lock)

    def session_for(self, cookie_header: str | None):
        cookies = {}
        for item in (cookie_header or "").split(";"):
            if "=" in item:
                key, value = item.strip().split("=", 1)
                cookies[key] = value
        session_id = cookies.get(SESSION_COOKIE, "")
        with self.session_lock:
            token = self.sessions.get(session_id)
            if token:
                return session_id, token, False
            session_id, token = secrets.token_urlsafe(24), secrets.token_urlsafe(32)
            self.sessions[session_id] = token
            return session_id, token, True

    def token_matches(self, cookie_header: str | None, supplied: str | None):
        session_id, token, _ = self.session_for(cookie_header)
        return bool(supplied and secrets.compare_digest(token, supplied)), session_id, token


def make_handler(app: WebApplication):
    class Handler(BaseHTTPRequestHandler):
        server_version = "BlocksmithLocal/1"
        sys_version = ""

        def log_message(self, fmt, *args):
            # Keep the server quiet in interactive use; failures are returned through HTTP.
            return

        def _send(self, status: int, data: bytes, content_type="application/json; charset=utf-8",
                  extra_headers: dict | None = None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if content_type.startswith("application/json"):
                self.send_header("Cache-Control", "no-store")
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _json(self, status: int, obj, extra_headers=None):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), extra_headers=extra_headers)

        def _error(self, status: int, message: str):
            self._json(status, {"error": message})

        def _request_host_allowed(self):
            try:
                address = ipaddress.ip_address(self.client_address[0].split("%", 1)[0])
                if self.server.loopback_only and not address.is_loopback:
                    return False
            except ValueError:
                return False
            raw_host = self.headers.get("Host", "")
            try:
                parsed = urlsplit("//" + raw_host)
                host = (parsed.hostname or "").lower()
                port = parsed.port or 80
                if parsed.username is not None or parsed.password is not None:
                    return False
            except ValueError:
                return False
            host_allowed = (_valid_loopback_host(host) if self.server.loopback_only
                            else host == self.server.bound_host)
            return host_allowed and port == self.server.server_port

        def _same_origin_and_csrf(self):
            if not self._request_host_allowed():
                return False, None, None
            raw_host = self.headers.get("Host", "")
            try:
                host = urlsplit("//" + raw_host).hostname
                origin = urlsplit(self.headers.get("Origin", ""))
                origin_port = origin.port or (80 if origin.scheme == "http" else 443)
            except ValueError:
                return False, None, None
            if (origin.scheme != "http" or origin.hostname != host or
                    origin_port != self.server.server_port or origin.path or origin.query or origin.fragment):
                return False, None, None
            match, session_id, token = app.token_matches(self.headers.get("Cookie"),
                                                         self.headers.get(CSRF_HEADER))
            return match, session_id, token

        def _set_session_cookie(self, session_id: str):
            return {"Set-Cookie": f"{SESSION_COOKIE}={session_id}; Path=/; HttpOnly; SameSite=Strict"}

        def _read_body(self):
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                raise ValueError("Content-Length is required")
            try:
                length = int(raw_len)
            except ValueError as error:
                raise ValueError("Invalid Content-Length") from error
            if length < 0 or length > MAX_BODY_BYTES:
                raise OverflowError("Request body exceeds the 1 MiB limit")
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("Incomplete request body")
            try:
                value = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError("Body must be valid UTF-8 JSON") from error
            if not isinstance(value, dict):
                raise ValueError("JSON request body must be an object")
            return value

        def do_GET(self):
            if not self._request_host_allowed():
                self._error(HTTPStatus.FORBIDDEN, "Host must match the configured bind address and port")
                return
            parsed = urlsplit(self.path)
            path = unquote(parsed.path).rstrip("/") or "/"
            if path == "/api/course":
                session_id, token, created = app.session_for(self.headers.get("Cookie"))
                try:
                    payload = _course_payload(token)
                except (OSError, ValueError, RuntimeError) as error:
                    self._error(HTTPStatus.SERVICE_UNAVAILABLE, f"Course data is temporarily unavailable: {error}")
                    return
                self._json(HTTPStatus.OK, payload, self._set_session_cookie(session_id))
                return
            if path == "/api/progress":
                snapshot = self._progress()
                if snapshot is not None:
                    self._json(HTTPStatus.OK, snapshot)
                return
            if path == "/api/history":
                try:
                    self._json(HTTPStatus.OK, cli.history())
                except (OSError, json.JSONDecodeError) as error:
                    self._error(HTTPStatus.SERVICE_UNAVAILABLE, f"Course history is unavailable: {error}")
                return
            if path == "/api/coverage":
                source = parse_qs(parsed.query).get("source", [None])[0]
                if source not in {"learncpp", "riptutorial"}:
                    self._error(HTTPStatus.BAD_REQUEST, "source must be learncpp or riptutorial")
                    return
                try:
                    result = cli.coverage(source)
                except (OSError, json.JSONDecodeError, ValueError) as error:
                    self._error(HTTPStatus.SERVICE_UNAVAILABLE, f"Coverage data is unavailable: {error}")
                    return
                self._json(HTTPStatus.OK, result)
                return
            if path == "/api/sources":
                query = parse_qs(parsed.query)
                source = query.get("source", [None])[0]
                if source not in {"learncpp", "riptutorial"}:
                    self._error(HTTPStatus.BAD_REQUEST, "source must be learncpp or riptutorial")
                    return
                try:
                    offset, limit = _pagination(query)
                except ValueError as error:
                    self._error(HTTPStatus.BAD_REQUEST, str(error))
                    return
                try:
                    rows = _all_source_objectives(source)
                except (OSError, ValueError, RuntimeError) as error:
                    self._error(HTTPStatus.SERVICE_UNAVAILABLE,
                                f"Source inventory is temporarily unavailable: {error}")
                    return
                page = rows[offset:offset + limit]
                self._json(HTTPStatus.OK, {
                    "source": source, "total": len(rows), "offset": offset, "limit": limit,
                    "next_offset": offset + len(page) if offset + len(page) < len(rows) else None,
                    "objectives": page,
                })
                return
            if path.startswith("/api/stages/"):
                pieces = path.split("/")
                if len(pieces) == 5 and pieces[4] == "sources":
                    stage_id = self._parse_stage(pieces[3])
                    if stage_id is None:
                        return
                    query = parse_qs(parsed.query)
                    source = query.get("source", [None])[0]
                    if source not in {None, "learncpp", "riptutorial"}:
                        self._error(HTTPStatus.BAD_REQUEST, "source must be learncpp or riptutorial")
                        return
                    try:
                        offset, limit = _pagination(query)
                    except ValueError as error:
                        self._error(HTTPStatus.BAD_REQUEST, str(error))
                        return
                    try:
                        stage = cli.get_stage(stage_id)
                        rows = _source_objectives(stage_id)
                    except (OSError, ValueError, KeyError, json.JSONDecodeError, RuntimeError) as error:
                        self._error(HTTPStatus.SERVICE_UNAVAILABLE,
                                    f"Stage source inventory is unavailable: {error}")
                        return
                    if source:
                        rows = [row for row in rows if row["source"] == source]
                    page = rows[offset:offset + limit]
                    referenced_review_ids = {identifier for row in page
                                             for identifier in row.get("review_evidence", [])}
                    review_catalog = [*_reviews(stage),
                                      *(item for item in stage.get("exercises", [])
                                        if item.get("kind") == "review")]
                    review_rows = []
                    seen_review_ids = set()
                    for review in review_catalog:
                        identifier = review.get("id")
                        if identifier in referenced_review_ids and identifier not in seen_review_ids:
                            review_rows.append(review)
                            seen_review_ids.add(identifier)
                    self._json(HTTPStatus.OK, {
                        "stage": stage_id, "source": source, "total": len(rows),
                        "offset": offset, "limit": limit,
                        "next_offset": offset + len(page) if offset + len(page) < len(rows) else None,
                        "objectives": page, "reviews": review_rows,
                    })
                    return
                if len(pieces) == 4:
                    stage_id = self._parse_stage(pieces[3])
                    if stage_id is None:
                        return
                    try:
                        payload = _stage_payload(stage_id)
                    except (OSError, ValueError, KeyError) as error:
                        self._error(HTTPStatus.INTERNAL_SERVER_ERROR, str(error))
                        return
                    self._json(HTTPStatus.OK, payload)
                    return
            if path.startswith("/api/jobs/"):
                job_id = path.rsplit("/", 1)[-1]
                if not JOB_RE.fullmatch(job_id):
                    self._error(HTTPStatus.NOT_FOUND, "Unknown job")
                    return
                job = app.jobs.get(job_id)
                if job is None:
                    self._error(HTTPStatus.NOT_FOUND, "Unknown job")
                else:
                    self._json(HTTPStatus.OK, job)
                return
            if path.startswith("/content/"):
                relative = path[len("/content/"):]
                file_path = allowed_content_path(app.root, relative)
                if file_path is None:
                    self._error(HTTPStatus.NOT_FOUND, "Content is not available")
                    return
                try:
                    data = file_path.read_bytes()
                except OSError:
                    self._error(HTTPStatus.NOT_FOUND, "Content is not available")
                    return
                if len(data) > MAX_CONTENT_BYTES:
                    self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Content exceeds the size limit")
                    return
                content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
                if content_type.startswith("text/") or content_type == "application/json":
                    content_type += "; charset=utf-8"
                self._send(HTTPStatus.OK, data, content_type)
                return
            self._serve_static(path)

        def _progress(self):
            try:
                return progress_snapshot(app.root)
            except (OSError, json.JSONDecodeError, UnicodeDecodeError, RuntimeError) as error:
                self._error(HTTPStatus.SERVICE_UNAVAILABLE,
                            f"Progress snapshot is temporarily unavailable: {error}")
                return None

        def _parse_stage(self, raw):
            if not STAGE_RE.fullmatch(raw):
                self._error(HTTPStatus.NOT_FOUND, "Unknown stage")
                return None
            try:
                return cli.stage_id(raw)
            except (argparse.ArgumentTypeError, TypeError):
                self._error(HTTPStatus.NOT_FOUND, "Unknown stage")
                return None

        def _serve_static(self, url_path):
            if url_path == "/":
                url_path = "/index.html"
            relative = unquote(url_path.lstrip("/"))
            pure = Path(relative)
            if (pure.is_absolute() or ".." in pure.parts or not pure.parts or
                    pure.suffix.lower() not in STATIC_SUFFIXES or _private_or_build_component(pure.parts)):
                self._error(HTTPStatus.NOT_FOUND, "Static file is not available")
                return
            try:
                file_path = (app.web_root / pure).resolve(strict=True)
                if not file_path.is_relative_to(app.web_root.resolve()) or not file_path.is_file():
                    raise FileNotFoundError
                data = file_path.read_bytes()
            except OSError:
                self._error(HTTPStatus.NOT_FOUND, "Static file is not available")
                return
            if len(data) > MAX_CONTENT_BYTES:
                self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Static file exceeds the size limit")
                return
            ctype = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in {"application/javascript", "application/json"}:
                ctype += "; charset=utf-8"
            self._send(HTTPStatus.OK, data, ctype)

        def do_POST(self):
            allowed, session_id, token = self._same_origin_and_csrf()
            if not allowed:
                self._error(HTTPStatus.FORBIDDEN, "Same-origin request with a valid session CSRF token is required")
                return
            parsed = urlsplit(self.path)
            path = unquote(parsed.path)
            try:
                payload = self._read_body()
            except OverflowError as error:
                self.close_connection = True
                self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(error))
                return
            except ValueError as error:
                self.close_connection = True
                self._error(HTTPStatus.BAD_REQUEST, str(error))
                return
            if path == "/api/jobs":
                try:
                    job = app.jobs.submit(payload)
                except RuntimeError as error:
                    self._json(HTTPStatus.CONFLICT, {"error": str(error), "active_job": app.jobs.active_id})
                    return
                except ValueError as error:
                    self._error(HTTPStatus.BAD_REQUEST, str(error))
                    return
                self._json(HTTPStatus.ACCEPTED, {"job_id": job["job_id"], "status": job["status"]})
                return
            if path.startswith("/api/jobs/") and path.endswith("/cancel"):
                job_id = path[len("/api/jobs/"):-len("/cancel")].strip("/")
                if not JOB_RE.fullmatch(job_id):
                    self._error(HTTPStatus.NOT_FOUND, "Unknown job")
                    return
                job, state = app.jobs.cancel(job_id)
                if state == "missing":
                    self._error(HTTPStatus.NOT_FOUND, "Unknown job")
                elif state == "finished":
                    self._json(HTTPStatus.CONFLICT, {"error": "Job has already finished", "job": job})
                else:
                    self._json(HTTPStatus.ACCEPTED, {"job_id": job_id, "status": state})
                return
            if path == "/api/evidence":
                if not app.mutation_lock.acquire(blocking=False):
                    self._json(HTTPStatus.CONFLICT, {"error": "A course job or evidence write is already active"})
                    return
                try:
                    result = self._record_evidence(payload)
                except ValueError as error:
                    self._error(HTTPStatus.BAD_REQUEST, str(error))
                    return
                except RuntimeError as error:
                    self._error(HTTPStatus.INTERNAL_SERVER_ERROR, str(error))
                    return
                finally:
                    app.mutation_lock.release()
                self._json(HTTPStatus.CREATED, result)
                return
            self._error(HTTPStatus.NOT_FOUND, "Endpoint not found")

        def _record_evidence(self, payload):
            raw_stage = payload.get("stage")
            if not isinstance(raw_stage, str) or not STAGE_RE.fullmatch(raw_stage):
                raise ValueError("stage must be a known stage ID")
            try:
                stage = cli.stage_id(raw_stage)
            except (argparse.ArgumentTypeError, TypeError) as error:
                raise ValueError(str(error)) from error
            category = payload.get("category")
            if category not in {"review", "client"}:
                raise ValueError("category must be review or client")
            evidence_path = payload.get("evidence_path")
            text = payload.get("text")
            if evidence_path is not None:
                if not isinstance(evidence_path, str) or not evidence_path.strip():
                    raise ValueError("evidence_path must be a project-relative path")
                candidate = Path(evidence_path)
                if candidate.is_absolute():
                    resolved = candidate.resolve()
                else:
                    resolved = (app.root / candidate).resolve()
                try:
                    relative = resolved.relative_to(app.root)
                except ValueError as error:
                    raise ValueError("Evidence file must be inside the project") from error
                if _private_or_build_component(relative.parts) or relative.parts[:2] in {
                    ("instructor_artifacts", ""), ("private_refs", ""),
                }:
                    raise ValueError("Evidence file is inside an excluded private or build path")
                if not resolved.is_file() or resolved.is_symlink():
                    raise ValueError("Evidence file must be an existing regular project file")
                try:
                    with resolved.open("rb") as source:
                        raw_evidence = source.read(MAX_BODY_BYTES + 1)
                    if len(raw_evidence) > MAX_BODY_BYTES:
                        raise ValueError("Evidence file exceeds the 1 MiB limit")
                    text = raw_evidence.decode("utf-8")
                except (OSError, UnicodeDecodeError) as error:
                    raise ValueError("Evidence file must be readable UTF-8 text") from error
            if not isinstance(text, str) or len(text.strip()) < 40:
                raise ValueError("Evidence must contain at least 40 non-whitespace characters")
            try:
                encoded_text = text.encode("utf-8")
            except UnicodeEncodeError as error:
                raise ValueError("Evidence must be valid UTF-8 text") from error
            if len(encoded_text) > MAX_BODY_BYTES:
                raise ValueError("Evidence exceeds the 1 MiB limit")
            reports = app.root / ".blocksmith/reports"
            report = reports / f"{stage}-{category}-{uuid.uuid4().hex}.txt"
            temporary = report.with_suffix(".tmp")
            try:
                reports.mkdir(parents=True, exist_ok=True)
                temporary.write_text(text.rstrip() + "\n", encoding="utf-8")
                temporary.replace(report)
                command = [sys.executable, str(app.root / "tools/course_cli.py"),
                           "record-review" if category == "review" else "record-client",
                           stage, "--evidence", str(report)]
                result = subprocess.run(command, cwd=app.root, capture_output=True,
                                        text=True, timeout=30)
                if result.returncode != 0:
                    raise RuntimeError(result.stderr.strip() or "Course CLI could not record evidence")
            except subprocess.TimeoutExpired as error:
                report.unlink(missing_ok=True)
                temporary.unlink(missing_ok=True)
                raise RuntimeError("Course CLI timed out while recording evidence") from error
            except OSError as error:
                report.unlink(missing_ok=True)
                temporary.unlink(missing_ok=True)
                raise RuntimeError(f"Could not save evidence report: {error}") from error
            except RuntimeError:
                report.unlink(missing_ok=True)
                temporary.unlink(missing_ok=True)
                raise
            return {"stage": stage, "category": category, "status": "self-reported",
                    "automated_pass": False, "recorded": True,
                    "report_path": report.relative_to(app.root).as_posix(),
                    "stdout": result.stdout.strip()}

    return Handler


class CourseServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(host="127.0.0.1", port=8040, app=None):
    if host != "localhost":
        try:
            address = ipaddress.ip_address(host)
        except ValueError as error:
            raise ValueError("Bind to localhost or an explicit interface IP address") from error
        if address.is_unspecified or address.is_multicast:
            raise ValueError("Choose an explicit interface IP, rather than a wildcard or multicast address")
        host = str(address)
    try:
        resolved = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as error:
        raise ValueError(f"Could not resolve bind host: {error}") from error
    if not resolved or (host == "localhost" and any(
            not _valid_loopback_host(item[4][0].split("%", 1)[0]) for item in resolved)):
        raise ValueError("localhost must resolve only to loopback addresses")
    app = app or WebApplication()
    server_class = CourseServer
    if ":" in host:
        class IPv6CourseServer(CourseServer):
            address_family = socket.AF_INET6
        server_class = IPv6CourseServer
    server = server_class((host, port), make_handler(app))
    server.bound_host = server.server_address[0].split("%", 1)[0]
    server.loopback_only = _valid_loopback_host(server.bound_host)
    server.blocksmith_app = app
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="Serve the local Blocksmith course UI and API")
    parser.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8040)
    parser.add_argument("--no-browser", action="store_true", help="do not open the UI automatically")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    try:
        server = create_server(args.host, args.port)
    except (OSError, ValueError) as error:
        print(f"web course: {error}", file=sys.stderr)
        return 2
    browser_host = f"[{args.host}]" if ":" in args.host else args.host
    url = f"http://{browser_host}:{server.server_port}/"
    print(f"Blocksmith local course: {url}", flush=True)
    if not args.no_browser:
        import webbrowser
        threading.Timer(0.25, lambda: webbrowser.open(url, new=2)).start()
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.blocksmith_app.jobs.shutdown()
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
