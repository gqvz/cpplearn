"""Source objectives taught and exercised in the server project labs."""
from __future__ import annotations

import json
from pathlib import Path
import re

from .project_checks import PROJECT_ORDER

ROOT = Path(__file__).resolve().parents[1]

# Each lab has one milestone and owns objectives by their frozen teaching stage.
LABS_BY_MILESTONE = {
    "01": ("01", "02", "03"),
    "04": ("04", "05", "06", "06a", "06b"),
    "10": ("10", "16"),
    "07": ("07", "07a", "40", "40a", "41", "65"),
    "08": ("08", "14", "14a", "18"),
    "09": ("09", "13", "15", "15a", "17"),
    "11": ("11", "38"),
    "12": ("12",),
    "23": ("23", "42", "43", "43a", "46", "62"),
    "24": ("24", "39"),
    "25": ("25", "44"),
    "26": ("19", "20", "20a", "21", "22", "26"),
    "27": ("27", "36", "36a"), "28": ("28", "32b"),
    "29": ("29", "33", "35", "37", "45"),
    "30": ("30",), "31": ("31", "34", "59a"),
    "32": ("32", "32a"),
    "49": ("47", "48", "49", "50", "51", "52"),
    "54": ("53", "54", "63", "64"),
    "59": ("55", "56", "57", "59"),
    "60": ("58", "60", "61", "65a", "65b", "66"),
}
MILESTONE_BY_LAB = {lab: milestone for milestone, labs in LABS_BY_MILESTONE.items() for lab in labs}


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _inventories(root: Path) -> dict:
    return {source: _read(root / f"course_data/coverage-{source}.json")["entries"]
            for source in ("learncpp", "riptutorial")}


def _objectives(inventories):
    for source, entries in inventories.items():
        for entry in entries:
            for objective in entry["objectives"]:
                yield source, entry, objective


def _lab_meta(root: Path, stage: str) -> dict:
    relative = f"course_data/project_labs/{stage}.md"
    title = (root / relative).read_text(encoding="utf-8").splitlines()[0].removeprefix("# ").strip()
    return {"id": stage, "title": title, "path": relative, "milestone": MILESTONE_BY_LAB[stage]}


def _applications(objective, authored_exercises) -> list[str]:
    source_prompt = objective.get("practice") or objective.get("exercise")
    if source_prompt:
        return [source_prompt] if isinstance(source_prompt, str) else source_prompt
    prompts = []
    for identifier in objective.get("exercises", []):
        text = authored_exercises.get(identifier, "")
        if not text or "companion" in text.lower() or "compile case" in text.lower():
            continue
        main = re.split(r"\s+Required (?:original )?(?:investigation|work) in docs/", text, maxsplit=1)[0]
        if main.strip(". ") != objective["description"].strip(". "):
            prompts.append(main)
    return list(dict.fromkeys(prompts)) or [
        "Demonstrate the rule using the server component in this lab. Record the input or code variant "
        "and the test output, compiler diagnostic, or trace that shows the result."
    ]


def project_lab(root: Path, stage: str) -> dict:
    """Return the lab work and traceable, source-specific exercises it must cover."""
    lab = _lab_meta(root, stage)
    authored_exercises = {
        row["id"]: row.get("description", "")
        for item in _read(root / "course_data/stages.json") for row in item.get("exercises", [])
    }
    tasks = []
    for source, entry, objective in _objectives(_inventories(root)):
        if objective["teaching_stage"] != stage:
            continue
        location = objective.get("source_evidence", {})
        tasks.append({
            "id": objective["id"], "source": source,
            "concept_id": objective["concept_id"], "concept": objective["concept_label"],
            "title": location.get("toc_title") or entry["title"],
            "rule": objective["description"], "applications": _applications(objective, authored_exercises),
            "evidence": objective.get("reflection") or [],
            "qualification": objective.get("correction") or objective.get("version"),
            "url": entry.get("url") if source == "learncpp" else None,
            "pdf_page": location.get("pdf_page") or entry.get("pdf_page"),
        })
    return {**lab, "objectives": tasks}


def project_coverage(root: Path | None = None) -> dict:
    """Summarize project lab coverage against both frozen source inventories."""
    root = Path(root) if root is not None else ROOT
    labs = {stage: _lab_meta(root, stage) for stage in MILESTONE_BY_LAB}
    objective_rows = [objective for _, _, objective in _objectives(_inventories(root))]
    counts = dict.fromkeys(labs, 0)
    for row in objective_rows:
        if row["teaching_stage"] in counts:
            counts[row["teaching_stage"]] += 1
    for stage, lab in labs.items():
        lab["objective_count"] = counts[stage]
    covered = [row for row in objective_rows if row["teaching_stage"] in labs and
               row.get("description") and row.get("authoring_state") == "reviewed"]
    concepts = _read(root / "course_data/coverage-concepts.json")["concepts"]
    return {
        "labs_by_milestone": {stage: [labs[lab] for lab in LABS_BY_MILESTONE[stage]]
                              for stage in PROJECT_ORDER},
        "milestone_by_lab": MILESTONE_BY_LAB,
        "summary": {
            "lab_count": len(labs),
            "concept_count": len(concepts),
            "covered_count": len({row["concept_id"] for row in covered}
                                 & {row["id"] for row in concepts}),
            "source_objective_count": len(covered),
            "source_objective_total": len(objective_rows),
        },
    }
