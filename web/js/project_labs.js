import { api, list, state } from "./lib.js";
import { Button, Disclosure, Field, Status, h } from "./ui.js";

function sourceLink(task) {
  if (task.source === "learncpp") {
    return h("a", { href: task.url, target: "_blank", rel: "noopener noreferrer" }, "LearnCpp");
  }
  return task.pdf_page
    ? h("a", { href: `/content/cplusplus.pdf#page=${task.pdf_page}`, target: "_blank", rel: "noopener noreferrer" }, "RIP Tutorial")
    : h("span", null, "RIP Tutorial");
}

function renderTasks(objectives) {
  if (!objectives.length) return null;
  const concepts = new Map();
  for (const [index, task] of objectives.entries()) {
    if (!concepts.has(task.concept_id)) concepts.set(task.concept_id, []);
    concepts.get(task.concept_id).push({ ...task, number: index + 1 });
  }
  return h("section", { class: "project-lab-tasks" },
    h("h2", null, "What to demonstrate"),
    h("p", null, "Use your server implementation or an isolated variant that uses the same inputs. For each rule, record where it applies and show the result. One test, trace, or compiler experiment can cover several rules."),
    ...[...concepts.values()].map(tasks => Disclosure({
      title: tasks[0].concept,
      summary: `${tasks.length} ${tasks.length === 1 ? "objective" : "objectives"}`,
    }, h("ol", { class: "objective-list" }, ...tasks.map(task => h("li", { class: "objective", value: task.number },
      h("p", null, task.rule),
      ...list(task.applications).map(prompt => h("p", { class: "small" }, prompt)),
      ...list(task.evidence).map(observation => h("p", { class: "small" }, observation)),
      h("p", { class: "muted small" }, task.title, " · ", sourceLink(task)),
      task.qualification ? h("p", { class: "muted small" }, task.qualification) : null))))));
}

export function labReportForm(lab, refresh) {
  const saved = state.projectCourse?.lab_reports?.[lab.id];
  const info = h("p", { class: "muted", role: "status" },
    saved ? "Evidence saved as a learner report." : "Record the change or experiment, the command or inputs, and what you observed.");
  const evidence = Field({ label: "Implementation and evidence", id: "lab-report",
    multiline: true, required: true, minLength: 40, maxLength: 100000, rows: 6 });
  const button = Button({ variant: "secondary", label: "Save lab evidence" });
  button.type = "submit";
  const form = h("form", { class: "project-lab-report", onsubmit: async event => {
    event.preventDefault();
    button.disabled = true;
    try {
      await api("/api/evidence", { method: "POST", body: JSON.stringify({
        stage: lab.id, category: "project-lab", text: evidence.querySelector("textarea").value,
      }) });
      info.textContent = "Evidence saved as a learner report.";
      await refresh();
    } catch (error) {
      info.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  } }, h("h2", null, "Record your evidence"), info, evidence, button);
  return form;
}

export function labContents(lab, refresh) {
  return [renderTasks(lab.objectives), labReportForm(lab, refresh)];
}

export function labList(milestone, labHref) {
  const reports = state.projectCourse?.lab_reports || {};
  return h("section", { class: "project-lab-list" },
    h("h2", null, "Build and verify"),
    h("p", null, "Work through these labs as you implement the milestone. Use the server checks to verify behavior and record an observation or experiment in each lab."),
    h("ul", { class: "card-list" }, ...milestone.labs.map(lab => h("li", { class: "exercise-card" },
      h("a", { href: labHref(milestone.id, lab.id) }, lab.title),
      reports[lab.id] ? Status("self-reported", { label: "Report saved", size: "sm" }) : null))));
}
