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


def _stage(value):
    return core.stage_id(value)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="blocksmith.worker")
    subs = parser.add_subparsers(dest="action", required=True)
    test = subs.add_parser("test")
    group = test.add_mutually_exclusive_group(required=True)
    group.add_argument("stage", nargs="?", type=_stage)
    group.add_argument("--through", type=_stage)
    test.add_argument("--build-dir", type=Path, default=core.ROOT / "build")
    test.add_argument("--json", action="store_true")
    doctor = subs.add_parser("doctor")
    doctor.add_argument("--modernization", action="store_true")
    doctor.add_argument("--json", action="store_true")
    audit = subs.add_parser("audit")
    audit.add_argument("--json", action="store_true")
    evidence = subs.add_parser("record-evidence")
    evidence.add_argument("stage", type=_stage)
    evidence.add_argument("category", choices=("review", "client"))
    evidence.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "test":
            selected = core.ORDER[:core.ORDER.index(args.through) + 1] if args.through else [args.stage]
            results = [core.test_one(identifier, args.build_dir.resolve()) for identifier in selected]
            print(json.dumps(results, indent=2))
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
