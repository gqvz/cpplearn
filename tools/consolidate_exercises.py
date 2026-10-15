#!/usr/bin/env python3
"""One-time migration: source-objective exercises become optional prompts, not tracked tasks.

Before: every LearnCpp/RIP objective produced a required exercise and a required review
(~1,900 tracked items across 80 stages). After: a stage tracks only what it owns (server task,
companion lab, compiler investigations, stage review, client run). The authored prompt text
moves onto the source objective as `practice` / `reflection`, so nothing authored is lost.
Idempotent.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(rel):
    return json.loads((ROOT / rel).read_text())


def save(rel, data):
    (ROOT / rel).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main():
    stages = load("course_data/stages.json")
    derived = re.compile(r"^\d+[ab]?\.(lc[0-9A-Za-z]*_|rip\d)")
    ex_text, rev_text, owned = {}, {}, set()
    for stage in stages:
        prefix = stage["id"] + "."
        for ex in stage["exercises"]:
            ex_text.setdefault(ex["id"], ex.get("description", ""))
            if ex["id"].startswith(prefix) and not derived.match(ex["id"]):
                owned.add(ex["id"])
        for rv in stage.get("reviews", []):
            rev_text.setdefault(rv["id"], rv.get("prompt", ""))
    owned_reviews = {r for r in rev_text if r in owned or r.rsplit(".evidence", 1)[0] in owned}
    moved = 0
    for src in ("learncpp", "riptutorial"):
        path = f"course_data/coverage-{src}.json"
        data = load(path)
        for entry in data["entries"]:
            for obj in entry.get("objectives", []):
                practice = [ex_text[e] for e in obj.get("exercises", []) if e not in owned and ex_text.get(e)]
                reflect = [rev_text[r] for r in obj.get("review_evidence", [])
                           if r not in owned_reviews and rev_text.get(r)]
                for key, items in (("practice", practice), ("reflection", reflect)):
                    for text in items:
                        if text not in obj.setdefault(key, []):
                            obj[key].append(text)
                    if key in obj and not obj[key]:
                        del obj[key]
                obj["exercises"] = [e for e in obj.get("exercises", []) if e in owned]
                obj["review_evidence"] = [r for r in obj.get("review_evidence", []) if r in owned_reviews]
                moved += bool(practice or reflect)
        save(path, data)
    dropped_ex = dropped_rev = 0
    for stage in stages:
        keep = [e for e in stage["exercises"] if e["id"] in owned]
        dropped_ex += len(stage["exercises"]) - len(keep)
        stage["exercises"] = keep
        keep_r = [r for r in stage.get("reviews", []) if r["id"] in owned_reviews]
        dropped_rev += len(stage.get("reviews", [])) - len(keep_r)
        stage["reviews"] = keep_r
    save("course_data/stages.json", stages)
    print(f"objectives with moved prompts: {moved}; dropped {dropped_ex} exercises, {dropped_rev} reviews")
    print("remaining exercises:", sum(len(s["exercises"]) for s in stages),
          "reviews:", sum(len(s["reviews"]) for s in stages))


if __name__ == "__main__":
    main()
