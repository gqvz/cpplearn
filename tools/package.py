#!/usr/bin/env python3
"""Export a learner-only bundle with a reproducible file manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ["blocksmith", "README.md", "pyproject.toml", "CMakeLists.txt", "course_data", "learner", "tests", "tools", "docs", "web"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist/blocksmith-learner.tar.gz")
    parser.add_argument("--include-pdf", action="store_true",
                        help="include the user-supplied RIP Tutorial PDF for offline reading")
    args = parser.parse_args()
    files = []
    for name in INCLUDE:
        path = ROOT / name
        files.extend([path] if path.is_file() else [item for item in path.rglob("*") if item.is_file()])
    if args.include_pdf:
        files.append(ROOT / "cplusplus.pdf")
    for filename in ("learncpp_toc_snapshot.json", "learncpp_body_hashes.json"):
        snapshot = ROOT / "sources" / filename
        if snapshot.exists():
            files.append(snapshot)
    files.extend(path for path in (ROOT / "sources/protocol").rglob("*") if path.is_file())
    files.append(ROOT / "sources/dependencies.lock.json")
    files = sorted({path for path in files if "__pycache__" not in path.parts and
                    not path.name.endswith(".pyc") and "instructor" not in path.relative_to(ROOT).parts
                    and "extra_inputs" not in path.relative_to(ROOT).parts
                    and path.relative_to(ROOT).as_posix() != "docs/INSTRUCTOR.md"})
    manifest = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(args.output, "w:gz") as bundle:
        for path in files:
            info = bundle.gettarinfo(str(path), arcname="blocksmith/" + str(path.relative_to(ROOT)))
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = 0
            with path.open("rb") as source:
                bundle.addfile(info, source)
    manifest_path = args.output.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{args.output}: {len(files)} files; manifest {manifest_path}")


if __name__ == "__main__":
    main()
