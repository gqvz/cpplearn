// Application shell: routing, stage rail, run bar, results panel, palette, tools, theme.
import {
  $, $$, state, list, text, api, storage, actions, routeHref, normalizeTab, normalizedStages, moduleName, stageStatus, passedCount,
  fetchStageSources, flattenCases, historyRows, CATEGORY_LABELS, idNumber, modKey, runShortcut, prefersReducedMotion,
} from "./lib.js";
import {
  h, Icon, Button, Status, Badge, Callout, EmptyState, Skeleton, Segmented, Disclosure, Brand, Backdrop, Kbd, ProgressRing, toast, announce, copyText,
} from "./ui.js";
import { stageView, overviewView, documentsView, documentView, auditView, resetAudit } from "./views.js";

const view = () => $("#view");
let current = null;            // { kind, id, tab, el }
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
    if (current?.kind === "stage") current.el.update(current.tab);   // re-render diagrams in the new palette
    else if (current?.kind === "document") route(true);
  });
}

// ---- header ----------------------------------------------------------------
function renderHeaderProgress() {
  const total = state.stages.length, done = passedCount();
  const slot = $("#header-progress");
  slot.replaceChildren(ProgressRing(total ? done / total * 100 : 0, { size: 28, stroke: 4, ariaLabel: "Course progress" }),
    h("span", { class: "header-progress-text bs-num", id: "path-progress-count" }, `${done} of ${total} stages passed`));
}

// ---- stage rail ------------------------------------------------------------
function renderRail() {
  const filter = $("#stage-search").value.trim().toLowerCase();
  const nav = $("#stage-tree");
  const groups = new Map();
  for (const s of state.stages) {
    if (filter && !`${s.id} ${s.title || ""} ${list(s.concepts).join(" ")} ${moduleName(s)}`.toLowerCase().includes(filter)) continue;
    const m = moduleName(s);
    if (!groups.has(m)) groups.set(m, []);
    groups.get(m).push(s);
  }
  const all = new Map();
  for (const s of state.stages) { const m = moduleName(s); all.set(m, (all.get(m) || 0) + 1); }
  nav.replaceChildren(...(groups.size ? [...groups].map(([name, stages]) => {
    const done = state.stages.filter(s => moduleName(s) === name && stageStatus(s.id) === "passed").length;
    const open = stages.some(s => s.id === state.currentId) || !!filter;
    return h("section", { class: "bs-group", "aria-label": name },
      h("div", { class: "bs-group-head" }, h("span", null, name), h("span", { class: "bs-group-sum" }, `${done} of ${all.get(name)}`)),
      ...stages.map(s => {
        const st = stageStatus(s.id);
        const active = s.id === state.currentId;
        const key = st === "not-run" ? (active ? "progress" : "notrun") : st;
        return h("a", { class: `bs-stage${active ? " bs-stage-on" : ""}`, href: routeHref.stage(s.id, "learn"), "data-stage": s.id, "aria-current": active ? "page" : undefined },
          h("span", { class: "bs-stage-num" }, s.id), h("span", { class: "bs-stage-name" }, s.title || `Stage ${s.id}`), Status(key, { variant: "glyph", size: 16 }));
      }));
  }) : [h("p", { class: "muted pad" }, "No stages match this search.")]));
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
  if (parts[0] === "stage") { let id = parts[1]; try { id = decodeURIComponent(id || ""); } catch { /* keep */ } return { kind: "stage", id, tab: normalizeTab(parts[2] || "learn") }; }
  return { kind: "stage", id: null, tab: "learn" };
}
actions.navigate = (hash, replace = false) => {
  if (replace) { history.replaceState(null, "", hash); route(); } else location.hash = hash;
};

async function route(force = false) {
  const r = parseRoute();
  const token = ++navToken;
  closeRail(false);
  $("#audit-link")?.classList.toggle("is-active", r.kind === "audit");
  if (r.kind === "stage") {
    const id = state.stageById.has(r.id) ? r.id : state.stageById.has(storage.get("blocksmith:last-stage")) ? storage.get("blocksmith:last-stage") : state.stages[0]?.id;
    if (!id) return showFatal("No stages were returned by the course service.");
    if (!r.id || id !== r.id) { history.replaceState(null, "", routeHref.stage(id, r.tab)); }
    if (!force && current?.kind === "stage" && current.id === id && current.el?.update && current.el.isConnected && state.stage?.id === id) {
      current.tab = r.tab; current.el.update(r.tab); afterRender(); return;
    }
    await openStage(id, r.tab, token);
  } else if (r.kind === "overview") {
    state.currentId = null; setView({ kind: "overview", el: overviewView() }, "Overview"); renderRail();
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
  $("#main-content").scrollTop = 0;
  afterRender(true);
  next.el.afterAttach?.();
}
function afterRender(focus = false) {
  if (focus) $("#main-content").focus({ preventScroll: true });
  renderRunBar();
}
async function openStage(id, tab, token) {
  state.currentId = id; state.stage = null; state.sources = null;
  storage.set("blocksmith:last-stage", id);
  renderRail();
  view().replaceChildren(h("div", { class: "narrow" }, h("p", { class: "muted", role: "status" }, `Loading stage ${id}…`), Skeleton(6)));
  renderRunBar();
  try {
    const [detail, sources] = await Promise.all([api(`/api/stages/${encodeURIComponent(id)}`), fetchStageSources(id)]);
    if (token !== navToken) return;
    state.stage = detail.stage || detail;
    state.stage.readings = detail.readings || state.stage.readings || [];
    state.stage.contracts = detail.contracts || state.stage.contracts || {};
    state.sources = sources;
    const el = stageView(tab);
    current = { kind: "stage", id, tab, el };
    view().replaceChildren(el);
    document.title = `Stage ${id} · ${state.stage.title || "Blocksmith"}`;
    $("#main-content").scrollTop = 0;
    $("#main-content").focus({ preventScroll: true });
    renderRunBar(); renderResults();
  } catch (error) {
    if (token !== navToken) return;
    view().replaceChildren(h("div", { class: "narrow" }, Callout({ tone: "danger", title: `Could not load stage ${id}` }, error.message),
      h("div", { class: "mt" }, Button({ variant: "secondary", icon: "refresh", label: "Try again", onClick: () => route(true) }))));
  }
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
  if (action === "test") {
    payload.stage = opts.stage || state.currentId;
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
      await refreshStatus();
      announce(`${job.action === "test" ? `Stage ${job.stage} test` : job.action} ${String(job.status).replace("-", " ")}.`);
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
  const [progress, hist, stats] = await Promise.allSettled([api("/api/progress"), api("/api/history"), api("/api/stats")]);
  if (progress.status === "fulfilled") state.progress = progress.value;
  if (hist.status === "fulfilled") state.history = hist.value;
  if (stats.status === "fulfilled") state.stats = stats.value;
  renderHeaderProgress(); renderRail();
  if (current?.kind === "stage" && state.stage) { const t = current.tab; current.el.update?.(t); }
  if (current?.kind === "overview") setView({ kind: "overview", el: overviewView() }, "Overview");
}
actions.runTest = through => startJob("test", { stage: state.currentId, through });
actions.refreshStatus = refreshStatus;
actions.refreshStats = async () => {
  try { state.stats = await api("/api/stats"); if (current?.kind === "overview") setView({ kind: "overview", el: overviewView() }, "Overview"); } catch { /* optional */ }
};

// ---- run bar ---------------------------------------------------------------
function runState() {
  const job = state.lastJob;
  if (state.job) return "running";
  if (!job || job.stage !== state.currentId || job.action !== "test") return null;
  return ["passed", "failed", "unsupported", "cancelled"].includes(job.status) ? job.status : isTerminal(job) ? (Number(job.exit_code) === 0 ? "passed" : "failed") : null;
}
function summaryText() {
  const job = state.lastJob, rs = runState();
  if (rs === "running") return job?.action === "test" ? `Testing ${state.job?.through ? "through " : ""}stage ${state.job.stage}…` : "Running course tool…";
  if (!rs) return state.currentId ? "Not run in this session" : "Open a stage to test it";
  const cases = flattenCases(job.result);
  const bad = cases.filter(c => ["failed", "missing"].includes(c.status)).length;
  if (!cases.length) return job.exit_code != null ? `Exit code ${job.exit_code}` : "";
  return bad ? `${bad} of ${cases.length} cases failing` : `${cases.length} cases`;
}
function renderRunBar() {
  const bar = $("#runbar");
  const staged = current?.kind === "stage" && state.stage;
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
      Button({ variant: "primary", icon: "play", label: "Test this stage", kbd: runShortcut, disabled: busy || !staged, loading: busy && state.job.action === "test" && !state.job.through, attrs: { id: "run-stage" }, onClick: () => actions.runTest(false) }),
      Button({ variant: "secondary", label: "Test through stage", disabled: busy || !staged, attrs: { id: "run-through" }, onClick: () => actions.runTest(true) }),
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
  const hasBody = c.expected != null || c.actual != null || c.reason || c.note || c.message;
  const root = h("li", { class: "bs-result job-case", "data-open": String(open && hasBody) });
  const head = h("button", { class: "bs-result-head", type: "button", "aria-expanded": String(open && hasBody), disabled: !hasBody && undefined,
    onclick: () => { const n = root.dataset.open !== "true"; root.dataset.open = String(n); head.setAttribute("aria-expanded", String(n)); body.hidden = !n; } },
    Status(key, { variant: "glyph" }), h("span", { class: "bs-result-kind" }, ""), h("span", { class: "bs-result-name", title: c.name }, c.name),
    hasBody ? h("span", { class: "bs-result-chev" }, Icon("chevron-right", 14)) : null);
  const body = h("div", { class: "bs-result-body", hidden: !(open && hasBody) },
    c.expected != null ? h("div", { class: "bs-diff bs-diff-exp" }, h("span", { class: "bs-diff-label" }, "Expected"), String(typeof c.expected === "object" ? JSON.stringify(c.expected) : c.expected)) : null,
    c.actual != null ? h("div", { class: "bs-diff bs-diff-act" }, h("span", { class: "bs-diff-label" }, "Actual"), String(typeof c.actual === "object" ? JSON.stringify(c.actual) : c.actual)) : null,
    c.reason || c.note || c.message ? h("p", { class: "bs-result-note" }, c.reason || c.note || c.message) : null,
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
    const rows = state.currentId ? historyRows(state.currentId).slice().reverse() : historyRows().slice().reverse();
    panel.replaceChildren(rows.length ? h("ul", { class: "bs-results", "aria-label": "Recorded runs" }, rows.slice(0, 40).map(run => {
      const result = run.result || {};
      return h("li", { class: "bs-result history-row" }, h("div", { class: "history-line" }, Status(result.status || run.status),
        h("span", { class: "bs-result-name" }, `${run.stage ? `Stage ${run.stage} · ` : ""}${CATEGORY_LABELS[run.category || run.action] || run.category || run.action || "Run"}`)),
        h("p", { class: "muted small pad-x" }, run.time || run.created_at || ""));
    })) : EmptyState({ title: "No history yet", description: "Recorded runs appear here after you test a stage.", icon: "history" }));
    return;
  }
  const job = state.lastJob;
  if (!job) {
    panel.replaceChildren(EmptyState({ title: "No runs yet", description: "Results appear here after you test this stage.", icon: "list-checks" },
      state.currentId ? Button({ variant: "secondary", size: "sm", icon: "play", label: "Test this stage", onClick: () => actions.runTest(false) }) : null));
    return;
  }
  const done = isTerminal(job);
  const cases = flattenCases(job.result);
  const failed = cases.filter(c => ["failed", "missing"].includes(c.status)).length;
  const unsupported = cases.filter(c => c.status === "unsupported").length;
  const passedN = cases.filter(c => c.status === "passed").length;
  const label = job.action === "test" ? (job.through ? `Testing through stage ${job.stage}` : `Testing stage ${job.stage}`) : job.action === "doctor" ? "Environment doctor" : job.action === "audit" ? "Source audit" : "Course job";
  let callout;
  if (job.startError) callout = Callout({ tone: "danger", title: "The job did not run" }, job.startError);
  else if (!done) callout = Callout({ tone: "info", title: `${label}` }, `${String(job.status || "queued")}. You can keep reading while it runs.`);
  else if (job.status === "cancelled") callout = Callout({ tone: "warning", title: "Job cancelled" }, "Partial output is kept below. A cancelled run is never counted as a pass.");
  else if (job.status === "unsupported" || (unsupported && !failed)) callout = Callout({ tone: "info", title: "Unsupported on this toolchain" }, "The analysis exercise stays required and is not counted as a pass.");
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
  const stages = state.stages.map(s => ({ id: `s${s.id}`, group: "Stages", label: `${s.id} ${s.title || ""}`, hint: moduleName(s), status: stageStatus(s.id),
    keywords: `${list(s.concepts).join(" ")}`, go: () => actions.navigate(routeHref.stage(s.id, "learn")) }));
  const readings = state.readingsIndex.map((r, i) => ({ id: `r${i}`, group: "Readings", label: r.title || r.id || "Reading", hint: `Stage ${r.stage}`, keywords: `${r.source || ""}`,
    go: () => actions.navigate(routeHref.stage(r.stage, "read")) }));
  const acts = [
    { id: "a-test", group: "Actions", label: "Test this stage", icon: "play", go: () => actions.runTest(false), need: "stage" },
    { id: "a-through", group: "Actions", label: "Test through stage", icon: "play", go: () => actions.runTest(true), need: "stage" },
    { id: "a-doctor", group: "Actions", label: "Run environment doctor", icon: "wrench", go: () => startJob("doctor") },
    { id: "a-cpp23", group: "Actions", label: "Check C++23 support", icon: "wrench", go: () => startJob("doctor", { modernization: true }) },
    { id: "a-audit-job", group: "Actions", label: "Run source audit", icon: "wrench", go: () => startJob("audit") },
    { id: "a-overview", group: "Pages", label: "Course overview", icon: "layout-grid", go: () => actions.navigate(routeHref.overview()) },
    { id: "a-audit", group: "Pages", label: "Source coverage audit", icon: "bar-chart", go: () => actions.navigate(routeHref.audit()) },
    { id: "a-docs", group: "Pages", label: "Course documents", icon: "book", go: () => actions.navigate(routeHref.documents()) },
    { id: "a-theme", group: "Actions", label: "Toggle light or dark theme", icon: "sun", go: () => $("#theme-toggle").click() },
  ].filter(a => a.need !== "stage" || current?.kind === "stage");
  const all = [...(q ? [] : acts.slice(0, 0)), ...stages, ...acts, ...readings];
  return (q ? all.filter(i => `${i.label} ${i.hint || ""} ${i.keywords || ""}`.toLowerCase().includes(q)) : [...stages.slice(0, 8), ...acts]).slice(0, 40);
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
    const [course, progress, hist, stats] = await Promise.all([api("/api/course"), api("/api/progress").catch(() => null), api("/api/history").catch(() => null), api("/api/stats").catch(() => null)]);
    state.stats = stats;
    state.course = course; state.stages = normalizedStages(course); state.stageById = new Map(state.stages.map(s => [s.id, s]));
    state.progress = progress; state.history = hist; state.readingsIndex = list(course.reading_index || course.readings);
    $("#course-name").textContent = course.title || "C++ server course";
    renderHeaderProgress(); renderRail(); renderResults();
    await route(true);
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
      if (current?.kind === "stage" && state.stage && !state.job) { ev.preventDefault(); actions.runTest(false); }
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
