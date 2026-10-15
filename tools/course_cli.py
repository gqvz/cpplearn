"""Blocksmith course orchestration. No network access on the learning path."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile

from check_lab import run_cases
from modernization import FEATURES

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {6: ("a", "b"), 7: ("a",), 14: ("a",), 15: ("a",),
            20: ("a",), 32: ("a", "b"), 36: ("a",), 40: ("a",),
            43: ("a",), 59: ("a",), 65: ("a", "b")}
ORDER = [stage for n in range(1, 67)
         for stage in [f"{n:02}", *(f"{n:02}{s}" for s in SUFFIXES.get(n, ()))]]


def read_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def catalog():
    raw = read_json(ROOT / "course_data/stages.json", [])
    return raw if isinstance(raw, list) else raw.get("stages", [])


def stage_id(value):
    match = re.fullmatch(r"(\d{1,2})([ab]?)", value)
    candidate = f"{int(match[1]):02}{match[2]}" if match else value
    if candidate not in ORDER:
        raise argparse.ArgumentTypeError(f"Unknown stage: {value}")
    return candidate


def get_stage(value):
    for stage in catalog():
        if stage["id"] == value:
            return stage
    raise ValueError(f"Stage {value} is missing from the course inventory")


def lesson_view(stage, include_sources=False):
    """Keep the coverage ledger available without putting it in the lesson flow."""
    text = (ROOT / stage["lesson"]).read_text()
    if include_sources:
        return text
    start = "<!-- BLOCKSMITH_SOURCE_SYNC_START -->"
    end = "<!-- BLOCKSMITH_SOURCE_SYNC_END -->"
    if start not in text or end not in text:
        return text
    readings, objectives = [], 0
    for source in ("learncpp", "riptutorial"):
        inventory = read_json(ROOT / f"course_data/coverage-{source}.json", {})
        for entry in inventory.get("entries", []):
            assigned = [obj for obj in entry.get("objectives", [])
                        if obj.get("teaching_stage") == stage["id"] or
                        stage["id"] in obj.get("application_stages", [])]
            if not assigned:
                continue
            objectives += len(assigned)
            if source == "learncpp":
                readings.append(f"- [{entry['title']}]({entry['url']})")
            else:
                pages = sorted({obj.get("source_evidence", {}).get("pdf_page", entry.get("pdf_page"))
                                for obj in assigned} - {None})
                page_text = ", ".join(map(str, pages))
                readings.append(f"- RIP Tutorial chapter {entry['chapter']}: {entry['title']}"
                                + (f" — PDF pages {page_text}" if pages else ""))
    readings.extend(["", f"Required source exercises and review tasks ({objectives} objectives): "
                     f"`./course show {stage['id']} --sources`. These are part of stage completion; "
                     "the detailed view also includes frozen source locations and coverage metadata."])
    return re.sub(re.escape(start) + r".*?" + re.escape(end),
                  lambda _: "\n".join(readings), text, count=1, flags=re.S)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def compiler_identity():
    compiler = os.environ.get("CXX", "c++")
    executable = shutil.which(compiler)
    if not executable:
        return f"{compiler}:unavailable"
    result = subprocess.run([executable, "--version"], capture_output=True, text=True)
    return executable + "\n" + result.stdout


def lesson_dependencies(lesson):
    """Include local companion requirements when computing validation status."""
    pending, visited = [lesson], set()
    root = ROOT.resolve()
    while pending:
        path = pending.pop().resolve()
        if path in visited or not path.is_relative_to(root):
            continue
        visited.add(path)
        if not path.is_file() or path.suffix != ".md":
            continue
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            target = target.split("#", 1)[0].strip().strip("<>")
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            linked = path.parent / target
            if linked.suffix == ".md":
                pending.append(linked)
    return visited


def fingerprint(stage, category="lab"):
    """Content based: editing and then restoring a source restores validation."""
    files = {ROOT / "CMakeLists.txt", ROOT / "tools/course_cli.py",
             ROOT / "tools/modernization.py", ROOT / "sources/dependencies.lock.json",
             ROOT / "learner/labs" / f"{stage}.cpp"}
    files.update((ROOT / "learner/include").rglob("*"))
    lesson = ROOT / get_stage(stage).get("lesson", f"course_data/lessons/{stage}.md")
    files.update(lesson_dependencies(lesson))
    if category == "lab":
        files.update([ROOT / "tests/lab_driver.cpp", ROOT / "tools/check_lab.py"])
    elif category == "compile":
        files.update((ROOT / "learner/investigations" / stage).rglob("*"))
    else:
        files.update((ROOT / "learner/src").rglob("*"))
        files.add(ROOT / "tests/wire.py")
        files.add(ROOT / "tests/offline.py")
        files.add(ROOT / "tests/wire_stages.json")
        files.add(ROOT / "tests/offline_stages.json")
        files.add(ROOT / "tests/protocol_unit.cpp")
        files.update((ROOT / "sources/protocol").rglob("*"))
    if category in ("review", "client"):
        files.update((ROOT / "learner/src").rglob("*"))
    digest = hashlib.sha256()
    digest.update(compiler_identity().encode())
    digest.update(json.dumps(get_stage(stage), sort_keys=True).encode())
    digest.update(json.dumps(read_json(ROOT / "course_data/checks.json", {}).get(stage, []),
                             sort_keys=True).encode())
    digest.update(json.dumps(read_json(ROOT / "course_data/compile_checks.json", {}).get(stage, []),
                             sort_keys=True).encode())
    for path in sorted(files):
        if path.is_file():
            digest.update(str(path.relative_to(ROOT)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def history():
    return read_json(ROOT / ".blocksmith/history.json", {"schema_version": 1, "runs": []})


def record(stage, category, result, evidence=None):
    state = history()
    item = {"stage": stage, "category": category, "time": timestamp(),
            "fingerprint": fingerprint(stage, category), "result": result}
    if evidence:
        item["evidence_path"] = str(evidence.resolve())
        item["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
    state["runs"].append(item)
    path = ROOT / ".blocksmith/history.json"
    path.parent.mkdir(exist_ok=True)
    # Atomic replacement prevents partially written progress after interruption.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n")
    temporary.replace(path)


def current(stage, category):
    runs = [run for run in history()["runs"]
            if run["stage"] == stage and run["category"] == category]
    if not runs:
        return "not-run"
    latest = runs[-1]
    if latest["fingerprint"] != fingerprint(stage, category):
        return "stale"
    if "evidence_path" in latest:
        path = Path(latest["evidence_path"])
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != latest["evidence_sha256"]:
            return "stale"
    return latest["result"]["status"]


def run_command(argv, timeout=90):
    try:
        result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        return {"status": "passed" if result.returncode == 0 else "failed",
                "returncode": result.returncode,
                "stdout": result.stdout[-12000:], "stderr": result.stderr[-12000:]}
    except subprocess.TimeoutExpired:
        return {"status": "failed", "reason": "timeout"}
    except OSError as error:
        return {"status": "unsupported", "reason": str(error)}


def build(target, build_dir):
    configured = run_command(["cmake", "-S", str(ROOT), "-B", str(build_dir)])
    if configured["status"] != "passed":
        return configured
    return run_command(["cmake", "--build", str(build_dir), "--target", target, "-j", "2"])


def compiler_diagnostic_messages(stderr):
    """Match rejection reasons against diagnostic messages, not filenames/code echoes."""
    messages = []
    for line in stderr.splitlines():
        match = re.search(r"\b(?:fatal )?(?:error|note):\s*(.*)", line)
        if match:
            messages.append(match.group(1))
        else:
            # GCC 16 renders nested diagnostic notes as bullets instead of "note:".
            bullet = re.match(r"\s*•\s+(.+)", line)
            if bullet and not re.search(r"\S+:\d+", bullet.group(1)):
                messages.append(bullet.group(1))
    return "\n".join(messages)


def compile_cases(stage):
    cases = read_json(ROOT / "course_data/compile_checks.json", {}).get(stage, [])
    results = []
    compiler = os.environ.get("CXX", "c++")
    capabilities = (doctor(include_modernization=True)["capabilities"]
                    if any(case.get("capability_id") for case in cases) else {})
    for case in cases:
        if case.get("capability_id"):
            capability = capabilities.get(case["capability_id"], {"status": "unsupported"})
            if capability["status"] != "supported":
                results.append({"name": case["name"], "status": "unsupported",
                                "reason": "Required feature is unavailable; complete the analysis exercise",
                                "details": capability})
                continue
        source = ROOT / "learner/investigations" / stage / case["file"]
        if not source.is_file():
            results.append({"name": case["name"], "status": "missing", "reason": str(source)})
            continue
        sources = [source, *(source.parent / filename for filename in case.get("additional_sources", []))]
        required_files = [*sources, *(source.parent / filename for filename in case.get("required_headers", []))]
        if any(not item.is_file() for item in required_files):
            results.append({"name": case["name"], "status": "missing",
                            "reason": "One or more required translation units are missing"})
            continue
        if any("BLOCKSMITH_TODO" in item.read_text() for item in required_files):
            results.append({"name": case["name"], "status": "missing",
                            "reason": "Implement the investigation and remove its BLOCKSMITH_TODO marker"})
            continue
        with tempfile.TemporaryDirectory(prefix="blocksmith-compile-") as temporary:
            binary = Path(temporary) / "probe"
            if len(sources) == 1:
                outcome = run_command([compiler, f"-std={case.get('standard', 'c++20')}",
                                       "-pedantic-errors", "-Wall", "-Wextra", "-I",
                                       str(ROOT / "learner/include"), str(source), "-o", str(binary),
                                       *case.get("compiler_flags", [])])
            else:
                objects, steps = [], []
                for index, item in enumerate(sources):
                    obj = Path(temporary) / f"unit{index}.o"
                    is_c = item.suffix == ".c"
                    cxx = os.environ.get("CC", "cc") if is_c else compiler
                    standard = case.get("c_standard", "c11") if is_c else case.get("standard", "c++20")
                    step = run_command([cxx, f"-std={standard}", "-pedantic-errors", "-Wall", "-Wextra",
                                        "-I", str(ROOT / "learner/include"), "-I", str(source.parent),
                                        "-fPIC", "-c", str(item), "-o", str(obj)])
                    steps.append(step)
                    if step["status"] != "passed":
                        break
                    objects.append(obj)
                outcome = steps[-1]
                if len(objects) == len(sources):
                    mode = case.get("link_mode", "objects")
                    if mode in ("static", "shared"):
                        library = Path(temporary) / ("libcourse.a" if mode == "static" else "libcourse.so")
                        packed = (run_command(["ar", "rcs", str(library), *map(str, objects[1:])])
                                  if mode == "static" else
                                  run_command([compiler, "-shared", *map(str, objects[1:]), "-o", str(library),
                                               *case.get("compiler_flags", [])]))
                        steps.append(packed)
                        outcome = packed
                        if packed["status"] == "passed":
                            outcome = run_command([compiler, str(objects[0]), str(library),
                                                   f"-Wl,-rpath,{temporary}", "-o", str(binary),
                                                   *case.get("compiler_flags", [])])
                    else:
                        outcome = run_command([compiler, *map(str, objects), "-o", str(binary),
                                               *case.get("compiler_flags", [])])
                outcome = dict(outcome)
                outcome["translation_units"] = steps
            expected = case.get("expect", "accept")
            passed = ((expected == "accept" and outcome["status"] == "passed") or
                      (expected == "reject" and outcome.get("returncode", 0) != 0))
            if passed and expected == "reject":
                pattern = case.get("diagnostic_regex")
                messages = compiler_diagnostic_messages(outcome.get("stderr", ""))
                passed = bool(pattern and "fatal error:" not in outcome.get("stderr", "").lower()
                              and re.search(pattern, messages, re.IGNORECASE))
            # Missing compiler never demonstrates a correctly rejected program.
            if outcome["status"] == "unsupported":
                results.append({"name": case["name"], "status": "unsupported", "details": outcome})
                continue
            if passed and expected == "accept" and "stdout" in case:
                execution = run_command([str(binary)], timeout=5)
                passed = execution["status"] == "passed" and execution["stdout"] == case["stdout"]
                outcome["execution"] = execution
            results.append({"name": case["name"], "status": "passed" if passed else "failed",
                            "expect": expected, "details": outcome})
    return {"status": "not-required" if not cases else
            "failed" if any(case["status"] == "failed" for case in results) else
            "missing" if any(case["status"] == "missing" for case in results) else
            "unsupported" if any(case["status"] == "unsupported" for case in results) else "passed",
            "cases": results}


def wire_stages():
    # Read the test module in a subprocess to avoid module-level side effects in CLI.
    path = ROOT / "tests/wire_stages.json"
    raw = read_json(path, [])
    return raw.get("supported_stages", []) if isinstance(raw, dict) else raw


def offline_stages():
    raw = read_json(ROOT / "tests/offline_stages.json", [])
    return raw.get("supported_stages", []) if isinstance(raw, dict) else raw


def check_runner_result(proc, label):
    """A JSON claim cannot override failure or missing output from the runner."""
    try:
        result = json.loads(proc.get("stdout", ""))
    except (json.JSONDecodeError, TypeError):
        return {"status": "failed", "reason": f"{label} runner did not return JSON", "details": proc}
    if not isinstance(result, dict) or result.get("status") not in ("passed", "failed", "unsupported", "missing"):
        return {"status": "failed", "reason": f"{label} runner returned an invalid status", "details": proc}
    if result["status"] == "passed" and proc.get("returncode") != 0:
        return {"status": "failed", "reason": f"{label} runner claimed success but exited nonzero", "details": proc}
    return result


def test_one(stage, build_dir):
    result = build(f"lab_{stage}", build_dir)
    if result["status"] == "passed":
        cases = read_json(ROOT / "course_data/checks.json", {}).get(stage, [])
        result = run_cases(build_dir / f"lab_{stage}", cases)
    record(stage, "lab", result)
    compilation = compile_cases(stage)
    record(stage, "compile", compilation)
    unit = {"status": "not-required"}
    if stage in ("07", "08", "09"):
        unit = build("protocol_unit", build_dir)
        if unit["status"] == "passed":
            unit = run_command([str(build_dir / "protocol_unit"), stage])
        record(stage, "unit", unit)
    elif stage in offline_stages():
        unit = build("blocksmith_server", build_dir)
        if unit["status"] == "passed":
            proc = run_command([sys.executable, str(ROOT / "tests/offline.py"),
                                "--server", str(build_dir / "blocksmith_server"),
                                "--stage", stage, "--json"], timeout=90)
            unit = check_runner_result(proc, "Offline")
        record(stage, "unit", unit)
    server = {"status": "missing", "reason": "No wire check authored for this stage"}
    if stage in wire_stages():
        server_build = build("blocksmith_server", build_dir)
        if server_build["status"] == "passed":
            proc = run_command([sys.executable, str(ROOT / "tests/wire.py"),
                                "--server", str(build_dir / "blocksmith_server"),
                                "--stage", stage, "--json"], timeout=90)
            server = check_runner_result(proc, "Wire")
        else:
            server = server_build
        record(stage, "wire", server)
    return {"stage": stage, "lab": result, "compile": compilation, "unit": unit, "wire": server,
            "review": current(stage, "review"), "client": current(stage, "client")}


def print_test(result):
    print(f"Stage {result['stage']}: lab {result['lab']['status']}; "
          f"compile {result['compile']['status']}; unit {result['unit']['status']}; wire {result['wire']['status']}; "
          f"review {result['review']}; real-client {result['client']}")
    for category in ("lab", "compile", "unit", "wire"):
        part = result[category]
        if part["status"] not in ("passed", "not-required"):
            for case in part.get("cases", []):
                if case["status"] != "passed":
                    print("  " + json.dumps(case, ensure_ascii=False))
            if "reason" in part:
                print(f"  {category}: {part['reason']}")
            if "stderr" in part:
                print(part["stderr"][-2500:])


def source_inventory(source):
    candidates = [ROOT / f"course_data/coverage-{source}.json",
                  ROOT / f"sources/{source}.json", ROOT / f"sources/{source}_inventory.json"]
    for path in candidates:
        if path.exists():
            return read_json(path, {}), path
    return {}, candidates[0]


def coverage(source):
    inventory, path = source_inventory(source)
    entries = inventory.get("entries", [])
    objectives = [objective for entry in entries for objective in entry.get("objectives", [])]
    mapped = [objective for objective in objectives if objective.get("teaching_stage") in ORDER]
    reviewed = [objective for objective in mapped if objective.get("authoring_state") == "reviewed"]
    exercises = {exercise["id"] for stage in catalog() for exercise in stage.get("exercises", [])}
    check_ids = {exercise.get("check_id") for stage in catalog() for exercise in stage.get("exercises", [])
                 if exercise.get("check_id")}
    check_ids.update(case["name"] for cases in read_json(ROOT / "course_data/compile_checks.json", {}).values()
                     for case in cases)
    reviews = {review["id"] for stage in catalog() for review in stage.get("reviews", [])}
    checked = [objective for objective in reviewed if objective.get("description") and
               objective.get("exercises") and set(objective["exercises"]).issubset(exercises) and
               ((objective.get("checks") and set(objective["checks"]).issubset(check_ids)) or
                (objective.get("review_evidence") and set(objective["review_evidence"]).issubset(reviews)))]
    chapters = {entry.get("chapter") for entry in entries if entry.get("chapter") is not None}
    frozen = bool(inventory.get("freeze", {}).get("complete", False))
    return {"source": source, "inventory": str(path.relative_to(ROOT)),
            "entries": len(entries), "chapters": len(chapters), "objectives": len(objectives),
            "mapped": len(mapped), "author_reviewed": len(reviewed),
            "evidence_mapped": len(checked), "freeze_complete": frozen,
            "complete": frozen and bool(entries) and bool(objectives) and len(checked) == len(objectives),
            "pending": [objective.get("id", "unknown") for objective in objectives
                        if objective not in checked]}


def audit():
    issues = []
    stages = catalog()
    if [stage["id"] for stage in stages] != ORDER:
        issues.append("Stage inventory does not match the fixed 80-stage order")
    fixtures = read_json(ROOT / "course_data/checks.json", {})
    for stage in stages:
        identifier = stage["id"]
        if not (ROOT / stage.get("lesson", "missing")).is_file():
            issues.append(f"{identifier}: lesson missing")
        if len(stage.get("hints", [])) != 3:
            issues.append(f"{identifier}: requires three hints")
        if not fixtures.get(identifier):
            issues.append(f"{identifier}: no companion checks")
        if not stage.get("reviews"):
            issues.append(f"{identifier}: review evidence missing")
        if stage.get("authoring_state") != "reviewed":
            issues.append(f"{identifier}: lesson source/technical review pending")
    for source in ("learncpp", "riptutorial"):
        status = coverage(source)
        if not status["complete"]:
            issues.append(f"{source}: source freeze/objective/evidence audit incomplete")
    concepts = read_json(ROOT / "course_data/coverage-concepts.json", {})
    rows = concepts.get("concepts", [])
    if (concepts.get("status") != "complete" or
            concepts.get("cross_source_reconciliation_status") != "complete" or
            not concepts.get("reconciliation_complete") or not rows or
            any(row.get("coverage_state") != "covered" for row in rows)):
        issues.append("Shared distinct-concept inventory/equivalence reconciliation incomplete")
    calibration = read_json(ROOT / "course_data/calibration.json", {})
    validated = calibration.get("validated_stages", calibration.get("passed_stages", []))
    if set(validated) != set(ORDER):
        issues.append("Instructor requirements have not been calibrated across all 80 stages")
    elif calibration.get("validated_stages"):
        validations = calibration.get("stage_validations", [])
        if {row.get("stage") for row in validations} != set(ORDER):
            issues.append("Per-stage instructor calibration evidence is missing")
        for row in validations:
            state = row.get("status")
            if state == "qualified":
                if not row.get("unsupported_cases") or not row.get("analysis_reviewed"):
                    issues.append(f"{row.get('stage')}: unsupported checks lack reviewed analysis evidence")
            elif state != "passed":
                issues.append(f"{row.get('stage')}: instructor requirements remain unvalidated")
        checks_path = ROOT / "course_data/compile_checks.json"
        if (checks_path.is_file() and calibration.get("compile_checks_sha256") !=
                hashlib.sha256(checks_path.read_bytes()).hexdigest()):
            issues.append("Instructor compiler calibration is stale after check changes")
        if calibration.get("checks_sha256") != hashlib.sha256(
                (ROOT / "course_data/checks.json").read_bytes()).hexdigest():
            issues.append("Instructor companion calibration is stale after check changes")
    if not calibration.get("mutants_rejected"):
        issues.append("Representative faulty solutions have not been calibrated")
    if not calibration.get("cumulative_regression_verified"):
        issues.append("Earlier valid solutions have not passed cumulative regression")
    client = calibration.get("real_client_acceptance", {})
    if (client.get("status") != "observed" or client.get("client_count", 0) < 2 or
            not client.get("receipt") or not client.get("server_source_sha256") or
            client.get("server_source_sha256") !=
            calibration.get("current_server_cumulative_gates", {}).get("server_source_sha256")):
        issues.append("Two real-client instructor acceptance lacks current-source evidence")
    return {"complete": not issues, "issues": issues}


def doctor(include_modernization=False):
    result = {"time": timestamp(), "platform": sys.platform, "tools": {}, "capabilities": {}}
    for name in ("cmake", "c++", "clang++", "gdb", "valgrind", "ctest"):
        executable = shutil.which(name)
        result["tools"][name] = executable or "unavailable"
    probes = {
        "c++20": ("c++20", "#include <span>\n#include <concepts>\nconsteval int v(){return 2;}\nint main(){static_assert(v()==2);}\n", []),
        "zlib": ("c++20", "#include <zlib.h>\n#include <cstring>\n#include <iostream>\nint main(){std::cout<<zlibVersion();return std::strcmp(zlibVersion(),\"1.3.2\")!=0;}\n", ["-lz"]),
        "asan-ubsan": ("c++20", "int main(){return 0;}\n", ["-fsanitize=address,undefined"]),
        "tsan": ("c++20", "#include <thread>\nint main(){std::thread t([]{});t.join();}\n", ["-fsanitize=thread", "-pthread"]),
        "openmp": ("c++20", "#include <omp.h>\nint main(){return omp_get_max_threads()<1;}\n", ["-fopenmp"]),
        "c++23-print": ("c++23", "#include <print>\nint main(){std::print(\"ok\");}\n", []),
        "c++23-expected": ("c++23", "#include <expected>\nint main(){std::expected<int,int> v{2};return *v!=2;}\n", [])}
    if include_modernization:
        probes.update({f"c++23-{identifier}": ("c++23", code, flags)
                       for identifier, _, code, flags in FEATURES})
    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
        result["capabilities"]["loopback-sockets"] = {"status": "supported"}
    except OSError as error:
        result["capabilities"]["loopback-sockets"] = {"status": "unsupported", "reason": str(error)}
    with tempfile.TemporaryDirectory(prefix="blocksmith-doctor-") as temporary:
        for name, (standard, code, flags) in probes.items():
            source, binary = Path(temporary) / "probe.cpp", Path(temporary) / "probe"
            source.write_text(code)
            compiled = run_command([os.environ.get("CXX", "c++"), f"-std={standard}",
                                    str(source), "-o", str(binary), *flags])
            executed = run_command([str(binary)], timeout=8) if compiled["status"] == "passed" else None
            supported = bool(executed and executed["status"] == "passed")
            result["capabilities"][name] = {"status": "supported" if supported else "unsupported",
                                             "compile": compiled, "run": executed}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Blocksmith: learn C++ by implementing a Minecraft server")
    subs = parser.add_subparsers(dest="command", required=True)
    ls = subs.add_parser("list")
    ls.add_argument("--json", action="store_true")
    web = subs.add_parser("web", help="open the local course workspace in a browser")
    web.add_argument("--host", default="127.0.0.1",
                     help="bind address (default 127.0.0.1; specify an interface IP for remote access)")
    web.add_argument("--port", type=int, default=8040)
    web.add_argument("--no-browser", action="store_true",
                     help="serve without opening the system browser")
    show = subs.add_parser("show")
    show.add_argument("stage", type=stage_id)
    show.add_argument("--sources", action="store_true",
                      help="include the full source-objective crosswalk, exercises, and audit metadata")
    hint = subs.add_parser("hint")
    hint.add_argument("stage", type=stage_id)
    hint.add_argument("--level", type=int, choices=(1, 2, 3), default=1)
    test = subs.add_parser("test")
    selection = test.add_mutually_exclusive_group(required=True)
    selection.add_argument("stage", nargs="?", type=stage_id)
    selection.add_argument("--through", type=stage_id)
    test.add_argument("--build-dir", type=Path, default=ROOT / "build")
    test.add_argument("--json", action="store_true")
    progress = subs.add_parser("progress")
    progress.add_argument("--json", action="store_true")
    progress.add_argument("--history", action="store_true")
    cov = subs.add_parser("coverage")
    cov.add_argument("--source", choices=("learncpp", "riptutorial"), required=True)
    cov.add_argument("--json", action="store_true")
    cov.add_argument("--strict", action="store_true")
    for command in ("doctor", "audit"):
        sub = subs.add_parser(command)
        sub.add_argument("--json", action="store_true")
        if command == "doctor":
            sub.add_argument("--modernization", action="store_true", help="probe all 20 C++23 overview features")
    for command in ("record-review", "record-client"):
        sub = subs.add_parser(command)
        sub.add_argument("stage", type=stage_id)
        sub.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "web":
            from web_server import main as web_main
            options = ["--host", args.host, "--port", str(args.port)]
            if args.no_browser:
                options.append("--no-browser")
            return web_main(options)
        elif args.command == "list":
            stages = catalog()
            if args.json:
                print(json.dumps(stages, indent=2))
            else:
                for stage in stages:
                    print(f"{stage['id']:3}  {stage['title']}")
                print(f"\n{len(stages)} stages. Suffix stages run immediately after their numbered stage.")
        elif args.command == "show":
            stage = get_stage(args.stage)
            print(lesson_view(stage, include_sources=args.sources))
            investigations = read_json(ROOT / "course_data/compile_checks.json", {}).get(args.stage, [])
            if investigations:
                print("\nRequired compile investigations (independent from the companion text lab):")
                for case in investigations:
                    print(f"- {case['name']}: learner/investigations/{args.stage}/{case['file']} — "
                          f"expected {case['expect']} in {case.get('standard', 'c++20')}")
                    print(f"  {case.get('task', '')}")
            for kind, filename in (("Offline server", "offline_stages.json"), ("Live wire", "wire_stages.json")):
                registry = read_json(ROOT / "tests" / filename, {})
                if isinstance(registry, dict) and args.stage in registry.get("supported_stages", []):
                    print(f"\n{kind} contract: {registry.get('contracts', {}).get(args.stage, 'see registry')}")
                    print("Interfaces and evidence limits: docs/SERVER_CHECKS.md")
            for prerequisite in stage.get("prerequisites", []):
                if current(prerequisite, "lab") != "passed":
                    print(f"Recommended prerequisite {prerequisite}: {current(prerequisite, 'lab')}")
        elif args.command == "hint":
            hints = get_stage(args.stage)["hints"]
            value = (hints[("conceptual", "structural", "pseudocode")[args.level - 1]]
                     if isinstance(hints, dict) else hints[args.level - 1])
            print(value if isinstance(value, str) else value.get("text", json.dumps(value)))
        elif args.command == "test":
            selected = ORDER[:ORDER.index(args.through) + 1] if args.through else [args.stage]
            results = []
            for identifier in selected:
                result = test_one(identifier, args.build_dir.resolve())
                results.append(result)
                if not args.json:
                    print_test(result)
            if args.json:
                print(json.dumps(results, indent=2))
            return 0 if all(result["lab"]["status"] == "passed" and
                            result["compile"]["status"] in ("passed", "not-required") and
                            result["unit"]["status"] in ("passed", "not-required") and
                            (result["stage"] not in wire_stages() or result["wire"]["status"] == "passed")
                            for result in results) else 1
        elif args.command == "progress":
            if args.history:
                print(json.dumps(history(), indent=2))
            else:
                statuses = [{"stage": identifier, **{category: current(identifier, category)
                             for category in ("lab", "compile", "unit", "wire", "review", "client")}} for identifier in ORDER]
                if args.json:
                    print(json.dumps(statuses, indent=2))
                else:
                    print("stage  lab          compile      unit         wire         review       real-client")
                    for item in statuses:
                        print(f"{item['stage']:5}  " + " ".join(f"{item[category]:12}" for category in ("lab", "compile", "unit", "wire", "review", "client")))
                    print("\nSelf-reported evidence is recorded separately; it is not an automated pass.")
        elif args.command == "coverage":
            result = coverage(args.source)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"{args.source}: {result['entries']} source entries; {result['chapters']} chapters; "
                      f"{result['objectives']} objectives; {result['mapped']} mapped; "
                      f"{result['author_reviewed']} author-reviewed; {result['evidence_mapped']} with reviewed evidence mappings.")
                print(f"Freeze complete: {result['freeze_complete']}. Coverage complete: {result['complete']}.")
            return 1 if args.strict and not result["complete"] else 0
        elif args.command == "doctor":
            result = doctor(args.modernization)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for name, capability in result["capabilities"].items():
                    print(f"{name:20} {capability['status']}")
                    if capability["status"] != "supported":
                        diagnostic = capability.get("run") or capability.get("compile") or capability
                        print("  " + (diagnostic.get("stderr") or diagnostic.get("reason", "unavailable"))[-600:].strip())
            return 0 if result["capabilities"]["c++20"]["status"] == "supported" and result["capabilities"]["zlib"]["status"] == "supported" else 1
        elif args.command == "audit":
            result = audit()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for issue in result["issues"]:
                    print("PENDING " + issue)
                print("Course authoring complete: " + str(result["complete"]))
            return 0 if result["complete"] else 1
        elif args.command in ("record-review", "record-client"):
            evidence = args.evidence.resolve()
            if not evidence.is_file() or len(evidence.read_text().strip()) < 40:
                raise ValueError("Evidence must be an existing substantive text report (at least 40 characters).")
            category = "review" if args.command == "record-review" else "client"
            record(args.stage, category, {"status": "self-reported"}, evidence)
            print(f"{args.stage}: {category} evidence recorded as self-reported, with a content hash.")
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as error:
        print(f"course: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
