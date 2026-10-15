#!/usr/bin/env python3
"""Recompute LearnCpp body hashes from persisted numbered extractor lines."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIDE = ROOT / "sources/learncpp_body_hashes.json"


def main() -> None:
    ledger = json.loads(SIDE.read_text(encoding="utf-8"))
    basis = (
        "SHA-256 of numbered LearnCpp web-extractor body lines from H1 through "
        "the line before the next/back navigation line, joined with LF; extracted text, not raw HTML."
    )
    for row in ledger["entries"]:
        rel = row.get("capture_cache")
        if not rel:
            row.update({"body_complete": False, "content_sha256": None,
                        "body_chars": 0, "body_lines": 0, "hash_basis": None})
            continue
        path = ROOT / rel
        if not path.exists():
            row.update({"body_complete": False, "content_sha256": None,
                        "body_chars": 0, "body_lines": 0, "hash_basis": None})
            continue
        cached = json.loads(path.read_text(encoding="utf-8"))
        lines = {int(k): v for k, v in cached.get("lines", {}).items()}
        total = int(cached.get("total_lines") or 0)
        heading = next((n for n, line in sorted(lines.items())
                        if line.lstrip().startswith("# ")), None)
        navigation = next((n for n, line in sorted(lines.items())
                           if heading is not None and n > heading
                           and "Back to table of contents" in line
                           and ("Next lesson" in line or "Previous lesson" in line)), None)
        body = ([f"L{n}: {lines[n]}" for n in range(heading, navigation)
                 if n in lines] if heading is not None and navigation is not None else [])
        line_coverage = sum(1 for n in lines if 0 <= n < total)
        complete = bool(body) and total > 0 and line_coverage == total and all(n in lines for n in range(total))
        row.update({
            "content_sha256": hashlib.sha256("\n".join(body).encode("utf-8")).hexdigest() if body else None,
            "body_chars": sum(map(len, body)),
            "body_lines": len(body),
            "body_complete": complete,
            "hash_basis": basis if body else None,
            "capture_total_lines": total,
            "capture_returned_lines": len(lines),
            "capture_line_coverage": line_coverage,
        })
    ledger["complete_body_hash_count"] = sum(bool(r.get("body_complete")) for r in ledger["entries"])
    ledger["line_complete_body_hash_count"] = sum(
        bool(r.get("body_complete")) and r.get("capture_total_lines", 0) == r.get("capture_line_coverage")
        for r in ledger["entries"])
    ledger["partial_body_hash_count"] = sum(bool(r.get("content_sha256")) and not r.get("body_complete") for r in ledger["entries"])
    ledger["missing_body_hash_count"] = sum(not r.get("content_sha256") for r in ledger["entries"])
    ledger["freeze_complete"] = len(ledger["entries"]) == 356 and ledger["line_complete_body_hash_count"] == 356
    SIDE.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CHECKPOINT complete={ledger['complete_body_hash_count']} partial={ledger['partial_body_hash_count']} missing={ledger['missing_body_hash_count']} freeze_complete={ledger['freeze_complete']}")
    for row in ledger["entries"]:
        if not row.get("body_complete"):
            print(f"INCOMPLETE {row['title']}: {row.get('capture_line_coverage')}/{row.get('capture_total_lines')} lines; cache={row.get('capture_cache')}")


if __name__ == "__main__":
    main()
