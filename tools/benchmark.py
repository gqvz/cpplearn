#!/usr/bin/env python3
"""Repeat a seeded codec workload and save measurements without grading speed."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--iterations", type=int, default=1_000_000)
    parser.add_argument("--seed", type=int, default=340)
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--parallel", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("benchmark.json"))
    args = parser.parse_args()
    if not 1 <= args.repeat <= 100 or not 1 <= args.iterations <= 1_000_000_000 or not 0 <= args.seed < 2**64:
        parser.error("repeat/iterations/seed outside documented bounds")
    command = [str(args.binary.resolve()), str(args.iterations), str(args.seed),
               "parallel" if args.parallel else "serial"]
    report = {"status": "failed", "time": datetime.now(timezone.utc).isoformat(),
              "platform": platform.platform(), "processor": platform.processor(),
              "cpu_count": os.cpu_count(), "command": command,
              "omp_num_threads": os.environ.get("OMP_NUM_THREADS"), "samples": []}
    try:
        for index in range(args.repeat + 1):
            result = subprocess.run(command, capture_output=True, text=True, timeout=120)
            if result.returncode:
                report["status"] = "unsupported" if result.returncode == 3 else "failed"
                report["reason"] = result.stderr.strip() or f"exit {result.returncode}"
                break
            sample = json.loads(result.stdout)
            if sample["iterations"] != args.iterations or sample["seed"] != args.seed or sample["elapsed_ns"] <= 0:
                raise ValueError("workload returned invalid measurement metadata")
            if index:
                report["samples"].append(sample)
            else:
                report["warmup"] = sample
        else:
            if len({sample["checksum"] for sample in [report["warmup"], *report["samples"]]}) != 1:
                raise ValueError("workload checksum differs across identical seeded runs")
            times = [sample["elapsed_ns"] / args.iterations for sample in report["samples"]]
            report.update(status="measured", median_ns_per_operation=statistics.median(times),
                          min_ns_per_operation=min(times), max_ns_per_operation=max(times))
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError) as error:
        report["reason"] = str(error)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['status']}: {args.output}")
    return 0 if report["status"] == "measured" else 1


if __name__ == "__main__":
    raise SystemExit(main())
