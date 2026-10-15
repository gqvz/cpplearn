#!/usr/bin/env python3
"""Run deterministic lab cases without shell evaluation or solution coupling."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def run_cases(binary, cases, timeout=4):
    results = []
    for index, case in enumerate(cases):
        name = case.get("name", str(index))
        try:
            proc = subprocess.run([str(binary)], input=case["input"],
                                  text=True, capture_output=True, timeout=timeout)
            ok = proc.returncode == 0 and proc.stdout == case["expected"]
            results.append({"name": name, "status": "passed" if ok else "failed",
                            "expected": case["expected"], "actual": proc.stdout,
                            "returncode": proc.returncode, "stderr": proc.stderr[-4000:]})
        except subprocess.TimeoutExpired:
            results.append({"name": name, "status": "failed", "reason": "timeout"})
        except OSError as error:
            results.append({"name": name, "status": "failed", "reason": str(error)})
    # An empty case inventory is a missing check, never a success.
    return {"status": ("missing" if not results else
                       "passed" if all(x["status"] == "passed" for x in results) else "failed"),
            "cases": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    cases = json.loads((args.root / "course_data/checks.json").read_text()).get(args.stage, [])
    result = run_cases(args.binary, cases)
    if args.json:
        print(json.dumps(result))
    else:
        for case in result["cases"]:
            print(f"{case['status'].upper():6} {args.stage}: {case['name']}")
            if case["status"] != "passed":
                print(json.dumps(case, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
