#!/usr/bin/env python3
"""Merge one batch of LearnCpp web-extractor outputs into the hash ledger.

Input is a JSON array of {url, text} captures. Captured article bodies are not
written to the workspace; only line coverage, metadata, and SHA-256 are kept.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIDE = ROOT / "sources/learncpp_body_hashes.json"
CACHE = ROOT / "sources/cache/learncpp-lines"


def main(path: str) -> None:
    ledger = json.loads(SIDE.read_text(encoding="utf-8"))
    by_url = {row["url"]: row for row in ledger["entries"]}
    basis = (
        "SHA-256 of numbered LearnCpp web-extractor body lines from H1 through "
        "the line before next/back navigation, joined with LF; extracted text, not raw HTML."
    )
    for capture in json.loads(Path(path).read_text(encoding="utf-8")):
        url, text = capture["url"], capture["text"]
        row = by_url.get(url)
        if row is None:
            print(f"SKIP unknown URL: {url}")
            continue
        matches = list(re.finditer(r"(?:^|\s)L(\d+): ?", text))
        incoming = {
            int(match.group(1)): text[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)].strip()
            for i, match in enumerate(matches)
        }
        total_match = re.search(r"Total lines: (\d+)", text)
        total = int(total_match.group(1)) if total_match else 0
        # Keep parsed extractor lines in an ignored, non-package cache so
        # multiple line windows can be joined without retaining page HTML.
        cache_name = hashlib.sha256(url.encode("utf-8")).hexdigest() + ".json"
        cache_path = CACHE / cache_name
        CACHE.mkdir(parents=True, exist_ok=True)
        cached = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {"url": url, "total_lines": 0, "lines": {}}
        lines = {int(k): v for k, v in cached.get("lines", {}).items()}
        lines.update(incoming)
        total = total or int(cached.get("total_lines", 0))
        cached = {"url": url, "total_lines": total, "lines": {str(k): v for k, v in sorted(lines.items())}}
        cache_path.write_text(json.dumps(cached, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        heading = next((n for n, line in lines.items() if line.lstrip().startswith("# ")), None)
        # Article prose often says "Next lesson". The real navigation line
        # combines the next/previous links with the table-of-contents link;
        # require the latter so prose cannot truncate the captured body.
        navigation = next((n for n, line in sorted(lines.items())
                           if heading is not None and n > heading
                           and "Back to table of contents" in line
                           and ("Next lesson" in line or "Previous lesson" in line)), None)
        body = [f"L{n}: {lines[n]}" for n in range(heading or 0, navigation if navigation is not None else total)
                if heading is not None and n in lines]
        complete = (
            bool(body) and total > 0 and all(n in lines for n in range(total))
            and navigation is not None
        )
        row.update({
            "content_sha256": hashlib.sha256("\n".join(body).encode("utf-8")).hexdigest() if body else None,
            "body_chars": sum(map(len, body)),
            "body_lines": len(body),
            "body_complete": complete,
            "hash_basis": basis if body else None,
            "capture_total_lines": total,
            "capture_returned_lines": len(lines),
            "capture_cache": f"sources/cache/learncpp-lines/{cache_name}",
            "capture_line_coverage": len([n for n in lines if n < total]),
        })
        print(f"{row['title']}: {'complete' if complete else 'partial' if body else 'missing'} ({len(body)}/{total} body lines)")

    ledger["entries"] = list(by_url.values())
    ledger["page_fetch_count"] = len(ledger["entries"])
    ledger["complete_body_hash_count"] = sum(bool(row.get("body_complete")) for row in ledger["entries"])
    ledger["line_complete_body_hash_count"] = sum(
        bool(row.get("body_complete"))
        and row.get("capture_total_lines") is not None
        and row.get("capture_line_coverage") == row.get("capture_total_lines")
        for row in ledger["entries"]
    )
    ledger["partial_body_hash_count"] = sum(bool(row.get("content_sha256")) and not row.get("body_complete") for row in ledger["entries"])
    ledger["missing_body_hash_count"] = sum(not row.get("content_sha256") for row in ledger["entries"])
    ledger["freeze_complete"] = (
        len(ledger["entries"]) == 356
        and ledger["line_complete_body_hash_count"] == 356
        and all(bool(row.get("content_sha256")) for row in ledger["entries"])
    )
    ledger["hash_basis"] = "Per-entry basis is recorded; legacy rows retain their original extracted-body-text basis."
    SIDE.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CHECKPOINT complete={ledger['complete_body_hash_count']} partial={ledger['partial_body_hash_count']} missing={ledger['missing_body_hash_count']} freeze_complete={ledger['freeze_complete']}")


if __name__ == "__main__":
    main(sys.argv[1])
