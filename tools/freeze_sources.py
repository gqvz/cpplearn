#!/usr/bin/env python3
"""Build source coverage inventories from the supplied RIP PDF text and a LearnCpp TOC capture.

This only freezes source metadata and traceability. It does not mark lessons reviewed,
invent automated checks, or treat headings as completed instruction.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RIP_TEXT = ROOT / "sources/riptutorial.txt"
RIP_PDF = ROOT / "cplusplus.pdf"
LEARNCPP_CAPTURE = ROOT / "sources/learncpp_toc_snapshot.json"
LEARNCPP_HASHES = ROOT / "sources/learncpp_body_hashes.json"
OUT = ROOT / "course_data"
AUTHORED = OUT / "authored"

CHAPTER_RE = re.compile(r"^Chapter\s+(\d+):\s*(.*?)(?:\s{2,}(\d+))?\s*$")
TOC_LINE_RE = re.compile(r"^(\s*)(.*?)\s{2,}(\d+)\s*$")
FOOTER_RE = re.compile(r"https://riptutorial\.com/\s*(\d+)\s*$")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pdf_pages(text: str) -> tuple[list[str], dict[int, int]]:
    pages = text.split("\f")
    printed_to_pdf: dict[int, int] = {}
    for pdf_number, page in enumerate(pages, 1):
        for line in reversed(page.splitlines()[-8:]):
            match = FOOTER_RE.search(line.strip())
            if match:
                printed_to_pdf.setdefault(int(match.group(1)), pdf_number)
                break
    return pages, printed_to_pdf


def rip_stage(title: str, chapter_title: str) -> str | None:
    s = (title + " " + chapter_title).lower()
    # Explicit mappings must precede broad lexical rules: this chapter's
    # "argument" is ADL, not a command-line argument.
    if "argument dependent name lookup" in s or "argument-dependent lookup" in s or "adl" in s:
        return "41"
    if "undefined behavior" in s or "undefined behaviour" in s:
        return "61"
    if "union" in s:
        return "62"
    if any(word in s for word in ("rtti", "run-time type information", "runtime type information", "dynamic_cast", "typeid")):
        return "35"
    if any(word in s for word in ("memory order", "memory model")):
        return "51"
    if "atomic" in s:
        return "50"
    if any(word in s for word in ("thread", "mutex", "concurr", "parallel", "future", "semaphore")):
        return "47"
    if "perfect forwarding" in s:
        return "44"
    if "copy elision" in s or "rule of three" in s or "rule of five" in s or "rule of zero" in s:
        return "15a"
    if "profiling" in s:
        return "55"
    if "refactoring" in s:
        return "58"
    if "pimpl" in s:
        return "34"
    if "std::function" in s or "type erasure" in s:
        return "38"
    if "std::any" in s:
        return "42"
    if "alignment" in s:
        return "07a"
    rules = [
        (("hello world", "getting started", "compilation", "compiler", "linker", "build", "preprocessor", "header"), "02"),
        (("namespace", "scope", "linkage", "declaration", "using"), "03"),
        (("command line", "argv", "argc"), "04"),
        (("test", "debug", "assert", "error", "diagnos"), "06b"),
        (("bit", "integer", "arithmetic", "numeric", "number", "overflow", "type conversion", "type keyword"), "07a"),
        (("string", "character", "encoding", "unicode"), "08"),
        (("socket", "network", "tcp", "http"), "10"),
        (("packet", "protocol", "serialization", "binary", "byte", "endian", "varint"), "07"),
        (("array", "vector", "container", "list", "iterator", "algorithm", "map", "set", "unordered", "iteration"), "20a"),
        (("pointer", "reference", "lifetime", "memory", "allocation", "move", "smart", "ownership", "destructor", "copy elision", "value categor", "rule of three", "rule of five", "rule of zero"), "14"),
        (("class", "object", "member", "operator", "friend", "constructor", "overload"), "13"),
        (("template", "generic", "constexpr", "metaprogram", "type trait", "sfinae", "concept", "decltype", "type inference", "trailing return", "perfect forwarding"), "39"),
        (("memory order", "memory model"), "51"),
        (("atomic",), "50"),
        (("thread", "mutex", "concurr", "parallel", "future", "semaphore"), "47"),
        (("file", "stream", "input/output", "iostream", "io "), "59a"),
        (("virtual", "inheritance", "polymorph", "rtti", "dynamic_cast", "type erasure"), "33"),
        (("exception", "throw", "catch", "noexcept"), "17"),
        (("literal", "standard", "c++11", "c++14", "c++17", "c++20", "c++23", "deprecated", "historical"), "65a"),
        (("random", "time", "performance", "optimization", "benchmark", "profiling"), "55"),
        (("alignment", "digit separator", "union"), "07a"),
        (("pimpl", "type erasure", "std::any"), "34"),
        (("refactoring",), "58"),
    ]
    for words, stage in rules:
        if any(word in s for word in words):
            return stage
    return None


LEARNCPP_CHAPTER_STAGES = {
    "0": ["01", "02", "06"], "1": ["01", "04", "07a", "08"],
    "2": ["02", "03", "05"], "3": ["06b"], "4": ["07a"],
    "5": ["07a", "08", "39"], "6": ["07", "36a"], "O": ["07"],
    "7": ["03", "05"], "8": ["27", "28"], "9": ["06", "17"],
    "10": ["07a", "39"], "11": ["39", "40a"], "F": ["39"],
    "12": ["14", "14a"], "13": ["20a", "40a"],
    "14": ["13", "14", "14a"], "15": ["15a", "20a"],
    "16": ["20a"], "17": ["20a"], "18": ["32a"],
    "19": ["14", "15a"], "20": ["04", "32a", "36a", "43a"],
    "21": ["36a"], "22": ["14", "15a"], "23": ["32b", "33"],
    "24": ["33"], "25": ["33"], "26": ["39", "40a"],
    "27": ["17", "15a"], "28": ["59a"], "A": ["59a"],
    "B": ["65a"], "C": ["65b"], "D": ["65b"],
}

STAGE_IDS = [f"{n:02d}" for n in range(1, 67)] + [
    "06a", "06b", "07a", "14a", "15a", "20a", "32a", "32b",
    "36a", "40a", "43a", "59a", "65a", "65b",
]


def stage_ids_for_learncpp(item: dict) -> list[str]:
    stages = list(LEARNCPP_CHAPTER_STAGES.get(str(item.get("chapter")), []))
    title = item.get("title", "").lower()
    if any(x in title for x in ("ctad", "deduction guide", "alias template")):
        stages = ["40a"]
    elif "string_view" in title:
        stages = ["14a"]
    elif "selection sort" in title:
        stages = ["32a"]
    elif "move_if_noexcept" in title:
        stages = ["15a"]
    elif "random file i/o" in title:
        stages = ["59a"]
    return stages


def application_stages_for_learncpp(item: dict) -> list[str]:
    """Add narrowly relevant reading links for early network milestones."""
    chapter = str(item.get("chapter"))
    title = item.get("title", "").lower()
    applications: list[str] = []
    if chapter == "O":
        applications.append("09")  # bit fields and masks in packet payloads
    if chapter == "16" and any(x in title for x in ("array indexing", "array length", "array")):
        applications.append("09")  # bounded frame buffers
    if chapter == "22" and any(x in title for x in ("unique_ptr", "move constructor", "std::move")):
        applications.append("10")  # socket and buffer ownership/transfer
    if chapter == "8" and any(x in title for x in ("if statement", "switch", "enumeration", "enum")):
        applications.extend(["11", "12"])  # protocol state and response dispatch
    if chapter in ("5", "22") and any(x in title for x in ("string", "string_view")):
        applications.append("12")  # status response and packet text fields
    return list(dict.fromkeys(applications))


def parse_rip() -> dict:
    if not RIP_TEXT.exists() and RIP_PDF.exists():
        RIP_TEXT.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftotext", "-layout", str(RIP_PDF), str(RIP_TEXT)], check=True)
    if not RIP_TEXT.exists():
        raise FileNotFoundError(f"Missing {RIP_TEXT} and {RIP_PDF}; supply the PDF or extracted text.")
    raw = RIP_TEXT.read_text(encoding="utf-8")
    pages, printed_to_pdf = pdf_pages(raw)
    toc = raw.split("\fAbout\n", 1)[0]
    lines = toc.splitlines()
    chapters: list[dict] = []
    current: dict | None = None
    line_index = 0
    while line_index < len(lines):
        line = lines[line_index]
        cm = CHAPTER_RE.match(line)
        if cm:
            if current:
                chapters.append(current)
            title = cm.group(2).strip()
            printed_page = int(cm.group(3)) if cm.group(3) else None
            if printed_page is None:
                # A single unusually long TOC title wraps, with its page number on its own line.
                continuation = []
                lookahead = line_index + 1
                while lookahead < len(lines) and not re.fullmatch(r"\s*\d+\s*", lines[lookahead]):
                    if CHAPTER_RE.match(lines[lookahead]):
                        break
                    continuation.append(lines[lookahead].strip())
                    lookahead += 1
                if lookahead < len(lines) and re.fullmatch(r"\s*\d+\s*", lines[lookahead]):
                    printed_page = int(lines[lookahead].strip())
                    title = " ".join([title, *[x for x in continuation if x]]).strip()
                    line_index = lookahead
            current = {"number": int(cm.group(1)), "title": title,
                       "printed_page": printed_page, "sections": []}
            line_index += 1
            continue
        if current is None:
            line_index += 1
            continue
        sm = TOC_LINE_RE.match(line)
        if not sm:
            line_index += 1
            continue
        title = sm.group(2).strip()
        if not title or title.startswith("Chapter ") or title == "Credits":
            line_index += 1
            continue
        printed = int(sm.group(3))
        indent = len(sm.group(1).expandtabs(4))
        current["sections"].append({"title": title, "printed_page": printed,
                                    "depth": 1 if indent < 3 else 2})
        line_index += 1
    if current:
        chapters.append(current)

    entries: list[dict] = []
    section_counts: dict[int, int] = {}
    for chapter in chapters:
        if chapter["number"] == 100:
            # The TOC clips this title; the source chapter heading wraps onto three body lines.
            match = re.search(r"\fChapter 100: (.*?)\nExamples\n", raw, re.S)
            if match:
                chapter["title"] = " ".join(match.group(1).split())
        objectives = []
        for i, section in enumerate(chapter["sections"], 1):
            ident = f"chapter-{chapter['number']:03d}/section-{i:03d}"
            pdf_page = printed_to_pdf.get(section["printed_page"])
            body = pages[pdf_page - 1] if pdf_page else ""
            objective = {
                "id": ident,
                "description": f"Explain the behavior and use cases of '{section['title']}', using the source chapter's examples and qualifications.",
                "teaching_stage": rip_stage(section["title"], chapter["title"]),
                "application_stages": [],
                "prerequisites": [],
                "exercises": [],
                "checks": [],
                "review_evidence": [],
                "version": "RIP Tutorial PDF snapshot (2019); claims require current-standard review.",
                "duplicates": [],
                "correction": None,
                "authoring_state": "draft",
                "source_evidence": {
                    "toc_title": section["title"],
                    "toc_depth": section["depth"],
                    "printed_page": section["printed_page"],
                    "pdf_page": pdf_page,
                    "body_page_sha256": sha256(body.encode("utf-8")) if body else None,
                    "body_page_available": bool(body),
                },
            }
            objectives.append(objective)
        chapter_stage = next((o["teaching_stage"] for o in objectives if o["teaching_stage"]), None)
        for objective in objectives:
            evidence = objective["source_evidence"]
            evidence["mapping_method"] = "source-section keyword match" if objective["teaching_stage"] else "chapter-level fallback; review required"
            if objective["teaching_stage"] is None:
                objective["teaching_stage"] = chapter_stage
            # Map individual undefined-behavior examples to the dedicated
            # classification stage and retain the related application lab.
            if chapter["number"] == 136:
                topic = evidence["toc_title"].lower()
                application = None
                if any(x in topic for x in ("integer", "division by zero", "shift", "overflow during conversion", "pointer arithmetic", "floating point overflow")):
                    application = "07a"
                elif "string literal" in topic:
                    application = "08"
                elif "out-of-bounds" in topic:
                    application = "20a"
                elif any(x in topic for x in ("allocation", "deallocation", "dangling", "null pointer", "destroying an object")):
                    application = "14"
                elif any(x in topic for x in ("definition", "namespace", "uninitialized")):
                    application = "03" if "namespace" in topic or "definition" in topic else "06a"
                elif any(x in topic for x in ("virtual", "base-to-derived", "derived object", "member through", "pointer to member")):
                    application = "35"
                elif "template" in topic:
                    application = "39"
                elif "function pointer" in topic:
                    application = "43a"
                elif "const object" in topic:
                    application = "13"
                objective["teaching_stage"] = "61"
                objective["source_evidence"]["mapping_method"] = "undefined-behavior classification; application mapping requires review"
                if application:
                    objective["application_stages"] = [application]
        section_counts[chapter["number"]] = len(objectives)
        entries.append({
            "source": "riptutorial",
            "id": f"chapter-{chapter['number']:03d}",
            "title": chapter["title"],
            "chapter": chapter["number"],
            "printed_page": chapter["printed_page"],
            "pdf_page": printed_to_pdf.get(chapter["printed_page"]),
            "objectives": objectives,
        })
    if [c["number"] for c in chapters] != list(range(1, 148)):
        raise ValueError(f"Expected chapters 1..147, found {[c['number'] for c in chapters]}")
    return {
        "schema_version": 1,
        "source": "riptutorial",
        "freeze": {
            "retrieved_at": "local supplied snapshot; PDF metadata 2019-01-18",
            "complete": True,
            "freeze_complete": True,
            "coverage_complete": False,
            "input_pdf": "cplusplus.pdf",
            "input_pdf_sha256": sha256(RIP_PDF.read_bytes()),
            "input_text": "sources/riptutorial.txt",
            "input_text_sha256": sha256(RIP_TEXT.read_bytes()),
            "page_numbering": "pdf_page is the 1-based PDF page index; printed_page is the footer/TOC page number",
            "toc_inventory_entries": len(entries),
            "objective_count": sum(section_counts.values()),
            "authoring_state": "draft",
            "limitations": ["The PDF is a historical source; applicable-standard qualifications and corrections are recorded in authored objective evidence."],
        },
        "stage_crosswalk": crosswalk(entries, "riptutorial"),
        "entries": entries,
    }


def parse_learncpp() -> dict:
    if not LEARNCPP_CAPTURE.exists():
        return {"schema_version": 1, "source": "learncpp", "freeze": {
            "retrieved_at": "2026-10-07", "hash_basis": None,
            "limitation": "A current table-of-contents capture is not available in the workspace."}, "entries": []}
    capture = json.loads(LEARNCPP_CAPTURE.read_text(encoding="utf-8"))
    entries = []
    for item in capture.get("entries", []):
        url = item.get("url")
        title = item.get("title")
        if not url or not title:
            continue
        identity = item.get("id") or url
        stages = stage_ids_for_learncpp(item)
        applications = [s for s in application_stages_for_learncpp(item) if s not in stages]
        entries.append({
            "source": "learncpp", "id": identity, "title": title, "url": url,
            "retrieved_at": item.get("retrieved_at", capture.get("freeze", {}).get("retrieved_at")),
            "content_sha256": item.get("content_sha256"), "hash_basis": item.get("hash_basis"),
            "capture_transport": item.get("capture_transport"),
            "chapter": item.get("chapter"), "printed_page": None, "pdf_page": None,
            "objectives": [{
                "id": f"{identity}#objective-001",
                "description": None,
                "teaching_stage": stages[0] if stages else None,
                "application_stages": [*stages[1:], *applications], "prerequisites": [],
                "exercises": [], "checks": [], "review_evidence": [], "version": None,
                "duplicates": [], "correction": None, "authoring_state": "pending",
                "source_evidence": {"toc_title": title, "retrieved_at": item.get("retrieved_at", capture.get("freeze", {}).get("retrieved_at")),
                                    "content_sha256": item.get("content_sha256"),
                                    "hash_basis": item.get("hash_basis"),
                                    "capture_transport": item.get("capture_transport"),
                                    "body_chars": item.get("body_chars"), "body_lines": item.get("body_lines"),
                                    "body_complete": item.get("body_complete", False),
                                    "application_mapping_method": "title-specific C++ concept applied to an early protocol milestone; provisional" if applications else None},
            }],
        })
    freeze = dict(capture.get("freeze", {}))
    freeze["complete"] = bool(freeze.get("complete", freeze.get("freeze_complete", False)))
    freeze.setdefault("freeze_complete", freeze["complete"])
    freeze["coverage_complete"] = False
    return {"schema_version": 1, "source": "learncpp", "freeze": freeze,
            "stage_crosswalk": crosswalk(entries, "learncpp"), "entries": entries}


def crosswalk(entries: list[dict], source: str) -> list[dict]:
    result = []
    for stage in STAGE_IDS:
        ids = []
        for entry in entries:
            for objective in entry.get("objectives", []):
                if objective.get("teaching_stage") == stage or stage in objective.get("application_stages", []):
                    ids.append(objective["id"])
        result.append({"stage": stage, "source_ids": ids})
    return result


def concept_inventory(rip: dict, learncpp: dict) -> dict:
    stages = json.loads((OUT / "stages.json").read_text(encoding="utf-8"))
    exercises = {x["id"] for stage in stages for x in stage.get("exercises", [])}
    checks = {x.get("check_id") for stage in stages for x in stage.get("exercises", []) if x.get("check_id")}
    checks.update(x["name"] for cases in json.loads((OUT / "compile_checks.json").read_text(encoding="utf-8")).values()
                  for x in cases)
    reviews = {x["id"] for stage in stages for x in stage.get("reviews", [])}
    concepts: dict[str, dict] = {}
    objective_results: list[bool] = []
    reconciliation_results: list[bool] = []
    for data in (rip, learncpp):
        source_name = data["source"]
        for entry in data["entries"]:
            for objective in entry.get("objectives", []):
                evidence = objective.get("source_evidence", {})
                objective_id = objective.get("id")
                concept_id = objective.get("concept_id") or f"{source_name}::{objective_id}"
                row = concepts.setdefault(concept_id, {
                    "id": concept_id,
                    "label": objective.get("concept_label") or objective.get("description") or evidence.get("toc_title") or entry.get("title"),
                    "description": objective.get("description"),
                    "source_refs": [], "stages": [], "exercise_refs": [], "check_refs": [],
                    "review_refs": [], "duplicates": [], "version_qualifications": [], "corrections": [],
                    "reconciliation_groups": [], "related_concept_ids": [],
                    "body_reviewed": False, "authoring_state": "pending", "coverage_state": "pending",
                    "_objective_coverage": [],
                })
                source_ref = {"source": source_name, "objective_id": objective_id, "entry_id": entry.get("id")}
                if source_ref not in row["source_refs"]:
                    row["source_refs"].append(source_ref)
                reconciliation_group = objective.get("reconciliation_group_id") or (
                    concept_id if objective.get("reconciliation_state") == "shared" else None
                )
                if reconciliation_group and reconciliation_group not in row["reconciliation_groups"]:
                    row["reconciliation_groups"].append(reconciliation_group)
                for related_id in objective.get("related_concept_ids", []):
                    if related_id not in row["related_concept_ids"]:
                        row["related_concept_ids"].append(related_id)
                for exercise_id in objective.get("exercises", []):
                    ref = {"source": source_name, "objective_id": objective_id, "exercise_id": exercise_id}
                    if ref not in row["exercise_refs"]:
                        row["exercise_refs"].append(ref)
                for check_id in objective.get("checks", []):
                    ref = {"source": source_name, "objective_id": objective_id, "check_id": check_id}
                    if ref not in row["check_refs"]:
                        row["check_refs"].append(ref)
                for review_id in objective.get("review_evidence", []):
                    ref = {"source": source_name, "objective_id": objective_id, "review_id": review_id}
                    if ref not in row["review_refs"]:
                        row["review_refs"].append(ref)
                for duplicate in objective.get("duplicates", []):
                    ref = {"source": source_name, "objective_id": objective_id, "duplicate": duplicate}
                    if ref not in row["duplicates"]:
                        row["duplicates"].append(ref)
                if objective.get("version") and objective["version"] not in row["version_qualifications"]:
                    row["version_qualifications"].append(objective["version"])
                if objective.get("correction") and objective["correction"] not in row["corrections"]:
                    row["corrections"].append(objective["correction"])
                for stage in [objective.get("teaching_stage"), *objective.get("application_stages", [])]:
                    if stage and stage not in row["stages"]:
                        row["stages"].append(stage)
                body_review = evidence.get("body_review", {}) or objective.get("body_review", {})
                body_reviewed = body_review.get("state") == "body-reviewed" or bool(body_review.get("reviewed_at"))
                row["body_reviewed"] = row["body_reviewed"] or body_reviewed
                exercise_ok = bool(objective.get("exercises")) and set(objective["exercises"]).issubset(exercises)
                check_ok = bool(objective.get("checks")) and set(objective["checks"]).issubset(checks)
                review_ok = bool(objective.get("review_evidence")) and set(objective["review_evidence"]).issubset(reviews)
                substantive = bool(objective.get("description")) and len(objective["description"].strip()) >= 24
                covered = (objective.get("authoring_state") == "reviewed" and substantive and exercise_ok and
                           (check_ok or review_ok) and body_reviewed)
                objective_results.append(covered)
                reconciliation_results.append(objective.get("reconciliation_state") in ("shared", "unique"))
                row["_objective_coverage"].append({"covered": covered, "body_reviewed": body_reviewed})
    # Merge only concepts with the same stable authored concept_id. Similar
    # wording is not enough to assert equivalence across the two sources.
    for row in concepts.values():
        coverage_rows = row.pop("_objective_coverage")
        row["coverage_state"] = "covered" if coverage_rows and all(x["covered"] for x in coverage_rows) else "pending"
        row["authoring_state"] = "reviewed" if row["coverage_state"] == "covered" else "pending"
        row["body_reviewed"] = bool(coverage_rows) and all(x["body_reviewed"] for x in coverage_rows)
    reviewed = sum(row["coverage_state"] == "covered" for row in concepts.values())
    shared_source_groups = sum(len({ref["source"] for ref in row["source_refs"]}) > 1
                               for row in concepts.values())
    declared_duplicate_links = sum(len(row["duplicates"]) for row in concepts.values())
    evidence_complete = bool(objective_results) and all(objective_results)
    reconciliation_complete = bool(reconciliation_results) and all(reconciliation_results)
    shared_assignment_count = sum(
        1 for data in (rip, learncpp) for entry in data["entries"] for objective in entry.get("objectives", [])
        if objective.get("reconciliation_state") == "shared"
    )
    unique_assignment_count = sum(
        1 for data in (rip, learncpp) for entry in data["entries"] for objective in entry.get("objectives", [])
        if objective.get("reconciliation_state") == "unique"
    )
    return {
        "schema_version": 1,
        "source": "shared-concept-inventory",
        "status": "complete" if evidence_complete and reconciliation_complete else "incomplete",
        "objective_evidence_status": "complete" if evidence_complete else "incomplete",
        "cross_source_reconciliation_status": "complete" if reconciliation_complete else "incomplete",
        "reconciliation_complete": reconciliation_complete,
        "normalization": "Exact shared concept IDs and explicit unique decisions come from course_data/concept_reconciliation.json. Unreviewed objectives retain source-specific identities and pending reconciliation state; lexical similarity is never treated as proof of equivalence.",
        "coverage_rule": "Covered requires a substantive authored objective, a valid learner exercise, a valid review or executable check, a body-review record, and a reviewed authoring state.",
        "concept_count": len(concepts),
        "objective_record_count": len(objective_results),
        "covered_count": reviewed,
        "pending_count": len(concepts) - reviewed,
        "reconciled_objective_count": shared_assignment_count + unique_assignment_count,
        "shared_objective_count": shared_assignment_count,
        "unique_objective_count": unique_assignment_count,
        "reconciliation_pending_objective_count": len(reconciliation_results) - shared_assignment_count - unique_assignment_count,
        "cross_source_shared_concept_groups": shared_source_groups,
        "declared_duplicate_links": declared_duplicate_links,
        "reconciliation_note": "Every shared group has exact objective references from both sources and a reviewed semantic rationale. Unselected topics remain pending until classified shared or source-specific unique.",
        "concepts": sorted(concepts.values(), key=lambda x: x["id"]),
    }


def mark_coverage_status(data: dict) -> None:
    """Record evidence coverage separately from whether the source is frozen."""
    stages = json.loads((OUT / "stages.json").read_text(encoding="utf-8"))
    exercises = {x["id"] for stage in stages for x in stage.get("exercises", [])}
    check_ids = {x.get("check_id") for stage in stages for x in stage.get("exercises", []) if x.get("check_id")}
    check_ids.update(x["name"] for cases in json.loads((OUT / "compile_checks.json").read_text(encoding="utf-8")).values()
                     for x in cases)
    reviews = {x["id"] for stage in stages for x in stage.get("reviews", [])}
    objectives = [o for entry in data.get("entries", []) for o in entry.get("objectives", [])]
    def covered(o: dict) -> bool:
        return bool(o.get("description") and o.get("teaching_stage") in STAGE_IDS and
                    o.get("authoring_state") == "reviewed" and o.get("exercises") and
                    set(o["exercises"]).issubset(exercises) and
                    ((o.get("checks") and set(o["checks"]).issubset(check_ids)) or
                     (o.get("review_evidence") and set(o["review_evidence"]).issubset(reviews))))
    freeze = data.setdefault("freeze", {})
    complete = bool(objectives) and all(covered(o) for o in objectives)
    freeze["coverage_complete"] = complete
    freeze["authoring_state"] = "reviewed" if complete else "draft"
    if complete:
        limitation = (
            "LearnCpp hashes cover extracted numbered lesson text, not raw HTML."
            if data.get("source") == "learncpp" else
            "The PDF is a historical source; applicable-standard qualifications and corrections are recorded in authored objective evidence."
        )
        freeze["limitations"] = [limitation]
        if "limitation" in freeze:
            freeze["limitation"] = limitation


def apply_concept_reconciliation(rip: dict, learncpp: dict) -> dict:
    """Apply exact-ID semantic decisions from the authored reconciliation file."""
    path = OUT / "concept_reconciliation.json"
    if not path.exists():
        return {"families": 0, "assignments": 0, "pending": 0}
    reconciliation = json.loads(path.read_text(encoding="utf-8"))
    indexes = {}
    for source_data in (rip, learncpp):
        indexes[source_data["source"]] = {
            obj["id"]: obj for entry in source_data.get("entries", []) for obj in entry.get("objectives", [])
        }
    assigned: set[tuple[str, str]] = set()
    for family in reconciliation.get("families", []):
        rationale = family.get("rationale", "")
        if family.get("review_state") != "authored-reviewed" or len(rationale.strip()) < 60:
            raise ValueError(f"Reconciliation family lacks reviewed rationale: {family.get('concept_id')}")
        sides = (("learncpp", family.get("learncpp_objectives", [])),
                 ("riptutorial", family.get("riptutorial_objectives", [])))
        if not all(ids for _, ids in sides):
            raise ValueError(f"Shared concept must cite both sources: {family.get('concept_id')}")
        for source, ids in sides:
            for objective_id in ids:
                key = (source, objective_id)
                if key in assigned:
                    raise ValueError(f"Objective assigned to multiple reconciliation families: {key}")
                assigned.add(key)
                objective = indexes[source].get(objective_id)
                if objective is None:
                    raise ValueError(f"Unknown {source} objective in reconciliation: {objective_id}")
                objective.update({
                    "concept_id": family["concept_id"],
                    "concept_label": family["label"],
                    "reconciliation_state": "shared",
                    "reconciliation_rationale": rationale,
                    "reconciliation_record": "course_data/concept_reconciliation.json",
                })
    unique_decisions = reconciliation.get("unique_decisions", [])
    for decision in unique_decisions:
        source = decision.get("source")
        objective_ids = decision.get("source_objectives", [])
        rationale = decision.get("rationale", "")
        if source not in indexes or not objective_ids:
            raise ValueError(f"Unique reconciliation decision is incomplete: {decision.get('concept_id')}")
        if decision.get("review_state") != "authored-reviewed" or len(rationale.strip()) < 60:
            raise ValueError(f"Unique reconciliation decision lacks reviewed rationale: {decision.get('concept_id')}")
        for objective_id in objective_ids:
            key = (source, objective_id)
            if key in assigned:
                raise ValueError(f"Objective assigned to multiple reconciliation decisions: {key}")
            assigned.add(key)
            objective = indexes[source].get(objective_id)
            if objective is None:
                raise ValueError(f"Unknown {source} objective in unique reconciliation: {objective_id}")
            objective.update({
                "concept_id": f"{decision['concept_id']}::{objective_id}",
                "concept_label": objective.get("description") or decision["label"],
                "reconciliation_group_id": decision.get("decision_group_id", decision["concept_id"]),
                "related_concept_ids": decision.get("related_concept_ids", []),
                "reconciliation_state": "unique",
                "reconciliation_rationale": rationale,
                "reconciliation_record": "course_data/concept_reconciliation.json",
            })
    total = sum(len(x) for x in indexes.values())
    for index in indexes.values():
        for objective in index.values():
            objective.setdefault("reconciliation_state", "pending")
            objective.setdefault("reconciliation_record", "course_data/concept_reconciliation.json")
    return {"families": len(reconciliation.get("families", [])),
            "unique_decisions": len(unique_decisions),
            "shared_assignments": sum(len(f.get("learncpp_objectives", [])) + len(f.get("riptutorial_objectives", []))
                                       for f in reconciliation.get("families", [])),
            "unique_assignments": sum(len(d.get("source_objectives", [])) for d in unique_decisions),
            "assignments": len(assigned), "pending": total - len(assigned)}


def apply_authored_overlays(data: dict) -> dict:
    """Merge author-maintained objective records after generated metadata.

    Objective identity remains the stable source ID. Generated inventories can
    therefore be refreshed without discarding authored descriptions, checks,
    corrections, or review evidence.
    """
    source = data.get("source")
    stage_path = OUT / "stages.json"
    stage_rows = json.loads(stage_path.read_text(encoding="utf-8")) if stage_path.exists() else []
    review_ids = {review["id"] for stage in stage_rows for review in stage.get("reviews", [])}
    if not AUTHORED.exists():
        return data
    by_entry = {entry["id"]: entry for entry in data.get("entries", [])}
    for path in sorted(AUTHORED.glob(f"{source}-*.json")):
        overlay = json.loads(path.read_text(encoding="utf-8"))
        # The first RIP authoring tranche is grouped by reviewed chapter rather
        # than inventory entry. Convert its objective records to the same
        # stable-ID overlay form used by later authoring files.
        if source == "riptutorial" and overlay.get("completed_chapters"):
            for chapter in overlay["completed_chapters"]:
                entry = by_entry.get(chapter.get("chapter_id"))
                if entry is None:
                    continue
                generated = {obj["id"]: obj for obj in entry.get("objectives", [])}
                for authored in chapter.get("objectives", []):
                    target = generated.get(authored.get("source_id"))
                    if target is None:
                        continue
                    exercise_id = authored.get("exercise_id")
                    evidence_id = f"{exercise_id}.evidence" if exercise_id else None
                    target.update({
                        "description": authored.get("objective"),
                        "teaching_stage": authored.get("teaching_stage"),
                        "application_stages": authored.get("application_stages", []),
                        "exercises": [exercise_id] if exercise_id else [],
                        "checks": [],
                        "review_evidence": [evidence_id] if evidence_id in review_ids else [],
                        "authoring_state": "reviewed",
                        "teaching_explanation": authored.get("explanation"),
                        "required_review_evidence": authored.get("evidence"),
                        "teaching_evidence": "course_data/authored/riptutorial-001-030.json",
                        "source_evidence": {
                            **target.get("source_evidence", {}),
                            "body_review": {
                                "state": "body-reviewed",
                                "pdf_pages": chapter.get("pdf_pages", []),
                                "page_evidence_sha256": chapter.get("page_evidence", []),
                            },
                        },
                    })
        authored_entries = overlay.get("entries")
        if authored_entries is None:
            authored_entries = [{"id": overlay.get("entry_id"), "objectives": overlay.get("objectives", [])}]
        for authored_entry in authored_entries:
            entry = by_entry.get(authored_entry.get("id"))
            if entry is None:
                continue
            objectives = {obj["id"]: obj for obj in entry.get("objectives", [])}
            for authored in authored_entry.get("objectives", []):
                generated = objectives.get(authored.get("id"))
                if generated is not None:
                    generated.update(authored)
                elif authored.get("id"):
                    entry.setdefault("objectives", []).append(authored)
                    objectives[authored["id"]] = authored
    # Stage crosswalks are derived after the overlay so authored relocations
    # and application stages are represented accurately.
    data["stage_crosswalk"] = crosswalk(data.get("entries", []), source)
    return data


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if LEARNCPP_CAPTURE.exists() and LEARNCPP_HASHES.exists():
        snapshot = json.loads(LEARNCPP_CAPTURE.read_text(encoding="utf-8"))
        hashes = json.loads(LEARNCPP_HASHES.read_text(encoding="utf-8"))
        by_url = {row["url"]: row for row in hashes.get("entries", [])}
        basis = hashes["hash_basis"]
        for item in snapshot.get("entries", []):
            hash_row = by_url.get(item.get("url"), {})
            item.update(hash_row)
            item["retrieved_at"] = snapshot.get("freeze", {}).get("retrieved_at")
            item["hash_basis"] = hash_row.get("hash_basis") if item.get("content_sha256") else None
        snapshot["freeze"].update({
            "individual_page_fetch_count": hashes.get("page_fetch_count", 0),
            "complete_extracted_body_hashes": hashes.get("complete_body_hash_count", 0),
            "line_complete_extracted_body_hashes": hashes.get("line_complete_body_hash_count", 0),
            "partial_extracted_body_hashes": hashes.get("partial_body_hash_count", 0),
            "missing_body_hashes": hashes.get("missing_body_hash_count", 0),
            "complete": bool(hashes.get("freeze_complete", False)),
            "freeze_complete": bool(hashes.get("freeze_complete", False)),
            "lesson_content_hash_basis": "See each entry's hash_basis; complete hashes cover extracted numbered body text, not raw HTML.",
            "lesson_content_hashes": f"{hashes.get('complete_body_hash_count', 0)} complete-body hashes ({hashes.get('line_complete_body_hash_count', 0)} with full numbered-line coverage), {hashes.get('partial_body_hash_count', 0)} partial; {hashes.get('missing_body_hash_count', 0)} missing",
            "coverage_complete": False,
            "limitation": "The LearnCpp freeze is complete only when every captured TOC entry has a complete extracted-body hash. Hashes cover extracted text, not raw HTML; source objectives remain pending unless supported by authored evidence.",
        })
        canonical = json.dumps(snapshot.get("entries", []), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        snapshot["freeze"]["toc_representation_sha256"] = sha256(canonical)
        snapshot["freeze"]["toc_hash_basis"] = "SHA-256 of canonical UTF-8 JSON array of captured title/URL/retrieval/hash metadata records"
        LEARNCPP_CAPTURE.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rip = apply_authored_overlays(parse_rip())
    learncpp = apply_authored_overlays(parse_learncpp())
    reconciliation = apply_concept_reconciliation(rip, learncpp)
    mark_coverage_status(rip)
    mark_coverage_status(learncpp)
    for name, data in [("coverage-riptutorial.json", rip),
                       ("coverage-learncpp.json", learncpp)]:
        (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {len(data['entries'])} source entries; {sum(len(e['objectives']) for e in data['entries'])} objectives")
    concepts = concept_inventory(rip, learncpp)
    (OUT / "coverage-concepts.json").write_text(json.dumps(concepts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"coverage-concepts.json: {concepts['concept_count']} concepts from {concepts['objective_record_count']} source objectives; "
          f"{reconciliation['families']} shared families and {reconciliation['unique_decisions']} unique decisions; "
          f"{reconciliation['assignments']} reconciled, "
          f"{reconciliation['pending']} pending")


if __name__ == "__main__":
    main()
