#!/usr/bin/env python3
"""Merge authored extra inputs into checks.json using the archived reference for expected output.

Usage: extend_checks.py --reference BINARY [--dry-run]
Reads course_data/extra_inputs/*.json ({stage: [{name, input}]}), runs the reference named
after each stage, appends {name, input, expected} to course_data/checks.json, and refreshes
calibration.checks_sha256 (the reference passes every case by construction).
"""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(reference, stage, text, link_dir):
    link = Path(link_dir) / stage
    if not link.exists():
        os.symlink(reference, link)
    proc = subprocess.run([str(link)], input=text, text=True, capture_output=True, timeout=10)
    return proc.returncode, proc.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True, type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    checks_path = ROOT / "course_data/checks.json"
    checks = json.loads(checks_path.read_text())
    added = skipped = 0
    with tempfile.TemporaryDirectory() as link_dir:
        for path in sorted((ROOT / "course_data/extra_inputs").glob("*.json")):
            for stage, cases in json.loads(path.read_text()).items():
                if stage not in checks:
                    print(f"skip unknown stage {stage}")
                    continue
                seen = {c["input"] for c in checks[stage]}
                for case in cases:
                    if case.get("notes"):  # reference behavior the written spec does not pin down
                        print(f"skip {case['name']}: {case['notes']}")
                        skipped += 1
                        continue
                    if case["input"] in seen or any(c["name"] == case["name"] for c in checks[stage]):
                        skipped += 1
                        continue
                    code, out = run(args.reference.resolve(), stage, case["input"], link_dir)
                    if code != 0:
                        print(f"skip {case['name']}: reference exit {code}")
                        skipped += 1
                        continue
                    checks[stage].append({"name": case["name"], "input": case["input"], "expected": out})
                    seen.add(case["input"])
                    added += 1
    print(f"added {added}, skipped {skipped}, total {sum(len(v) for v in checks.values())}")
    if args.dry_run:
        return 0
    checks_path.write_text(json.dumps(checks, indent=2, ensure_ascii=False) + "\n")
    cal_path = ROOT / "course_data/calibration.json"
    cal = json.loads(cal_path.read_text())
    cal["checks_sha256"] = hashlib.sha256(checks_path.read_bytes()).hexdigest()
    cal_path.write_text(json.dumps(cal, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
