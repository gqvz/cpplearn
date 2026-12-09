// Application shell: routing, stage rail, run bar, results panel, palette, tools, theme.
import {
  $, $$, state, list, text, api, storage, actions, routeHref,
  flattenCases, modKey, runShortcut,
} from "./lib.js";
import {
  h, Icon, Button, Status, Callout, EmptyState, Skeleton, Segmented, Disclosure, ProgressRing, toast, announce,
} from "./ui.js";
import { documentsView, documentView, auditView, resetAudit } from "./views.js";
import { renderMarkdown, renderDiagrams } from "./content.js";
import { labContents, labList } from "./project_labs.js";

const view = () => $("#view");
const projectHref = id => id ? `#/project/${id}` : "#/project";
const labHref = (milestone, lab) => `${projectHref(milestone)}/lab/${lab}`;
const isTest = action => action === "project-test";
const projectStatus = id => state.projectCourse?.progress?.[id] || "not-run";
const canRun = () => current?.kind === "project";
let current = null;
let resultsView = "results";
let navToken = 0;

// ---- theme -----------------------------------------------------------------
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  document.body.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "light" ? "#f5f5f6" : "#08090a");
  const btn = $("#theme-toggle");
  if (btn) { btn.replaceChildren(Icon(theme === "light" ? "moon" : "sun", 16)); btn.setAttribute("aria-label", `Switch to ${theme === "light" ? "dark" : "light"} theme`); }
}
function initTheme() {
  const saved = storage.get("blocksmith:theme");
  applyTheme(saved === "light" || saved === "dark" ? saved : matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  $("#theme-toggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    storage.set("blocksmith:theme", next); applyTheme(next);
    if (["document", "project"].includes(current?.kind)) route();
  });
}

// ---- header ----------------------------------------------------------------
function renderHeaderProgress() {
  const milestones = list(state.projectCourse?.milestones);
  const total = milestones.length;
  const done = milestones.filter(row => projectStatus(row.id) === "passed").length;
  const slot = $("#header-progress");
  slot.replaceChildren(ProgressRing(total ? done / total * 100 : 0, { size: 28, stroke: 4, ariaLabel: "Course progress" }),
    h("span", { class: "header-progress-text bs-num", id: "path-progress-count" }, `${done} of ${total} server milestones passed`));
}

// ---- stage rail ------------------------------------------------------------
function renderRail() {
  const filter = $("#stage-search").value.trim().toLowerCase();
  const nav = $("#stage-tree");
  const groups = new Map();
  for (const [index, milestone] of list(state.projectCourse?.milestones).entries()) {
    if (filter && !`${index + 1} ${milestone.title} ${milestone.phase}`.toLowerCase().includes(filter)) continue;
    if (!groups.has(milestone.phase)) groups.set(milestone.phase, []);
    groups.get(milestone.phase).push({ ...milestone, index });
  }
  nav.replaceChildren(...[...groups].map(([phase, milestones]) => h("section", { class: "bs-group", "aria-label": phase },
    h("div", { class: "bs-group-head" }, phase),
    ...milestones.map(m => {
      const active = current?.kind === "project" && current.id === m.id;
      return h("a", { class: `bs-stage${active ? " bs-stage-on" : ""}`, href: projectHref(m.id),
        "data-milestone": m.id, "aria-current": active ? "page" : undefined },
        h("span", { class: "bs-stage-num" }, String(m.index + 1).padStart(2, "0")),
        h("span", { class: "bs-stage-name" }, m.title), Status(projectStatus(m.id), { variant: "glyph", size: 16 }));
    }))));
  if (!groups.size) nav.append(h("p", { class: "muted pad" }, "No milestones match this search."));
}

// ---- routing ---------------------------------------------------------------
function parseRoute() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  if (parts[0] === "document") {
    const tail = parts.slice(1).join("/");
    const [enc, query = ""] = tail.split("?", 2);
    let path = enc || "";
    try { path = decodeURIComponent(path); } catch { /* inert */ }
    return { kind: "document", path, anchor: new URLSearchParams(query).get("anchor") || "" };
  }
  if (parts[0] === "audit") return { kind: "audit", source: parts[1] === "riptutorial" ? "riptutorial" : "learncpp" };
  if (parts[0] === "documents") return { kind: "documents" };
  if (parts[0] === "overview") return { kind: "overview" };
  if (parts[0] === "project") return { kind: "project", id: parts[1], lab: parts[2] === "lab" ? parts[3] : null };
  if (parts[0] === "stage") return { kind: "legacy-stage", id: parts[1] };
  return { kind: "project" };
}
actions.navigate = (hash, replace = false) => {
  if (replace) { history.replaceState(null, "", hash); route(); } else location.hash = hash;
};

async function route() {
  const r = parseRoute();
  const token = ++navToken;
  closeRail(false);
  $("#audit-link")?.classList.toggle("is-active", r.kind === "audit");
  if (r.kind === "project") {
    await openProject(r.id, token, r.lab);
  } else if (r.kind === "overview") {
    history.replaceState(null, "", projectHref());
    await openProject(null, token);
  } else if (r.kind === "legacy-stage") {
    const milestone = state.projectCourse.milestone_by_lab[r.id];
    history.replaceState(null, "", milestone ? labHref(milestone, r.id) : projectHref());
    await openProject(milestone, token, r.id);
  } else if (r.kind === "documents") {
    setView({ kind: "documents", el: documentsView() }, "Course documents");
  } else if (r.kind === "document") {
    view().replaceChildren(h("div", { class: "narrow" }, Skeleton(5)));
    const el = await documentView(r.path, r.anchor);
    if (token !== navToken) return;
    setView({ kind: "document", el }, r.path.split("/").at(-1));
  } else if (r.kind === "audit") {
    view().replaceChildren(h("div", { class: "narrow" }, Skeleton(5)));
    const el = await auditView(r.source);
    if (token !== navToken) return;
    setView({ kind: "audit", el }, "Source audit");
  }
}
function setView(next, title) {
  current = next;
  view().replaceChildren(next.el);
  document.title = `${title} · Blocksmith`;
  renderHeaderProgress(); renderRail();
  $("#main-content").scrollTop = 0;
  afterRender(true);
  next.el.afterAttach?.();
}
async function openProject(id, token, labId) {
  const milestones = list(state.projectCourse?.milestones);
  const milestone = milestones.find(m => m.id === id);
  if (!id) {
    const reports = state.projectCourse?.lab_reports || {};
    const next = milestones.find(m => projectStatus(m.id) !== "passed" || m.labs.some(lab => !reports[lab.id]));
    const coverage = state.projectCourse?.coverage;
    const el = h("div", { class: "narrow" },
      h("h1", null, "Build your own Minecraft server"),
      h("p", null, "Implement a Minecraft Java 1.12.2 server in C++20. Start with a program that can validate its startup settings, then get a status ping from the client, join the world, and play with a second client."),
      h("p", null, "Edit the server in your own editor. Run each milestone’s local checks here. Test through a milestone to run it and all earlier checks against the same build."),
      next ? Button({ variant: "primary", icon: "play", label: `Open ${next.title}`, href: projectHref(next.id) }) :
        Button({ variant: "primary", label: "Review final acceptance", href: labHref("60", "66") }),
      h("h2", null, "Learn C++ in the server"),
      h("p", null, "Use each milestone’s labs to implement features, compare designs with real packet or world data, and check how the C++ rules affect your code."),
      coverage?.concept_count ? h("p", null, `${coverage.covered_count} of ${coverage.concept_count} concepts and ${coverage.source_objective_count} of ${coverage.source_objective_total} source objectives are included in the project labs.`) : null,
      h("p", null, `${Object.keys(reports).length} of ${coverage?.lab_count || 0} lab reports saved`),
      h("p", { class: "mt" }, h("a", { href: routeHref.document("README.md") }, "Local setup and requirements")));
    setView({ kind: "project-home", el }, "Build the server");
    return;
  }
  if (!milestone || (labId && !milestone.labs.some(lab => lab.id === labId))) {
    setView({ kind: "project-home", el: EmptyState({ title: "Milestone not found" }, h("a", { href: projectHref() }, "Open the server path")) }, "Milestone not found");
    return;
  }
  current = { kind: "loading" };
  view().replaceChildren(h("div", { class: "narrow" }, Skeleton(5)));
  renderRunBar();
  try {
    const lab = labId ? await api(`/api/project/labs/${labId}`) : null;
    const path = lab?.path || milestone.path;
    const markdown = await api(`/content/${path}`);
    if (token !== navToken) return;
    const index = milestones.indexOf(milestone);
    const previous = milestones[index - 1], next = milestones[index + 1];
    const content = renderMarkdown(markdown, path);
    const labIndex = lab ? milestone.labs.findIndex(row => row.id === lab.id) : -1;
    const followingLab = lab ? milestone.labs[labIndex + 1] : null;
    const el = h("div", { class: "narrow" }, content,
      lab ? labContents(lab, refreshStatus) : labList(milestone, labHref),
      lab ? h("nav", { class: "project-pager", "aria-label": "Project labs" },
        Button({ variant: "ghost", label: "Back to milestone", href: projectHref(id) }),
        followingLab ? Button({ variant: "secondary", label: followingLab.title, href: labHref(id, followingLab.id) }) : null) :
      h("nav", { class: "project-pager", "aria-label": "Server milestones" },
        previous ? Button({ variant: "ghost", label: previous.title, href: projectHref(previous.id) }) : null,
        next ? Button({ variant: "secondary", label: next.title, href: projectHref(next.id) }) :
          Button({ variant: "secondary", label: "Verify with two vanilla clients", href: labHref("60", "66") })));
    el.afterAttach = () => renderDiagrams(content);
    setView({ kind: "project", id, labId, el }, lab?.title || milestone.title);
    renderResults();
  } catch (error) {
    if (token !== navToken) return;
    setView({ kind: "project-home", el: Callout({ tone: "danger", title: "Could not load milestone" }, error.message) }, "Milestone unavailable");
  }
}
function afterRender(focus = false) {
  if (focus) $("#main-content").focus({ preventScroll: true });
  renderRunBar();
}
function showFatal(message) {
  view().replaceChildren(h("div", { class: "narrow" }, Callout({ tone: "danger", title: "The course service is not responding" }, message),
    h("div", { class: "mt" }, Button({ variant: "secondary", icon: "refresh", label: "Try again", onClick: () => init() }))));
}

// ---- rail / drawer plumbing -----------------------------------------------
function openRail() { document.body.classList.add("rail-open"); $("#menu-button").setAttribute("aria-expanded", "true"); requestAnimationFrame(() => requestAnimationFrame(() => $("#stage-search").focus())); }
function closeRail(restore) {
  if (!document.body.classList.contains("rail-open")) return;
  document.body.classList.remove("rail-open"); $("#menu-button").setAttribute("aria-expanded", "false");
  if (restore) $("#menu-button").focus();
}
function openResults() { document.body.classList.add("results-open"); $("#results-toggle")?.setAttribute("aria-expanded", "true"); $("#results-panel").focus?.(); }
function closeResults(restore) {
  document.body.classList.remove("results-open"); $("#results-toggle")?.setAttribute("aria-expanded", "false");
  if (restore) $("#results-toggle")?.focus();
}

// ---- jobs ------------------------------------------------------------------
const TERMINAL = ["passed", "failed", "unsupported", "cancelled", "complete", "completed", "finished", "done", "success", "succeeded"];
const isTerminal = job => TERMINAL.includes(String(job.status)) || job.exit_code != null;
let jobTimer = null;

async function startJob(action, opts = {}) {
  if (state.job) { toast("A course job is already running.", true); return; }
  const payload = { action };
  if (isTest(action)) {
    payload.stage = opts.stage;
    if (!payload.stage) return;
    payload.through = Boolean(opts.through);
    payload.build_dir = $("#build-dir")?.value || undefined;
  }
  if (opts.modernization) payload.modernization = true;
  state.job = { starting: true, action, stage: payload.stage, through: payload.through };
  state.lastJob = { status: "queued", action, stage: payload.stage, through: payload.through, stdout: "", stderr: "" };
  state.jobCaseVisible = 80; resultsView = "results";
  renderRunBar(); renderResults(); openResultsIfNarrow();
  announce(`Starting ${action}${payload.stage ? ` for stage ${payload.stage}` : ""}.`);
  try {
    const r = await api("/api/jobs", { method: "POST", body: JSON.stringify(payload) });
    const id = r.job_id || r.id;
    if (!id) throw new Error("The course service did not return a job ID.");
    state.job = { id, action, stage: payload.stage, through: payload.through };
    poll(id);
  } catch (error) {
    state.job = null;
    state.lastJob = { status: "failed", action, stage: payload.stage, startError: error.message };
    renderRunBar(); renderResults();
  }
}
function openResultsIfNarrow() { if (matchMedia("(max-width: 1279px)").matches) openResults(); }
async function poll(id) {
  try {
    const job = await api(`/api/jobs/${encodeURIComponent(id)}`);
    state.lastJob = job;
    const done = isTerminal(job);
    if (done) {
      state.job = null; clearTimeout(jobTimer); jobTimer = null;
      await refreshStatus().catch(error => toast(error.message, true));
      const label = isTest(job.action) ? "Server check" : job.action;
      announce(`${label} ${String(job.status).replace("-", " ")}.`);
    } else jobTimer = setTimeout(() => poll(id), 700);
    renderRunBar(); renderResults();
    if (done && job.action === "audit") resetAudit();
  } catch (error) {
    state.job = null;
    state.lastJob = { status: "failed", startError: `Could not read job status: ${error.message}` };
    renderRunBar(); renderResults();
  }
}
async function cancelJob() {
  const job = state.job;
  if (!job?.id) return;
  job.cancelling = true; renderRunBar();
  try { await api(`/api/jobs/${encodeURIComponent(job.id)}/cancel`, { method: "POST", body: JSON.stringify({}) }); toast("Cancellation requested."); announce("Cancelling the job."); poll(job.id); }
  catch (error) { job.cancelling = false; toast(`Could not cancel: ${error.message}`, true); renderRunBar(); }
}
async function refreshStatus() {
  state.projectCourse = await api("/api/project");
  renderHeaderProgress(); renderRail();
}
actions.runTest = through => {
  if (canRun()) return startJob("project-test", { stage: current.id, through });
};


// ---- run bar ---------------------------------------------------------------
function runState() {
  const job = state.lastJob;
  if (state.job) return "running";
  if (!job || job.stage !== current?.id || job.action !== "project-test") return null;
  return ["passed", "failed", "unsupported", "cancelled"].includes(job.status) ? job.status : isTerminal(job) ? (Number(job.exit_code) === 0 ? "passed" : "failed") : null;
}
function summaryText() {
  const job = state.lastJob, rs = runState();
  if (rs === "running") return isTest(job?.action) ? `Testing ${state.job?.through ? "through " : ""}milestone ${state.job.stage}…` : "Running course tool…";
  if (!rs) return canRun() ? "Not run in this session" : "Open a milestone to test it";
  const cases = flattenCases(job.result);
  const bad = cases.filter(c => ["failed", "missing"].includes(c.status)).length;
  if (!cases.length) return job.exit_code != null ? `Exit code ${job.exit_code}` : "";
  return bad ? `${bad} of ${cases.length} cases failing` : `${cases.length} cases`;
}
function renderRunBar() {
  const bar = $("#runbar");
  const staged = canRun();
  bar.hidden = !staged && !state.job;
  if (bar.hidden) return;
  const busy = Boolean(state.job);
  const rs = runState();
  const projectDirs = list(state.course?.project?.build_dirs);
  const sel = $("#build-dir");
  const saved = sel?.value || storage.get("blocksmith:build-dir");
  const select = h("select", { id: "build-dir", class: "bs-input build-select", "aria-label": "Build directory", disabled: busy,
    onchange: ev => storage.set("blocksmith:build-dir", ev.target.value) },
    (projectDirs.length ? projectDirs : [{ path: state.course?.project?.default_build_dir || "build", label: "build" }]).map(d =>
      h("option", { value: d.path, selected: d.path === (saved || state.course?.project?.default_build_dir) }, `${d.label || d.path}${d.exists === false ? " (new)" : ""}`)));
  bar.replaceChildren(
    h("div", { class: "bs-runbar-group" },
      Button({ variant: "primary", icon: "play", label: "Test through milestone", kbd: runShortcut, disabled: busy || !staged, loading: busy && isTest(state.job.action) && state.job.through, attrs: { id: "run-stage" }, onClick: () => actions.runTest(true) }),
      Button({ variant: "secondary", label: "Test this milestone only", disabled: busy || !staged, attrs: { id: "run-through" }, onClick: () => actions.runTest(false) }),
      busy && state.job.id ? Button({ variant: "danger", icon: "stop", label: state.job.cancelling ? "Cancelling…" : "Cancel running job", disabled: state.job.cancelling, attrs: { id: "cancel-job" }, onClick: cancelJob }) : null),
    h("div", { class: "bs-runbar-meta" }, h("label", { class: "build-label", for: "build-dir" }, "Build"), h("span", { class: "bs-input-wrap build-wrap" }, select)),
    h("span", { class: "bs-spacer" }),
    h("div", { class: "runbar-status", id: "job-status", role: "status" }, rs ? Status(rs === "running" ? "running" : rs) : null, h("span", { class: "runbar-summary" }, summaryText())),
    Button({ variant: "ghost", icon: "panel-left", label: "Results", attrs: { id: "results-toggle", "aria-expanded": String(document.body.classList.contains("results-open")), "aria-controls": "results-panel" },
      className: "results-toggle", onClick: () => document.body.classList.contains("results-open") ? closeResults(false) : openResults() }));
  bar.classList.toggle("is-failed", rs === "failed");
  if (sel && document.activeElement === sel) $("#build-dir")?.focus();
}

// ---- results panel ---------------------------------------------------------
function resultItem(c, i) {
  const key = c.status;
  const open = c.status === "failed" || c.status === "missing";
  const hasBody = Boolean(c.expected != null || c.actual != null || c.reason || c.note || c.message || c.stderr);
  const root = h("li", { class: "bs-result job-case", "data-open": String(open && hasBody) });
  const head = h("button", { class: "bs-result-head", type: "button", "aria-expanded": String(open && hasBody), disabled: !hasBody && undefined,
    onclick: () => { const n = root.dataset.open !== "true"; root.dataset.open = String(n); head.setAttribute("aria-expanded", String(n)); body.hidden = !n; } },
    Status(key, { variant: "glyph" }), h("span", { class: "bs-result-kind" }, ""), h("span", { class: "bs-result-name", title: c.name }, c.name),
    hasBody ? h("span", { class: "bs-result-chev" }, Icon("chevron-right", 14)) : null);
  const body = h("div", { class: "bs-result-body", hidden: !(open && hasBody) },
    c.expected != null ? h("div", { class: "bs-diff bs-diff-exp" }, h("span", { class: "bs-diff-label" }, "Expected"), String(typeof c.expected === "object" ? JSON.stringify(c.expected) : c.expected)) : null,
    c.actual != null ? h("div", { class: "bs-diff bs-diff-act" }, h("span", { class: "bs-diff-label" }, "Actual"), String(typeof c.actual === "object" ? JSON.stringify(c.actual) : c.actual)) : null,
    c.reason || c.note || c.message ? h("p", { class: "bs-result-note" }, c.reason || c.note || c.message) : null,
    c.stderr ? h("pre", { class: "raw" }, c.stderr) : null,
    Disclosure({ title: "Raw result" }, h("pre", { class: "raw" }, JSON.stringify(c, null, 2))));
  root.append(head, body);
  return root;
}
function renderResults() {
  const panel = $("#results-body");
  const seg = $("#results-seg");
  seg.replaceChildren(Segmented({ label: "Results view", value: resultsView, items: [{ value: "results", label: "Results" }, { value: "history", label: "History" }],
    onChange: v => { resultsView = v; renderResults(); } }));
  if (resultsView === "history") {
    const rows = list(state.projectCourse?.history).filter(run => !current?.id || run.stage === current.id).slice().reverse();
    panel.replaceChildren(rows.length ? h("ul", { class: "bs-results", "aria-label": "Recorded runs" }, rows.slice(0, 40).map(run => {
      const label = state.projectCourse.milestones.find(m => m.id === run.stage)?.title || run.stage;
      return h("li", { class: "bs-result history-row" }, h("div", { class: "history-line" }, Status(run.status),
        h("span", { class: "bs-result-name" }, `${label} · ${run.mode}`)),
        h("p", { class: "muted small pad-x" }, run.time || ""));
    })) : EmptyState({ title: "No history yet", description: "Recorded runs appear here after you test a milestone.", icon: "history" }));
    return;
  }
  const job = state.lastJob;
  if (!job) {
    panel.replaceChildren(EmptyState({ title: "No runs yet", description: "Results appear here after you test this stage.", icon: "list-checks" },
      canRun() ? Button({ variant: "secondary", size: "sm", icon: "play", label: "Test through milestone", onClick: () => actions.runTest(true) }) : null));
    return;
  }
  const done = isTerminal(job);
  const cases = flattenCases(job.result);
  const failed = cases.filter(c => ["failed", "missing"].includes(c.status)).length;
  const unsupported = cases.filter(c => c.status === "unsupported").length;
  const passedN = cases.filter(c => c.status === "passed").length;
  const label = isTest(job.action) ? `Testing ${job.through ? "through " : ""}milestone ${job.stage}` : job.action === "doctor" ? "Environment doctor" : job.action === "audit" ? "Source audit" : "Course job";
  let callout;
  if (job.startError) callout = Callout({ tone: "danger", title: "The job did not run" }, job.startError);
  else if (!done) callout = Callout({ tone: "info", title: `${label}` }, `${String(job.status || "queued")}. You can keep reading while it runs.`);
  else if (job.status === "cancelled") callout = Callout({ tone: "warning", title: "Job cancelled" }, "Partial output is kept below. A cancelled run is never counted as a pass.");
  else if (job.status === "unsupported" || (unsupported && !failed)) callout = Callout({ tone: "info", title: "Some checks could not run", }, job.action === "project-test" ? "See the case details for the missing environment capability." : "See the case details for the unsupported capability.");
  else if (failed || job.status === "failed" || Number(job.exit_code) > 0) callout = Callout({ tone: "danger", title: cases.length ? `${passedN} passed, ${failed} failed` : "The run failed" }, `${label} exited with code ${job.exit_code ?? "unknown"}. Fix the failing cases, then test again.`);
  else callout = Callout({ tone: "success", title: cases.length ? `${passedN} passed` : "Finished" }, `${label} exited with code ${job.exit_code ?? 0}.`);
  const visible = cases.slice(0, state.jobCaseVisible);
  const remaining = cases.length - visible.length;
  const stdout = job.stdout || "", stderr = job.stderr || "";
  const consoleText = [stdout, stderr ? `\n[stderr]\n${stderr}` : "", job.stdout_truncated || job.stderr_truncated ? "\n[Console preview truncated. Parsed results are shown above.]" : ""].filter(Boolean).join("");
  panel.replaceChildren(...[callout,
    cases.length ? h("ul", { class: "bs-results", "aria-label": "Case results" }, visible.map(resultItem)) : null,
    remaining > 0 ? Button({ variant: "secondary", label: `Show next ${Math.min(80, remaining)} of ${remaining} remaining cases`, className: "more-cases",
      onClick: () => { state.jobCaseVisible += 80; renderResults(); } }) : null,
    consoleText ? Disclosure({ title: "Console output", open: !cases.length }, h("pre", { class: "raw", id: "job-console" }, consoleText)) : null,
    done && !job.startError ? Button({ variant: "ghost", size: "sm", label: "Clear results", onClick: () => { state.lastJob = null; renderRunBar(); renderResults(); } }) : null].filter(Boolean));
}

// ---- palette ---------------------------------------------------------------
let paletteSel = 0;
function paletteItems(query) {
  const q = query.trim().toLowerCase();
  const milestones = list(state.projectCourse?.milestones).map(m => ({ id: `m${m.id}`, group: "Server milestones", label: m.title, hint: m.phase, status: projectStatus(m.id),
    go: () => actions.navigate(projectHref(m.id)) }));
  const stages = list(state.projectCourse?.milestones).flatMap(m => m.labs.map(lab => ({
    id: `l${lab.id}`, group: "Project labs", label: lab.title, hint: m.title,
    keywords: `${lab.id} ${list(state.stageById.get(lab.id)?.concepts).join(" ")}`, go: () => actions.navigate(labHref(m.id, lab.id)),
  })));
  const readings = state.readingsIndex.map((r, i) => ({ id: `r${i}`, group: "Readings", label: r.title || r.id || "Reading", hint: `Stage ${r.stage}`, keywords: `${r.source || ""}`,
    go: () => actions.navigate(labHref(state.projectCourse.milestone_by_lab[r.stage], r.stage)) }));
  const acts = [
    { id: "a-test", group: "Actions", label: "Test this milestone only", icon: "play", go: () => actions.runTest(false), need: "stage" },
    { id: "a-through", group: "Actions", label: "Test through milestone", icon: "play", go: () => actions.runTest(true), need: "stage" },
    { id: "a-doctor", group: "Actions", label: "Run environment doctor", icon: "wrench", go: () => startJob("doctor") },
    { id: "a-cpp23", group: "Actions", label: "Check C++23 support", icon: "wrench", go: () => startJob("doctor", { modernization: true }) },
    { id: "a-audit-job", group: "Actions", label: "Run source audit", icon: "wrench", go: () => startJob("audit") },
    { id: "a-overview", group: "Pages", label: "Server project", icon: "layout-grid", go: () => actions.navigate(projectHref()) },
    { id: "a-audit", group: "Pages", label: "Source coverage audit", icon: "bar-chart", go: () => actions.navigate(routeHref.audit()) },
    { id: "a-docs", group: "Pages", label: "Course documents", icon: "book", go: () => actions.navigate(routeHref.documents()) },
    { id: "a-theme", group: "Actions", label: "Toggle light or dark theme", icon: "sun", go: () => $("#theme-toggle").click() },
  ].filter(a => a.need !== "stage" || canRun());
  const all = [...milestones, ...stages, ...acts, ...readings];
  return (q ? all.filter(i => `${i.label} ${i.hint || ""} ${i.keywords || ""}`.toLowerCase().includes(q)) : [...milestones.slice(0, 8), ...acts]).slice(0, 40);
}
function renderPalette() {
  const input = $("#palette-input");
  const items = paletteItems(input.value);
  paletteSel = Math.min(paletteSel, Math.max(0, items.length - 1));
  const box = $("#palette-list");
  if (!items.length) { box.replaceChildren(h("div", { class: "bs-palette-empty" }, `No stages, readings or actions match “${input.value}”.`)); input.removeAttribute("aria-activedescendant"); return; }
  const frag = [];
  let group = null, index = 0;
  for (const it of items) {
    if (it.group !== group) { group = it.group; frag.push(h("div", { class: "bs-palette-title", role: "presentation" }, group)); }
    const i = index++;
    frag.push(h("button", { class: "bs-palette-item search-result", type: "button", role: "option", id: `palette-opt-${i}`, "aria-selected": String(i === paletteSel), "data-stage": it.id.startsWith("s") ? it.id.slice(1) : undefined,
      onclick: () => { closePalette(); it.go(); }, onmousemove: () => { if (paletteSel !== i) { paletteSel = i; renderPalette(); } } },
      it.status ? Status(it.status === "not-run" ? "notrun" : it.status, { variant: "glyph" }) : it.icon ? Icon(it.icon, 16) : Icon("file-code", 16),
      h("span", { class: "bs-palette-label" }, it.label), it.hint ? h("span", { class: "bs-palette-hint" }, it.hint) : null));
  }
  box.replaceChildren(...frag);
  input.setAttribute("aria-activedescendant", `palette-opt-${paletteSel}`);
  $(`#palette-opt-${paletteSel}`)?.scrollIntoView({ block: "nearest" });
}
function openPalette() {
  const dlg = $("#palette-dialog");
  if (dlg.open) return;
  $("#palette-input").value = ""; paletteSel = 0;
  dlg.returnFocus = document.activeElement;
  dlg.showModal(); renderPalette(); $("#palette-input").focus();
}
function closePalette() { const dlg = $("#palette-dialog"); if (dlg.open) dlg.close(); dlg.returnFocus?.focus?.(); }

// ---- tools menu ------------------------------------------------------------
function toggleTools(force) {
  const menu = $("#tools-menu"), btn = $("#tools-button");
  const open = force ?? menu.hidden;
  menu.hidden = !open; btn.setAttribute("aria-expanded", String(open));
  if (open) $("button, a", menu)?.focus();
}

// ---- init ------------------------------------------------------------------
async function init() {
  view().replaceChildren(h("div", { class: "narrow" }, h("p", { class: "muted", role: "status" }, "Connecting to the local course service…"), Skeleton(5)));
  try {
    const [course, projectCourse] = await Promise.all([api("/api/course"), api("/api/project")]);
    state.course = course;
    state.stageById = new Map(course.stages.map(stage => [stage.id, stage]));
    state.projectCourse = projectCourse;
    state.readingsIndex = list(course.reading_index || course.readings);
    $("#course-name").textContent = course.title || "C++ server course";
    renderHeaderProgress(); renderRail(); renderResults();
    await route();
  } catch (error) { showFatal(error.message); }
}

function bind() {
  initTheme();
  $("#stage-search").addEventListener("input", renderRail);
  $("#menu-button").addEventListener("click", () => document.body.classList.contains("rail-open") ? closeRail(true) : openRail());
  $("#scrim").addEventListener("click", () => { closeRail(true); closeResults(true); });
  $("#search-trigger").addEventListener("click", openPalette);
  $("#search-icon-button").addEventListener("click", openPalette);
  $("#palette-dialog").addEventListener("click", ev => { if (ev.target === ev.currentTarget) closePalette(); });
  $("#palette-dialog").addEventListener("cancel", () => { $("#palette-dialog").returnFocus?.focus?.(); });
  $("#palette-input").addEventListener("input", () => { paletteSel = 0; renderPalette(); });
  $("#palette-input").addEventListener("keydown", ev => {
    const n = $$(".bs-palette-item", $("#palette-list")).length;
    if (ev.key === "ArrowDown" && n) { ev.preventDefault(); paletteSel = (paletteSel + 1) % n; renderPalette(); }
    else if (ev.key === "ArrowUp" && n) { ev.preventDefault(); paletteSel = (paletteSel - 1 + n) % n; renderPalette(); }
    else if (ev.key === "Enter" && n) { ev.preventDefault(); $(`#palette-opt-${paletteSel}`)?.click(); }
  });
  $("#tools-button").addEventListener("click", () => toggleTools());
  $("#tools-menu").addEventListener("click", ev => {
    const b = ev.target.closest("[data-tool]"); if (!b) return;
    toggleTools(false);
    ({ doctor: () => startJob("doctor"), cpp23: () => startJob("doctor", { modernization: true }), audit: () => startJob("audit"),
      refresh: async () => { await init(); toast("Course data refreshed."); } })[b.dataset.tool]?.();
  });
  $("#results-close").addEventListener("click", () => closeResults(true));
  document.addEventListener("click", ev => { if (!$("#tools-menu").hidden && !ev.target.closest("#tools-menu, #tools-button")) toggleTools(false); });
  document.addEventListener("keydown", ev => {
    const t = ev.target;
    const typing = t instanceof HTMLElement && (t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName));
    if (ev.key === "/" && !typing && !$("#palette-dialog").open) { ev.preventDefault(); openPalette(); }
    else if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "k") { ev.preventDefault(); $("#palette-dialog").open ? closePalette() : openPalette(); }
    else if ((ev.metaKey || ev.ctrlKey) && ev.key === "Enter" && !(t instanceof HTMLElement && t.tagName === "TEXTAREA")) {
      if (canRun() && !state.job) { ev.preventDefault(); actions.runTest(true); }
    }
    else if (ev.key === "Escape") {
      if (!$("#tools-menu").hidden) { toggleTools(false); $("#tools-button").focus(); }
      else if (document.body.classList.contains("rail-open")) closeRail(true);
      else if (document.body.classList.contains("results-open")) closeResults(true);
    }
  });
  window.addEventListener("hashchange", () => route());
  $$(".kbd-mod").forEach(k => { k.textContent = modKey; });
}

bind();
init();
