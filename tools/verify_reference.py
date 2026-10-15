#!/usr/bin/env python3
"""Prove every companion lab is solvable: run the archived reference against course_data/checks.json."""
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "instructor_artifacts/blocksmith-teaching-checkpoint.tar.gz"


def main():
    if not ARCHIVE.is_file():
        print(f"missing {ARCHIVE.relative_to(ROOT)}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="blocksmith-ref-") as tmp:
        with tarfile.open(ARCHIVE) as tar:
            members = [m for m in tar.getmembers()
                       if m.name.startswith("blocksmith-teaching-package/blocksmith-lab-reference/")
                       and m.isfile()]
            tar.extractall(tmp, members=members, filter="data")
        runner = Path(tmp) / "blocksmith-teaching-package/blocksmith-lab-reference/run_all.py"
        text = runner.read_text()
        # The archived runner predates the blocksmith/ package layout.
        runner.write_text(text.replace("tools/check_lab.py", "blocksmith/check_lab.py"))
        return subprocess.run([sys.executable, str(runner), "--course-root", str(ROOT)],
                              cwd=tmp).returncode


if __name__ == "__main__":
    raise SystemExit(main())
