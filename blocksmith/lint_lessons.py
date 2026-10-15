"""Lint authored lessons: structure, size, links, leftover markers. Advisory, never mutates."""
from __future__ import annotations

import re
from pathlib import Path

MAX_BYTES = 60_000
REQUIRED = ("Objective and prerequisites",)
LEFTOVER = re.compile(r"BLOCKSMITH_TODO|\bTODO\b|\bFIXME\b|lesson remains draft", re.I)


def lint_lesson(path: Path, stage_ids: set[str], hints=None) -> list[str]:
    text = path.read_text()
    problems = []
    if "```cpp" not in text and "```c++" not in text:
        problems.append("no C++ code example")
    if "./course" in text:
        problems.append("mentions the removed ./course command")
    if "BLOCKSMITH_SOURCE_SYNC_START" not in text:
        problems.append("missing source-sync markers")
    for number, hint in enumerate(hints or [], 1):
        if hint and hint.strip() not in text:
            problems.append(f"hint {number} does not match stages.json")
    if len(text.encode()) > MAX_BYTES:
        problems.append(f"{len(text.encode()) // 1000} KB exceeds {MAX_BYTES // 1000} KB authored budget")
    headings = re.findall(r"^## (.+?)\s*$", text, re.M)
    for required in REQUIRED:
        if required not in headings:
            problems.append(f"missing section: {required}")
    if not any(h.lower().startswith("hint") or "progressive hints" in h.lower() for h in headings):
        problems.append("missing hints section")
    if not any("explanation" in h.lower() for h in headings):
        problems.append("missing explanation section")
    dupes = {h for h in headings if headings.count(h) > 1}
    for heading in sorted(dupes):
        problems.append(f"duplicate heading: {heading}")
    if LEFTOVER.search(text.replace("<!-- BLOCKSMITH_SOURCE_SYNC", "")):
        problems.append("leftover TODO/draft marker")
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        target = target.split("#", 1)[0]
        if not target or "://" in target or target.startswith(("mailto:", "/")):
            continue
        if "." not in target and "/" not in target:  # code like `operator[](i)`, not a link
            continue
        if not (path.parent / target).resolve().exists():
            problems.append(f"broken link: {target}")
    m = re.match(r"(\d+[a-z]?)$", path.stem)
    if m and m.group(1) not in stage_ids:
        problems.append("lesson has no matching stage")
    return problems


def lint(root: Path, stage_ids: list[str]) -> dict[str, list[str]]:
    import json
    ids = set(stage_ids)
    hints = {}
    for stage in json.loads((root / "course_data/stages.json").read_text()):
        raw = stage.get("hints", {})
        values = [raw.get(k) for k in ("conceptual", "structural", "pseudocode")] if isinstance(raw, dict) else raw
        hints[stage["id"]] = [v if isinstance(v, str) else (v or {}).get("text") for v in values]
    out = {}
    for path in sorted((root / "course_data/lessons").glob("*.md")):
        if path.name.endswith(".sources.md"):
            continue
        issues = lint_lesson(path, ids, hints.get(path.stem))
        if issues:
            out[path.stem] = issues
    return out
