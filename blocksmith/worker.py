"""Internal subprocess entry point used by the web server for cancellable jobs.

Not a user-facing CLI: run via ``python -m blocksmith.worker`` from the course root.
Writes JSON to stdout so the server can stream and parse results.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import core
from .project_checks import (
    PROJECT_ORDER,
    project_check_manifest,
    project_fingerprint,
    run_project_checks,
)


def _stage(value):
    return core.stage_id(value)


def test_project(stage, through, build_dir):
    selected = PROJECT_ORDER[:PROJECT_ORDER.index(stage) + 1] if through else (stage,)
    fingerprint = project_fingerprint(core.ROOT)
    checks = project_check_manifest()
    kinds = {check["kind"] for identifier in selected for check in checks[identifier]}
    targets = ["blocksmith_server"] if kinds - {"unit"} else []
    if "unit" in kinds:
        targets.append("protocol_unit")
    configure = core.run_command(["cmake", "-S", str(core.ROOT), "-B", str(build_dir)])
    if configure["status"] != "passed":
        return {"status": configure["status"], "cases": [{"name": "Configure server build", **configure}]}
    build = core.run_command(["cmake", "--build", str(build_dir), "--target", *targets, "-j", "2"])
    if build["status"] != "passed":
        return {"status": build["status"], "cases": [{"name": "Build server targets", **build}]}
    selection = {"through": stage} if through else {"focus": stage}
    report = run_project_checks(build_dir / "blocksmith_server", **selection)
    return {**report, "fingerprint": fingerprint}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="blocksmith.worker")
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("test", "practice-test", "project-test"):
        test = subs.add_parser(action)
        group = test.add_mutually_exclusive_group(required=True)
        stage_options = {"choices": PROJECT_ORDER} if action == "project-test" else {}
        group.add_argument("stage", nargs="?", type=_stage, **stage_options)
        group.add_argument("--through", type=_stage, **stage_options)
        test.add_argument("--build-dir", type=Path, default=core.ROOT / "build")
        test.add_argument("--json", action="store_true")
    doctor = subs.add_parser("doctor")
    doctor.add_argument("--modernization", action="store_true")
    doctor.add_argument("--json", action="store_true")
    audit = subs.add_parser("audit")
    audit.add_argument("--json", action="store_true")
    evidence = subs.add_parser("record-evidence")
    evidence.add_argument("stage", type=_stage)
    evidence.add_argument("category", choices=("review", "client", "project-lab"))
    evidence.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "project-test":
            report = test_project(args.through or args.stage, bool(args.through), args.build_dir.resolve())
            print(json.dumps(report, indent=2))
            return 0 if report["status"] == "passed" else 1
        if args.action in {"test", "practice-test"}:
            selected = core.ORDER[:core.ORDER.index(args.through) + 1] if args.through else [args.stage]
            check = core.test_practice if args.action == "practice-test" else core.test_one
            results = [check(identifier, args.build_dir.resolve()) for identifier in selected]
            print(json.dumps(results, indent=2))
            if args.action == "practice-test":
                return 0 if all(r["lab"]["status"] == "passed" and
                                r["compile"]["status"] in {"passed", "not-required"} for r in results) else 1
            wire = core.wire_stages()
            ok = all(r["lab"]["status"] == "passed"
                     and r["compile"]["status"] in ("passed", "not-required")
                     and r["unit"]["status"] in ("passed", "not-required")
                     and (r["stage"] not in wire or r["wire"]["status"] == "passed")
                     for r in results)
            return 0 if ok else 1
        if args.action == "doctor":
            result = core.doctor(args.modernization)
            print(json.dumps(result, indent=2))
            caps = result["capabilities"]
            return 0 if caps["c++20"]["status"] == "supported" and caps["zlib"]["status"] == "supported" else 1
        if args.action == "audit":
            result = core.audit()
            print(json.dumps(result, indent=2))
            return 0 if result["complete"] else 1
        core.record_evidence(args.stage, args.category, args.evidence)
        print(f"{args.stage}: {args.category} evidence recorded as self-reported, with a content hash.")
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as error:
        print(f"blocksmith: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
