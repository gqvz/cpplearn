"""Project-first regression checks for the Minecraft server milestones."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from . import progress_store

ROOT = Path(__file__).resolve().parent.parent
PROJECT_ORDER = ("01", "04", "10", "07", "08", "09", "11", "12", "23", "24", "25",
                 "26", "27", "28", "29", "30", "31", "32", "49", "54", "59", "60")
_OFFLINE = set(json.loads((ROOT / "tests/offline_stages.json").read_text())["supported_stages"])
_WIRE = set(json.loads((ROOT / "tests/wire_stages.json").read_text())["supported_stages"])
GATES = {
    stage: tuple((kind, stage) for kind, supported in (("offline", _OFFLINE), ("wire", _WIRE))
                 if stage in supported)
    for stage in PROJECT_ORDER
}
for _stage in ("07", "08", "09"):
    GATES[_stage] = (("unit", _stage),)
for _stage in ("10", "11"):
    GATES[_stage] = (("wire_project_step", _stage),)
GATES["12"] = tuple(("wire", stage) for stage in ("07", "08", "09", "12"))
GATES["01"] = (("offline_project_step", "01"),)
GATES["28"] = (("offline", "28"), ("wire_project_step", "28"))
GATES["29"] = (("wire", "29"),)
GATES["30"] = (("wire_project_step", "30"),)
GATES["31"] = (("offline_project_step", "31"), ("offline", "29"), ("wire", "31"))
GATES["32"] = (("offline", "32"), ("wire", "28"), ("wire", "30"))
GATES["54"] = (("offline", "54"), ("offline", "31"))


def project_check_manifest() -> dict:
    """Return ordered milestone entries and the named checks attached to each."""
    return {stage: [{"kind": kind, "name": kind, "stage": check_stage}
                    for kind, check_stage in GATES[stage]] for stage in PROJECT_ORDER}


def project_fingerprint(root: Path) -> str:
    """Hash learner server sources and the build/checker inputs that affect results."""
    root = Path(root).resolve()
    paths = [root / "CMakeLists.txt", root / "tests/wire.py", root / "tests/offline.py",
             root / "tests/wire_stages.json", root / "tests/offline_stages.json",
             root / "tests/protocol_unit.cpp", root / "sources/dependencies.lock.json",
             root / "blocksmith/core.py", root / "blocksmith/worker.py",
             root / "blocksmith/project_checks.py"]
    protocol = root / "sources/protocol"
    if protocol.is_dir():
        paths.extend(path for path in protocol.rglob("*") if path.is_file())
    for relative in ("learner/src", "learner/include"):
        folder = root / relative
        if folder.is_dir():
            paths.extend(path for path in folder.rglob("*") if path.is_file())
    digest = hashlib.sha256()
    for path in sorted(set(paths), key=str):
        label = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
        digest.update(label.encode() + b"\0")
        try:
            payload = path.read_bytes()
        except OSError:
            payload = b"<missing>"
        digest.update(len(payload).to_bytes(8, "big") + payload)
    return digest.hexdigest()


def _progress_path(root: Path) -> Path:
    return Path(root).resolve() / ".blocksmith" / "project_progress.json"


def _project_runs(root: Path) -> list[dict]:
    return progress_store.load(_progress_path(root))["runs"]


def project_history(root: Path) -> list[dict]:
    fields = ("stage", "category", "time", "status", "mode", "attempt")
    return [{field: run.get(field) for field in fields} for run in _project_runs(root)[-100:]]


def project_progress(root: Path) -> dict[str, str]:
    """Return latest milestone states, marking receipts stale when inputs change."""
    receipts = {run["stage"]: run for run in _project_runs(root)}
    current = project_fingerprint(root)
    return {stage: (receipt.get("status", "not-run") if receipt.get("fingerprint") == current
                    else "stale") if stage in receipts else "not-run"
            for stage in PROJECT_ORDER for receipt in [receipts.get(stage)]}


def record_project_check(root: Path, report: dict, fingerprint: str) -> None:
    """Append results against the fingerprint captured before building/checking."""
    previous = {run["stage"]: run for run in _project_runs(root)}
    cumulative = report.get("mode") == "cumulative"
    prefix_passed = True
    time = datetime.now(timezone.utc).isoformat()
    receipts = []
    for milestone in report.get("milestones", []):
        stage = milestone["stage"]
        checks = milestone.get("checks", [])
        passed = bool(checks) and all(case.get("status") == "passed" for case in checks)
        check_states = {case.get("status") for case in checks}
        if not passed:
            acceptance = ("unsupported" if check_states <= {"passed", "unsupported"} and
                          "unsupported" in check_states else "failed")
            prefix_passed = False
        elif cumulative and prefix_passed:
            acceptance = "passed"
        elif cumulative:
            acceptance = "blocked"
        elif stage == PROJECT_ORDER[0]:
            acceptance = "passed"
        else:
            prior = previous.get(stage, {})
            acceptance = ("passed" if prior.get("fingerprint") == fingerprint and
                      prior.get("status") == "passed" else "focused")
        milestone["acceptance"] = acceptance
        receipts.append({
            "stage": stage, "category": "project", "status": acceptance,
            "fingerprint": fingerprint, "mode": report.get("mode"), "time": time,
        })
    progress_store.append_many(_progress_path(root), receipts)


def _invoke_runner(kind: str, stage: str, server: Path) -> dict:
    from . import core

    runner = ROOT / "tests" / ("wire.py" if kind.startswith("wire") else "offline.py")
    command = [sys.executable, str(runner), "--server", str(server), "--stage", stage, "--json"]
    if kind.endswith("_project_step"):
        command.append("--project-step")
    try:
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                              timeout=100, check=False)
    except subprocess.TimeoutExpired:
        return {"name": kind, "stage": stage, "status": "failed",
                "reason": f"{kind} runner timed out after 100 seconds"}
    except OSError as error:
        return {"name": kind, "stage": stage, "status": "failed",
                "reason": f"could not start {kind} runner: {error}"}
    process = {"returncode": proc.returncode, "stdout": proc.stdout,
               "stderr": proc.stderr[-4000:]}
    result = core.check_runner_result(process, kind.title())
    return {"name": kind, "stage": stage, **result,
            "stderr": proc.stderr[-4000:] if proc.stderr else ""}


def run_project_checks(server: Path, *, root: Path = ROOT, protocol_unit: Path | None = None,
                       focus: str | None = None, through: str | None = None) -> dict:
    """Run one focused stage, or a cumulative prefix through ``through``."""
    if focus is not None and through is not None:
        raise ValueError("focus and through are mutually exclusive")
    selected = focus or through
    if selected is not None and selected not in GATES:
        raise ValueError(f"unknown project milestone {selected!r}; choose from {', '.join(PROJECT_ORDER)}")
    server = Path(server).resolve()
    mode = "focused" if focus else "cumulative"
    stages = ([selected] if focus else
              list(PROJECT_ORDER[:PROJECT_ORDER.index(selected) + 1]) if selected else list(PROJECT_ORDER))
    if any(kind != "unit" for stage in stages for kind, _ in GATES[stage]) and not server.is_file():
        return {"status": "missing", "mode": mode, "milestone": selected or PROJECT_ORDER[-1],
                "milestones": [], "reason": f"server binary does not exist: {server}"}

    reports = []
    for stage in stages:
        checks = []
        for kind, check_stage in GATES[stage]:
            if kind != "unit":
                result = _invoke_runner(kind, check_stage, server)
            else:
                binary = Path(protocol_unit).resolve() if protocol_unit else server.parent / "protocol_unit"
                if not binary.is_file():
                    result = {"name": kind, "stage": check_stage, "status": "missing",
                              "reason": f"protocol unit binary does not exist: {binary}"}
                else:
                    try:
                        proc = subprocess.run([str(binary), check_stage], cwd=ROOT,
                                              capture_output=True, text=True, timeout=20, check=False)
                        result = {"name": kind, "stage": check_stage,
                                  "status": "passed" if proc.returncode == 0 else "failed",
                                  "returncode": proc.returncode, "stdout": proc.stdout[-4000:],
                                  "stderr": proc.stderr[-4000:]}
                    except subprocess.TimeoutExpired:
                        result = {"name": kind, "stage": check_stage, "status": "failed",
                                  "reason": "protocol unit check timed out after 20 seconds"}
                    except OSError as error:
                        result = {"name": kind, "stage": check_stage, "status": "failed",
                                  "reason": f"could not run protocol unit check: {error}"}
            checks.append(result)
        status = ("failed" if any(row["status"] in ("failed", "missing") for row in checks)
                  else "unsupported" if any(row["status"] == "unsupported" for row in checks)
                  else "passed" if checks else "missing")
        reports.append({"stage": stage, "status": status, "checks": checks})

    check_statuses = {case["status"] for report in reports for case in report["checks"]}
    overall = ("failed" if check_statuses.intersection({"failed", "missing"}) else
               "unsupported" if "unsupported" in check_statuses else "passed")
    return {"schema_version": 1, "status": overall, "mode": mode,
            "milestone": selected or PROJECT_ORDER[-1], "milestones": reports,
            "server": str(server), "root": str(Path(root).resolve())}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path, help="built Minecraft server executable")
    parser.add_argument("--protocol-unit", type=Path,
                        help="protocol unit executable (defaults to server's sibling protocol_unit)")
    selector = parser.add_mutually_exclusive_group()
    selector.add_argument("--focus", choices=PROJECT_ORDER, help="run only this stage's checks")
    selector.add_argument("--through", choices=PROJECT_ORDER, help="run cumulative checks through this stage")
    parser.add_argument("--json", action="store_true", help="emit one JSON object")
    args = parser.parse_args(argv)
    report = run_project_checks(args.server, protocol_unit=args.protocol_unit,
                                focus=args.focus, through=args.through)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for milestone in report["milestones"]:
            for check in milestone["checks"]:
                print(f"{check['status'].upper():11} {milestone['stage']} {check['name']}")
                if check["status"] != "passed":
                    print(json.dumps(check, indent=2, ensure_ascii=False))
        if not report["milestones"]:
            print(f"{report['status'].upper()}: {report.get('reason', 'no checks were run')}")
        else:
            print(f"Project checks through {report['milestone']}: {report['status']}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
