import json
import unittest

from blocksmith.project_checks import PROJECT_ORDER
from blocksmith.project_coverage import ROOT, project_coverage, project_lab


class ProjectCoverageTests(unittest.TestCase):
    def test_each_lab_is_an_authored_server_assignment(self):
        result = project_coverage(ROOT)
        stages = json.loads((ROOT / "course_data/stages.json").read_text())
        expected = {stage["id"] for stage in stages}
        links = result["milestone_by_lab"]

        self.assertEqual(set(result["labs_by_milestone"]), set(PROJECT_ORDER))
        self.assertEqual(set(links), expected)
        labs = [lab for group in result["labs_by_milestone"].values() for lab in group]
        self.assertEqual(len(labs), 80)
        self.assertEqual({lab["id"] for lab in labs}, expected)
        for lab in labs:
            brief = (ROOT / lab["path"]).read_text()
            self.assertGreater(len(brief.split()), 90, lab["id"])
            self.assertNotIn("blocksmith::solve", brief)
            self.assertEqual(lab["milestone"], links[lab["id"]])

    def test_summary_counts_verified_ledger_records_not_project_checks(self):
        result = project_coverage(ROOT)
        summary = result["summary"]
        concepts = json.loads((ROOT / "course_data/coverage-concepts.json").read_text())["concepts"]
        objectives = []
        for source in ("learncpp", "riptutorial"):
            inventory = json.loads((ROOT / f"course_data/coverage-{source}.json").read_text())
            objectives.extend(objective for entry in inventory["entries"]
                              for objective in entry.get("objectives", []))
        covered_objectives = [objective for objective in objectives
                              if objective.get("authoring_state") == "reviewed"
                              and objective.get("concept_id")
                              and objective.get("reconciliation_state") in {"shared", "unique"}]

        self.assertEqual(len(concepts), 640)
        self.assertEqual(sum(row["coverage_state"] == "covered" for row in concepts), 640)
        self.assertEqual(len(objectives), 2127)
        self.assertEqual(len(covered_objectives), 2127)
        self.assertEqual(summary["concept_count"], 640)
        self.assertEqual(summary["covered_count"], 640)
        self.assertEqual(summary["source_objective_count"], 2127)
        self.assertEqual(summary["source_objective_total"], 2127)

    def test_lab_tasks_match_exact_source_objectives_and_concepts(self):
        expected = {}
        for source in ("learncpp", "riptutorial"):
            inventory = json.loads((ROOT / f"course_data/coverage-{source}.json").read_text())
            for entry in inventory["entries"]:
                for objective in entry["objectives"]:
                    expected[(source, objective["id"])] = (objective["teaching_stage"], objective["concept_id"])
        actual = {}
        for stage in project_coverage(ROOT)["milestone_by_lab"]:
            for task in project_lab(ROOT, stage)["objectives"]:
                key = task["source"], task["id"]
                self.assertNotIn(key, actual)
                self.assertTrue(task["rule"].strip())
                self.assertTrue(task["applications"])
                self.assertTrue(all("companion lab" not in prompt.lower() for prompt in task["applications"]))
                actual[key] = (stage, task["concept_id"])
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
