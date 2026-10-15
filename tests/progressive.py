#!/usr/bin/env python3
"""Run cumulative server regression gates against one built implementation.

The receipt fingerprints the exact binary and learner source tree. It records
only tests actually executed by the independent wire/offline runners; it is not
a substitute for the stage-by-stage learner review or real-client acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent

GATES = {
    "status": [("wire", stage) for stage in ("07", "08", "09", "10", "11", "12")],
    "login": [("offline", "26")] + [("wire", stage) for stage in ("25", "26")],
    "multiplayer": [("offline", "27"), ("offline", "32")]
    + [("wire", stage) for stage in ("27", "28", "29", "30", "31")],
    "workers": [("offline", stage) for stage in ("49", "54")],
    "compression": [("offline", "59"), ("wire", "59")],
    "resilience": [("wire", "60")],
}
ORDER = tuple(GATES)


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def harness_hashes():
    return {name: sha256(ROOT / "tests" / name) for name in
            ("progressive.py", "wire.py", "offline.py", "wire_stages.json", "offline_stages.json")}


def implementation_files(implementation_root: pathlib.Path):
    """Return implementation input paths and their root-relative names."""
    if (implementation_root / "learner/src").is_dir() and (implementation_root / "learner/include").is_dir():
        directories = ("learner/src", "learner/include")
    elif (implementation_root / "src").is_dir():
        directories = ("src", "include") if (implementation_root / "include").is_dir() else ("src",)
    else:
        raise ValueError("implementation root must contain src or learner/src")
    paths = [(implementation_root / "CMakeLists.txt", "CMakeLists.txt")]
    for directory in directories:
        folder = implementation_root / directory
        paths.extend((path, path.relative_to(implementation_root).as_posix())
                     for path in folder.rglob("*") if path.is_file())
    return paths, directories


def implementation_tree_hash(implementation_root: pathlib.Path, paths=None) -> str:
    """Hash inputs that define this implementation, not the test harness."""
    if paths is None:
        paths, _ = implementation_files(implementation_root)
    digest = hashlib.sha256()
    for path, name in sorted(paths, key=lambda item: item[1]):
        relative = name.encode()
        data = path.read_bytes()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def gate_steps(through: str):
    final = ORDER.index(through)
    return [(gate, kind, stage)
            for gate in ORDER[:final + 1]
            for kind, stage in GATES[gate]]


def invoke(kind: str, stage: str, server: pathlib.Path) -> dict:
    runner = ROOT / "tests" / ("wire.py" if kind == "wire" else "offline.py")
    command = [sys.executable, str(runner), "--server", str(server),
               "--stage", stage, "--json"]
    try:
        completed = subprocess.run(command, cwd=ROOT, capture_output=True,
                                   text=True, timeout=100, check=False)
    except subprocess.TimeoutExpired as error:
        return {"kind": kind, "stage": stage, "status": "failed",
                "reason": f"runner timed out after 100 seconds: {error}",
                "command": command}
    except OSError as error:
        return {"kind": kind, "stage": stage, "status": "failed",
                "reason": f"could not start runner: {error}", "command": command}

    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"kind": kind, "stage": stage, "status": "failed",
                "reason": "runner did not emit JSON", "returncode": completed.returncode,
                "stdout": completed.stdout[-4000:], "stderr": completed.stderr[-4000:],
                "command": command}
    status = result.get("status")
    if status not in {"passed", "failed", "unsupported", "missing"}:
        status = "failed"
        result["reason"] = f"invalid runner status: {result.get('status')!r}"
    if status == "passed" and completed.returncode != 0:
        status = "failed"
        result["reason"] = f"runner claimed passed but exited {completed.returncode}"
    if status != "passed" and completed.returncode == 0:
        result["reason"] = result.get("reason", "runner exit code contradicted its status")
    return {"kind": kind, "stage": stage, **result, "status": status,
            "returncode": completed.returncode,
            "stderr": completed.stderr[-4000:] if completed.stderr else "",
            "command": command}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=pathlib.Path)
    parser.add_argument("--implementation-root", type=pathlib.Path, default=ROOT,
                        help="root of the source used to build --server (defaults to this course workspace)")
    parser.add_argument("--through", choices=ORDER, required=True,
                        help="run every earlier gate through this milestone")
    parser.add_argument("--receipt", type=pathlib.Path,
                        help="also save this exact source/binary test snapshot")
    parser.add_argument("--snapshot-dir", type=pathlib.Path,
                        help="copy the exact implementation source and binary to a new immutable directory")
    parser.add_argument("--json", action="store_true", help="emit one JSON object")
    args = parser.parse_args()
    server = args.server.resolve()
    implementation_root = args.implementation_root.resolve()
    if not server.is_file():
        report = {"status": "missing", "through": args.through,
                  "reason": f"server binary does not exist: {server}", "results": []}
        print(json.dumps(report, indent=2))
        return 1

    try:
        input_paths, source_directories = implementation_files(implementation_root)
        implementation_hash = implementation_tree_hash(implementation_root, input_paths)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "missing", "through": args.through,
                          "reason": f"invalid implementation root: {error}", "results": []}, indent=2))
        return 1

    result_rows = []
    for gate, kind, stage in gate_steps(args.through):
        row = invoke(kind, stage, server)
        row["gate"] = gate
        result_rows.append(row)

    statuses = {row["status"] for row in result_rows}
    overall = ("failed" if "failed" in statuses or "missing" in statuses else
               "unsupported" if "unsupported" in statuses else "passed")
    report = {
        "schema_version": 1,
        "status": overall,
        "through": args.through,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "server": str(server),
        "binary_sha256": sha256(server),
        "test_harness_sha256": harness_hashes(),
        "implementation_root": str(implementation_root),
        "implementation_tree_sha256": implementation_hash,
        "source_layout": list(source_directories),
        "gate_order": list(ORDER[:ORDER.index(args.through) + 1]),
        "results": result_rows,
        "evidence_limit": "This is one current source/binary snapshot. It does not establish earlier historical learner solutions, a real Minecraft client run, or full curriculum completion.",
    }
    if args.snapshot_dir:
        if overall != "passed":
            parser.error("refusing to preserve a milestone snapshot unless every gate passed")
        snapshot = args.snapshot_dir.resolve()
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        try:
            snapshot.mkdir()
        except FileExistsError:
            parser.error(f"snapshot directory already exists; refusing to overwrite: {snapshot}")
        try:
            shutil.copy2(server, snapshot / "blocksmith-server")
            shutil.copy2(implementation_root / "CMakeLists.txt", snapshot / "CMakeLists.txt")
            for directory in source_directories:
                shutil.copytree(implementation_root / directory, snapshot / directory)
        except OSError:
            shutil.rmtree(snapshot, ignore_errors=True)
            raise
        report["preserved_snapshot"] = {
            "directory": str(snapshot),
            "server_binary": str(snapshot / "blocksmith-server"),
            "implementation_source_sha256": report["implementation_tree_sha256"],
            "server_binary_sha256": report["binary_sha256"],
        }
        snapshot_manifest = snapshot / "regression-receipt.json"
        snapshot_manifest.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        report["snapshot_receipt"] = str(snapshot_manifest)
    if args.receipt:
        receipt = args.receipt.resolve()
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        report["receipt"] = str(receipt)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if overall == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
