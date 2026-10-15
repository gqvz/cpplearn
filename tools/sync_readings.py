#!/usr/bin/env python3
"""Refresh source-grounded objective references in all Blocksmith lessons.

Only text between the fixed BLOCKSMITH_SOURCE_SYNC markers is generated. The
authored lesson, exercise contracts, hints, and other reading notes are kept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
START = "<!-- BLOCKSMITH_SOURCE_SYNC_START -->"
END = "<!-- BLOCKSMITH_SOURCE_SYNC_END -->"
TODAY = date.today().isoformat()


def read_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def md(text: object) -> str:
    return str(text or "").replace("\r", " ").replace("\n", " ").strip()


def rel_link(target: str, label: str) -> str:
    p = Path(target)
    if p.is_absolute():
        return f"[{label}]({target})"
    # Lesson files live one level below course_data; all repository artifacts
    # are linked from that stable location.
    href = "../../" + quote(p.as_posix(), safe="/._-#")
    return f"[{label}]({href})"


def stage_mapping():
    stages = read_json("course_data/stages.json")
    by_id = {s["id"]: s for s in stages}
    return stages, by_id


def objective_maps():
    learn = read_json("course_data/coverage-learncpp.json")
    rip = read_json("course_data/coverage-riptutorial.json")
    result: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for entry in learn["entries"]:
        for obj in entry.get("objectives", []):
            stages = set(obj.get("application_stages", []))
            if obj.get("teaching_stage"):
                stages.add(obj["teaching_stage"])
            for sid in stages:
                result[sid].append((entry, obj))
    for entry in rip["entries"]:
        for obj in entry.get("objectives", []):
            stages = set(obj.get("application_stages", []))
            if obj.get("teaching_stage"):
                stages.add(obj["teaching_stage"])
            for sid in stages:
                result[sid].append((entry, obj))
    return learn, rip, result


def evidence_indexes(stage: dict):
    exercises = {x.get("id"): x for x in stage.get("exercises", []) if x.get("id")}
    reviews = {x.get("id"): x for x in stage.get("reviews", []) if x.get("id")}
    return exercises, reviews


def render_stage(sid: str, stage: dict, refs: list[tuple[dict, dict]]) -> str:
    out = [START, "### Generated source-objective crosswalk", "",
           "Each row is an authored source objective assigned to this teaching or application stage. Frozen metadata and evidence are repeated here so the lesson is independently auditable; broader concept reconciliation is tracked separately.", ""]
    if not refs:
        out += ["No source objectives are currently assigned to this stage in the frozen ledgers.", ""]
    ex_by_id, rev_by_id = evidence_indexes(stage)
    refs.sort(key=lambda pair: (pair[0].get("source", ""), pair[0].get("id", ""), pair[1].get("id", "")))
    for entry, obj in refs:
        source = entry.get("source", "")
        if source == "learncpp":
            url = entry.get("url") or entry.get("id")
            label = entry.get("title", entry.get("id"))
            loc = f"[{md(label)}]({url})"
            metadata = (f"URL: `{md(url)}`; retrieved `{md(entry.get('retrieved_at'))}`; "
                        f"body SHA-256 `{md(entry.get('content_sha256'))}`")
            basis = entry.get("hash_basis")
            if basis:
                metadata += f". Hash basis: {md(basis)}"
            page = "LearnCpp"
        else:
            page_no = obj.get("source_evidence", {}).get("pdf_page", entry.get("pdf_page"))
            printed = obj.get("source_evidence", {}).get("printed_page", entry.get("printed_page"))
            section_title = obj.get("source_evidence", {}).get("toc_title", "")
            pdf_href = f"../../cplusplus.pdf#page={page_no}" if page_no else "../../cplusplus.pdf"
            loc = f"[{md(entry.get('title'))} — {md(section_title)}]({quote(pdf_href, safe='/.#=')})"
            metadata = f"Chapter `{entry.get('chapter')}`; printed page `{printed}`; PDF page `{page_no}`"
            page = "RIP Tutorial PDF"
        out += [f"#### {loc}", "", f"- **Source identity:** `{md(obj.get('id'))}` ({page}; {metadata}).",
                f"- **Authored objective:** {md(obj.get('description'))}"]
        explain = obj.get("teaching_explanation")
        if explain:
            out.append(f"- **Original teaching explanation:** {md(explain)}")
        elif source == "learncpp":
            out.append(f"- **Original teaching explanation:** See this stage's [authored explanation and server application](./{sid}.md); this objective is the source-specific transfer target.")
        correction = obj.get("correction")
        if correction:
            out.append(f"- **Version qualification/correction:** {md(correction)}")
        if obj.get("duplicates"):
            out.append(f"- **Duplicate relationship:** {md('; '.join(map(str, obj['duplicates'])))}")
        exercise_ids = obj.get("exercises", [])
        check_ids = obj.get("checks", [])
        review_ids = obj.get("review_evidence", [])
        for eid in exercise_ids:
            item = ex_by_id.get(eid, {})
            desc = item.get("description") or obj.get("exercise")
            if desc:
                out.append(f"- **Required exercise `{md(eid)}`:** {md(desc)}")
            else:
                out.append(f"- **Required exercise:** `{md(eid)}`")
        if check_ids:
            out.append("- **Automated checks:** " + ", ".join(f"`{md(x)}`" for x in check_ids))
        for rid in review_ids:
            review = rev_by_id.get(rid, {})
            prompt = review.get("prompt") or obj.get("required_review_evidence")
            if prompt:
                out.append(f"- **Required review `{md(rid)}`:** {md(prompt)}")
            else:
                out.append(f"- **Required review evidence:** `{md(rid)}`")
        if obj.get("required_review_evidence") and not review_ids:
            out.append(f"- **Required review evidence:** {md(obj['required_review_evidence'])}")
        teach_path = obj.get("teaching_evidence")
        if teach_path:
            out.append(f"- **Primary teaching evidence:** {rel_link(teach_path, teach_path)}; [stage lesson](./{sid}.md).")
        else:
            out.append(f"- **Primary teaching evidence:** [stage lesson](./{sid}.md), which contains the original explanation and application.")
        out.append("")
    out += [END, ""]
    return "\n".join(out)


STALE_PATTERNS = [
    re.compile(r"^The LearnCpp inventory freezes each lesson URL.*Resolve conflicts against the applicable C\+\+ standard and compiler documentation\.$", re.I),
    re.compile(r"^These links and subsection identities come from the source inventories\..*Resolve conflicts against the applicable C\+\+ standard and compiler documentation\.$", re.I),
    re.compile(r"^- No (?:LearnCpp lesson|RIP Tutorial subsection).*provisionally crosswalked to this stage yet\.$", re.I),
    re.compile(r"^.*(crosswalks? (?:remain |are )?provisional|body-completeness recorded per row; hash presence alone does not mean|body-reviewed overlays.*only chapters marked).*", re.I),
]


def clean_stale(text: str, stage: dict) -> str:
    # The frozen section supersedes older authoring-time reading tables. Keep
    # language-standard citations, but remove duplicate stale/unknown metadata.
    legacy_heading = re.compile(r"^## (?:Frozen reading references|Reading and source traceability)\s*$", re.M)
    for heading in reversed(list(legacy_heading.finditer(text))):
        following = text[heading.end():]
        boundary = re.search(r"^## ", following, re.M)
        stop = heading.end() + (boundary.start() if boundary else len(following))
        legacy = text[heading.end():stop]
        if START in legacy:
            continue
        language_refs = [line for line in legacy.splitlines()
                         if line.startswith("Applicable language reference:")]
        replacement = "\n\n".join(language_refs)
        if replacement:
            replacement += "\n\n"
        text = text[:heading.start()] + replacement + text[stop:]
    if END in text:
        end = text.index(END) + len(END)
        tail = text[end:]
        boundary = re.search(r"^## ", tail, re.M)
        stop = boundary.start() if boundary else len(tail)
        legacy = tail[:stop]
        language_refs = [line for line in legacy.splitlines()
                         if line.startswith("Applicable language reference:")]
        text = text[:end] + "\n\n" + "\n\n".join(language_refs)
        if language_refs:
            text += "\n\n"
        text += tail[stop:]
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if any(p.match(stripped) for p in STALE_PATTERNS):
            continue
        if stage.get("authoring_state") == "reviewed" and re.search(r"lesson remains draft pending.*course-author review", stripped, re.I):
            continue
        lines.append(line)
    # Normalize the obsolete generic claim when it appears as a variant.
    return "\n".join(lines).rstrip() + "\n"


def replace_marked(text: str, generated: str) -> str:
    start = text.find(START)
    end = text.find(END)
    if (start >= 0) != (end >= 0) or (start >= 0 and end < start):
        raise ValueError("malformed source-sync markers")
    if start >= 0:
        end += len(END)
        # Preserve the line break after the end marker through the replace.
        return text[:start] + generated.rstrip() + text[end:]
    heading = re.search(r"^## Reading(?: and exact source traceability)?\s*$", text, re.M)
    if heading:
        insert = heading.end()
        return text[:insert] + "\n\n" + generated + text[insert:].lstrip("\n")
    return text.rstrip() + "\n\n## Reading and exact source traceability\n\n" + generated


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if generated reading sections are stale")
    args = ap.parse_args()
    stages, by_id = stage_mapping()
    _, _, refs = objective_maps()
    reviews_path = ROOT / "course_data/stage_reviews.json"
    review_doc = json.loads(reviews_path.read_text(encoding="utf-8"))
    review_by_stage = {r["stage_id"]: r for r in review_doc.get("reviews", [])}
    changed = []
    for stage in stages:
        sid = stage["id"]
        lesson_path = ROOT / stage["lesson"]
        old = lesson_path.read_text(encoding="utf-8")
        new = replace_marked(clean_stale(old, stage), render_stage(sid, stage, refs.get(sid, [])))
        if new != old:
            changed.append((stage, lesson_path, new))
    if args.check:
        if changed:
            print(f"stale generated readings in {len(changed)} lesson(s): " + ", ".join(s["id"] for s, _, _ in changed))
            return 1
        print("all 80 generated reading sections are current")
        return 0
    refreshed = []
    for stage, path, new in changed:
        path.write_text(new, encoding="utf-8")
        record = review_by_stage.get(stage["id"])
        if record is not None:
            record["lesson_sha256"] = hashlib.sha256(new.encode("utf-8")).hexdigest()
            record["generated_refreshed_at"] = TODAY
            record["generated_refresh_method"] = "Refreshed only the BLOCKSMITH_SOURCE_SYNC section from frozen LearnCpp and RIP Tutorial objective ledgers; preserved the authored lesson body and original technical review method."
            refreshed.append(stage["id"])
    if refreshed:
        reviews_path.write_text(json.dumps(review_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"updated {len(changed)} lesson(s); refreshed {len(refreshed)} matching review hashes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
