// Screen builders: stage (five sections), overview, audit, documents, document reader.
import {
  state, list, text, api, actions, routeHref, TABS, normalizedStages, moduleName, progressRow, requiredCategories, stageStatus,
  categoryStatus, passedCount, staleCount, stageFiles, historyRows, CATEGORY_LABELS, AUTO_CATEGORIES, statusKey, flattenCases, idNumber,
} from "./lib.js";
import {
  h, add, Icon, Button, Status, Badge, Card, Disclosure, Callout, EmptyState, Skeleton, Tabs, Segmented, Field, Stat, DataTable,
  Progress, ProgressRing, toast, announce, copyText, ActivityBars, ToolsAside,
} from "./ui.js";
import { renderMarkdown, renderDiagrams } from "./content.js";

const TAB_META = [
  ["learn", "Learn", 1], ["read", "Read", 2], ["build", "Build", 3], ["check", "Check", 4], ["reflect", "Reflect", 5],
];

// ---- shared bits -----------------------------------------------------------
function pathChip(path) {
  return h("div", { class: "path-chip" },
    h("span", { class: "path-chip-text", title: path }, path),
    Button({ variant: "ghost", size: "sm", icon: "copy", iconOnly: true, ariaLabel: `Copy path ${path}`, onClick: () => copyText(path, "Path copied.") }));
}
function clionCommand(path) {
  const root = state.course?.project?.root;
  return `clion --line 1 ${root ? `${root}/${path}` : path}`;
}
function sectionHeading(title, intro) {
  return h("div", { class: "section-head" }, h("h2", { class: "section-title" }, title), intro && h("p", { class: "section-intro" }, intro));
}
function loadingBlock(label) {
  return h("div", { class: "loading-block", role: "status" }, h("p", { class: "muted" }, label), Skeleton(4));
}
function errorBlock(title, message, retry) {
  return h("div", { class: "narrow" }, Callout({ tone: "danger", title }, message), retry && h("div", { class: "mt" }, Button({ variant: "secondary", icon: "refresh", label: "Try again", onClick: retry })));
}

// ---- hints -----------------------------------------------------------------
const hintReveal = new Map();   // stage id -> number of revealed hints (session only)
export function hintLadder(stage) {
  const hints = list(stage?.hints).slice().sort((a, b) => (a.level || 0) - (b.level || 0));
  const kinds = ["Conceptual direction", "Structural suggestion", "Pseudocode"];
  if (!hints.length) return h("p", { class: "muted" }, "No hints were returned for this stage.");
  const wrap = h("div", { class: "hint-ladder" });
  const render = () => {
    const revealed = hintReveal.get(stage.id) || 0;
    wrap.replaceChildren(...hints.map((hint, i) => {
      const level = hint.level || i + 1;
      const content = typeof hint === "string" ? hint : hint.text || hint.hint || "";
      const title = hint.title || kinds[level - 1] || `Hint ${level}`;
      if (i < revealed) {
        return h("div", { class: "hint hint-open", "data-hint-level": level },
          h("div", { class: "hint-title" }, Badge(`Hint ${level} of ${hints.length}`, { tone: "accent", size: "sm" }), h("span", null, title)),
          h("p", { class: "hint-body", id: `hint-content-${level}` }, content));
      }
      if (i === revealed) {
        return h("div", { class: "hint" }, Button({ variant: "secondary", size: "sm", icon: "lightbulb", label: `Show hint ${level} of ${hints.length}`,
          attrs: { "data-reveal-hint": level }, onClick: () => { hintReveal.set(stage.id, revealed + 1); render(); api("/api/hints", { method: "POST", body: JSON.stringify({ stage: stage.id, level }) }).then(() => actions.refreshStats?.()).catch(() => {}); } }),
          h("p", { class: "hint-note muted" }, `${title}. Each level is more specific.`));
      }
      return h("div", { class: "hint hint-locked" }, Icon("lock", 14), h("span", null, `Hint ${level} of ${hints.length} unlocks after hint ${level - 1}`));
    }));
  };
  render();
  return wrap;
}

// ---- Learn -----------------------------------------------------------------
function statusMatrix(stageId) {
  const row = progressRow(stageId);
  const configured = list(state.course?.categories?.automated);
  const manual = list(state.course?.categories?.self_reported);
  const cats = [...new Set([...(configured.length ? configured : AUTO_CATEGORIES), ...manual.length ? manual : ["review", "client"]])];
  return h("ul", { class: "matrix", "aria-label": "Check status by category" }, cats.map(key => {
    const label = CATEGORY_LABELS[key] || key;
    const manualCat = key === "review" || key === "client";
    const raw = manualCat ? (row?.[key] ? (typeof row[key] === "string" ? row[key] : row[key].status) : "not-run") : categoryStatus(stageId, key);
    const view = manualCat ? (raw === "not-run" ? "notrun" : "self") : statusKey(raw);
    return h("li", { class: "matrix-row" }, h("span", null, label), Status(view, { size: "sm", label: manualCat && raw !== "not-run" ? "Self-reported" : undefined }));
  }));
}
function learnPanel(stage) {
  const article = h("article", { class: "lesson" });
  const body = renderMarkdown(stage.lesson_markdown || "No lesson text was returned.", state.currentId);
  body.classList.add("article-reading");
  body.querySelector("h1")?.remove();   // the stage title is already the page heading
  article.append(body, stageNav());
  queueMicrotask(() => renderDiagrams(article));
  const files = stageFiles(stage);
  const aside = ToolsAside({ label: "Stage tools", summary: "status, files and hints" },
    Card({ title: "Status", titleAs: "h2" }, statusMatrix(stage.id), freshnessNote(stage.id)),
    Card({ title: "Files", description: "Edit in CLion. The browser never edits C++." },
      h("div", { class: "stack" }, files.map(f => h("div", { class: "file-row" }, h("span", { class: "muted small" }, f.label), pathChip(f.path))),
        files.length ? Button({ variant: "secondary", icon: "terminal", label: "Copy CLion command", onClick: () => copyText(clionCommand(files[0].path), "CLion command copied.") }) : null)),
    Card({ title: "Hints", description: "Reveal one level at a time." }, hintLadder(stage)));
  return h("div", { class: "split" }, article, aside);
}
function freshnessNote(stageId) {
  const s = stageStatus(stageId);
  if (s === "stale") return h("div", { class: "mt" }, Callout({ tone: "warning", title: "This result is stale" }, "Source changed after the last run. Test this stage again to refresh it."));
  return null;
}
function stageNav() {
  const idx = state.stages.findIndex(s => s.id === state.currentId);
  const prev = state.stages[idx - 1], next = state.stages[idx + 1];
  return h("nav", { class: "stage-nav", "aria-label": "Neighbouring stages" },
    prev ? h("a", { class: "stage-nav-link", href: routeHref.stage(prev.id, "learn") }, h("span", { class: "muted small" }, "Previous"), h("span", null, `${prev.id} ${prev.title || ""}`)) : h("span"),
    next ? h("a", { class: "stage-nav-link stage-nav-next", href: routeHref.stage(next.id, "learn") }, h("span", { class: "muted small" }, "Next"), h("span", null, `${next.id} ${next.title || ""}`)) : null);
}

// ---- Read ------------------------------------------------------------------
function readingHref(r) {
  if (r.url) return r.url;
  if (r.path) return `/content/${String(r.path).split("/").map(encodeURIComponent).join("/")}`;
  const pages = list(r.pages || r.pdf_pages);
  const page = r.pdf_page || pages[0];
  if (String(r.source || "").toLowerCase().includes("rip") && page) return `/content/cplusplus.pdf#page=${encodeURIComponent(page)}`;
  return "";
}
function readPanel(stage) {
  const readings = list(stage.readings);
  if (!readings.length) return h("div", { class: "narrow" }, EmptyState({ title: "No readings for this stage", description: "Open the source audit to see the frozen inventory.", icon: "book" }));
  return h("div", { class: "narrow" },
    sectionHeading("Readings", "LearnCpp pages need an internet connection. The PDF opens at its cited page and works offline."),
    h("ul", { class: "card-list" }, readings.map(r => {
      const isRip = String(r.source || "").toLowerCase().includes("rip");
      const pages = list(r.pages || r.pdf_pages);
      const href = readingHref(r);
      const count = r.objective_count ?? r.objectives?.length;
      return h("li", { class: "reading-card" },
        h("div", { class: "reading-top" }, Badge(isRip ? "RIP Tutorial PDF" : "LearnCpp", { tone: isRip ? "info" : "accent", size: "sm" }),
          count ? h("span", { class: "muted small" }, `${count} objectives`) : null),
        h("h3", { class: "reading-title" }, href ? h("a", { href, target: "_blank", rel: "noopener noreferrer" }, r.title || "Untitled reading", " ", Icon("external-link", 14)) : r.title || "Untitled reading"),
        pages.length ? h("p", { class: "muted small" }, `PDF page${pages.length === 1 ? "" : "s"} ${pages.join(", ")}`) : null);
    })));
}

// ---- Build -----------------------------------------------------------------
function groupObjectives(objectives) {
  const groups = new Map();
  for (const o of objectives) {
    const url = String(o.location?.url || o.source_evidence?.url || o.url || o.id || "").replace(/#.*$/, "");
    const rip = String(o.source || "").toLowerCase().includes("rip");
    const chapter = o.location?.chapter || o.source_evidence?.chapter;
    const key = `${o.source}|${rip ? `chapter-${chapter || url}` : url || o.title}`;
    if (!groups.has(key)) groups.set(key, { source: rip ? "RIP Tutorial" : "LearnCpp", title: rip && chapter ? `Chapter ${chapter}: ${o.location?.title || o.title || "RIP Tutorial"}` : o.title || o.id || "Source lesson", items: [] });
    groups.get(key).items.push(o);
  }
  return [...groups.values()];
}
function objectiveItem(o, index) {
  const practice = list(o.practice).length ? list(o.practice) : o.exercise ? list(typeof o.exercise === "string" ? o.exercise : o.exercise.prompt || o.exercise.description) : [];
  const ids = [...list(o.exercises), ...list(o.checks)];
  const notes = [o.version, o.correction].filter(Boolean).map(x => typeof x === "string" ? x : JSON.stringify(x));
  const blob = `${o.title || ""} ${o.description || ""} ${practice.join(" ")} ${o.id || ""}`.toLowerCase();
  return h("li", { class: "objective source-task", "data-search-text": blob },
    h("p", { class: "objective-desc" }, o.description || `Source objective ${index + 1}`),
    practice.length ? h("div", { class: "practice" }, h("span", { class: "practice-label" }, Icon("terminal", 14), "Practice"),
      h("ul", null, practice.map(p => h("li", null, p)))) : null,
    ids.length ? h("div", { class: "id-row" }, ids.map(i => h("code", { class: "bs-inline-code" }, i))) : null,
    notes.length ? h("p", { class: "muted small" }, notes.join(" · ")) : null);
}
function buildPanel(stage) {
  const exercises = list(stage.exercises);
  const objectives = list(state.sources?.objectives);
  const groups = groupObjectives(objectives);
  const filter = Field({ label: "Filter exercises and objectives", id: "exercise-filter", placeholder: "Search practice prompts", icon: "search", type: "search" });
  const input = filter.querySelector("input");
  const emptyNote = h("p", { class: "muted", hidden: true }, "No exercises match this filter.");
  const sectionStage = h("section", { class: "build-section" }, sectionHeading("Stage work", `${exercises.length} tracked ${exercises.length === 1 ? "exercise" : "exercises"}. Check IDs link to the Check section.`),
    exercises.length ? h("ul", { class: "card-list" }, exercises.map((ex, i) => {
      const desc = ex.description || ex.prompt || ex.task || "Complete the stage exercise.";
      return h("li", { class: "exercise-card exercise-item", "data-search-text": `${ex.id || ""} ${desc}`.toLowerCase() },
        h("div", { class: "reading-top" }, Badge(ex.kind || "exercise", { size: "sm", tone: ex.kind === "review" ? "info" : "accent" }), ex.id && h("code", { class: "bs-inline-code" }, ex.id)),
        h("p", { class: "exercise-desc" }, desc));
    })) : EmptyState({ title: "No tracked exercises", description: "This stage has no separately tracked work.", icon: "list-checks" }));
  const groupsEl = groups.map((g, gi) => {
    const disc = Disclosure({ title: g.title, summary: `${g.items.length} objectives · ${g.source}`, open: groups.length <= 2 && gi === 0 },
      h("ul", { class: "objective-list" }, g.items.map(objectiveItem)));
    disc.classList.add("objective-group");
    return disc;
  });
  const sectionObj = h("section", { class: "build-section" }, sectionHeading("Practice by source lesson", `${objectives.length} source ${objectives.length === 1 ? "objective" : "objectives"} across ${groups.length} ${groups.length === 1 ? "lesson" : "lessons"}.`),
    groups.length ? h("div", { class: "disc-list" }, groupsEl) : EmptyState({ title: "No source objectives", description: "Retry this stage or open the source audit.", icon: "book" }));
  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    let any = false;
    for (const item of sectionStage.querySelectorAll("[data-search-text]")) { const hit = !q || item.dataset.searchText.includes(q); item.hidden = !hit; any ||= hit; }
    for (const grp of groupsEl) {
      const items = [...grp.querySelectorAll("[data-search-text]")];
      let n = 0;
      for (const item of items) { const hit = !q || item.dataset.searchText.includes(q); item.hidden = !hit; if (hit) n++; }
      grp.hidden = q && n === 0;
      if (q && n > 0) { grp.dataset.open = "true"; grp.querySelector(".bs-disc-body")?.removeAttribute("inert"); grp.querySelector(".bs-disc-head")?.setAttribute("aria-expanded", "true"); }
      any ||= n > 0;
    }
    emptyNote.hidden = any || !q;
  });
  return h("div", { class: "split" }, h("div", { class: "build-main" }, h("div", { class: "narrow-field" }, filter), emptyNote, sectionStage, sectionObj),
    ToolsAside({ label: "Build tools", summary: "files and hints" },
      Card({ title: "Edit in CLion", description: "Tests run here; code lives in your IDE." },
        h("div", { class: "stack" }, stageFiles(stage).map(f => pathChip(f.path)),
          Button({ variant: "primary", icon: "play", label: "Test this stage", onClick: () => actions.runTest(false) }))),
      Card({ title: "Hints" }, hintLadder(stage))));
}

// ---- Check -----------------------------------------------------------------
function contractCard(title, body, supported) {
  return h("div", { class: "contract" }, h("div", { class: "contract-head" }, h("h3", { class: "contract-title" }, title),
    supported === true ? Badge("Registered", { tone: "success", size: "sm" }) : supported === false ? Badge("Not registered", { size: "sm" }) : null), body);
}
function checkPanel(stage) {
  const c = stage.contracts || {};
  const compile = list(c.compile);
  const files = stageFiles(stage);
  const rows = historyRows(stage.id).slice().reverse();
  const bullets = v => Array.isArray(v) ? h("ul", { class: "bullets" }, v.map(x => h("li", null, x))) : v ? h("p", { class: "muted" }, String(v)) : null;
  return h("div", { class: "split" },
    h("div", { class: "build-main" },
      sectionHeading("Checks and contracts", "A result is current only while its inputs are unchanged. Unsupported means this toolchain cannot run the probe; the analysis task stays required."),
      contractCard("Companion lab", h("div", { class: "stack" }, h("p", { class: "muted" }, "Runs from CTest. Fixtures are separate from server protocol checks."), files.map(f => pathChip(f.path))), true),
      contractCard(`Compile investigations (${compile.length})`, compile.length ? h("ul", { class: "card-list" }, compile.map(item => h("li", { class: "exercise-card" },
        h("div", { class: "reading-top" }, h("strong", null, item.name || "Compile probe"), Badge(`${item.expect || "accept"}${item.standard ? ` · ${item.standard}` : ""}`, { size: "sm" })),
        h("p", { class: "muted" }, item.task || item.description || "Investigate the required language behavior."),
        item.file ? pathChip(`learner/investigations/${stage.id}/${item.file}`) : null))) : h("p", { class: "muted" }, "No standalone compile investigation is registered for this stage.")),
      contractCard("Offline server contract", bullets(c.offline?.contract || c.offline?.description) || h("p", { class: "muted" }, "No contract supplied."), c.offline?.supported),
      contractCard("Wire protocol contract", bullets(c.wire?.contract || c.wire?.description) || h("p", { class: "muted" }, "This stage has no registered wire check."), c.wire?.supported),
      sectionHeading("Validation history", "Past outcomes stay visible; current status is checked against the latest source fingerprint."),
      rows.length ? h("ul", { class: "card-list" }, rows.map(run => {
        const result = run.result || {};
        return h("li", { class: "exercise-card" },
          h("div", { class: "reading-top" }, h("strong", null, CATEGORY_LABELS[run.category || run.action] || run.category || run.action || "Run"), Status(result.status || run.status)),
          h("p", { class: "muted small" }, `${run.time || run.created_at || "Time unavailable"}${run.fingerprint ? ` · fingerprint ${String(run.fingerprint).slice(0, 12)}` : ""}`),
          run.evidence_path ? h("p", { class: "muted small" }, `Self-reported evidence: ${run.evidence_path}`) : null,
          Disclosure({ title: "Recorded result" }, h("pre", { class: "raw" }, JSON.stringify(result, null, 2))));
      })) : EmptyState({ title: "No runs yet", description: `Results appear here after you test stage ${stage.id}.`, icon: "history" },
        Button({ variant: "secondary", size: "sm", icon: "play", label: "Test this stage", onClick: () => actions.runTest(false) }))),
    ToolsAside({ label: "Check summary", summary: "status by category" }, Card({ title: "Status" }, statusMatrix(stage.id), freshnessNote(stage.id))));
}

// ---- Reflect ---------------------------------------------------------------
function evidenceForm(stageId, category, label, hint) {
  const idBase = `evidence-${category}`;
  const message = h("div", { class: "form-message", role: "status", "aria-live": "polite" });
  const text_ = Field({ label: `${label}: what did you investigate?`, id: `${idBase}-text`, name: "text", multiline: true, rows: 5, placeholder: hint, hint: "At least 40 characters. Saved as self-reported evidence." });
  const area = text_.querySelector("textarea");
  const foot = text_.querySelector(".bs-field-foot");
  const counter = h("span", { class: "bs-num" }, "0 / 40");
  foot.append(counter);
  area.addEventListener("input", () => { counter.textContent = `${area.value.trim().length} / 40`; });
  const path = Field({ label: "Local evidence file (optional)", id: `${idBase}-path`, name: "evidence_path", placeholder: `notes/stage-${stageId}.md`, icon: "folder" });
  const submit = Button({ variant: "secondary", icon: "pencil", label: `Record ${category === "client" ? "client report" : "review"}` });
  submit.type = "submit";
  const form = h("form", { class: "evidence-form", "data-category": category, novalidate: true }, text_, path, h("div", { class: "form-actions" }, submit), message);
  form.addEventListener("submit", async ev => {
    ev.preventDefault();
    const body = area.value.trim();
    if (body.replace(/\s/g, "").length < 40) { message.textContent = "Add at least 40 characters so the self-reported record has enough detail."; message.className = "form-message form-error"; area.focus(); return; }
    submit.disabled = true; message.className = "form-message"; message.textContent = "Recording self-reported evidence…";
    const payload = { stage: stageId, category, text: body };
    const p = path.querySelector("input").value.trim(); if (p) payload.evidence_path = p;
    try {
      await api("/api/evidence", { method: "POST", body: JSON.stringify(payload) });
      message.textContent = `Recorded as self-reported ${category} evidence. Automated checks are unchanged.`;
      toast("Evidence recorded as self-reported.");
      await actions.refreshStatus();
    } catch (error) { message.className = "form-message form-error"; message.textContent = `Could not record evidence: ${error.message}`; }
    finally { submit.disabled = false; }
  });
  return Card({ title: label, description: "Self-reported. It never marks an automated or real-client check as passed." }, form);
}
function reflectPanel(stage) {
  const reviews = [...list(stage.reviews), ...list(state.sources?.reviews)].map((r, i) => typeof r === "string" ? { id: `review-${i + 1}`, prompt: r } : r);
  const reflections = list(state.sources?.objectives).filter(o => list(o.reflection).length);
  const groups = groupObjectives(reflections);
  return h("div", { class: "split" },
    h("div", { class: "build-main" },
      sectionHeading("Required explanations", "Write each explanation in your own words, then record it below."),
      reviews.length ? h("ul", { class: "card-list" }, reviews.map(r => h("li", { class: "exercise-card review-prompt" },
        h("div", { class: "reading-top" }, Badge("Review", { tone: "info", size: "sm" }), r.id && h("code", { class: "bs-inline-code" }, r.id)),
        h("p", { class: "exercise-desc" }, r.prompt || r.description || "Explain how this stage applies in the server.")))) : EmptyState({ title: "No review prompts", description: "This stage has no required explanations.", icon: "pencil" }),
      groups.length ? h("div", null, sectionHeading("Reflection references", "Compare your explanation with these after you have written it."),
        h("div", { class: "disc-list" }, groups.map(g => Disclosure({ title: g.title, summary: `${g.items.length}` },
          h("ul", { class: "bullets" }, g.items.flatMap(o => list(o.reflection)).map(t => h("li", null, t))))))) : null),
    h("aside", { class: "side-stack", "aria-label": "Evidence" },
      evidenceForm(stage.id, "review", "Learner review", "What you checked, what surprised you, and the tradeoff you chose."),
      evidenceForm(stage.id, "client", "Real client report", "Which client and version you used, and what you observed.")));
}

// ---- Stage screen ----------------------------------------------------------
export function stageView(tab) {
  const stage = state.stage;
  const meta = state.stageById.get(stage.id) || {};
  const idx = state.stages.findIndex(s => s.id === stage.id);
  const concepts = list(stage.concepts || meta.concepts);
  const prereq = list(stage.prerequisites || meta.prerequisites);
  const objective = stage.objective || meta.objective;
  const st = stageStatus(stage.id);
  const sourceCount = list(state.sources?.objectives).length;
  const items = TAB_META.map(([value, label, num]) => ({ value, label, num,
    count: value === "read" ? list(stage.readings).length : value === "build" ? list(stage.exercises).length || sourceCount : undefined }));
  const panel = h("div", { class: "stage-panel", id: "stage-panel", role: "tabpanel", "aria-labelledby": `stage-tab-${tab}`, tabindex: "-1" });
  const render = t => {
    panel.setAttribute("aria-labelledby", `stage-tab-${t}`);
    panel.replaceChildren(({ learn: learnPanel, read: readPanel, build: buildPanel, check: checkPanel, reflect: reflectPanel })[t](stage));
  };
  const tabs = h("div", { class: "tabs-wrap" });
  const mountTabs = t => tabs.replaceChildren(Tabs({ items, value: t, label: "Stage sections", idPrefix: "stage-tab", onChange: v => actions.navigate(routeHref.stage(stage.id, v), true) }));
  mountTabs(tab); render(tab);
  const header = h("header", { class: "stage-head" },
    h("h1", { class: "stage-title", id: "stage-title" }, stage.title || meta.title || `Stage ${stage.id}`),
    objective ? h("p", { class: "stage-lede" }, objective) : concepts.length ? h("p", { class: "stage-lede" }, concepts.join(", ")) : null,
    h("div", { class: "badge-row" }, Status(st), Badge(`Stage ${idNumber(stage.id)} of ${state.stages.length}`), Badge(moduleName(meta)),
      prereq.length ? Badge(`After ${prereq.join(", ")}`, { icon: "arrow-right" }) : null));
  const root = h("div", { class: "stage-view" }, header, tabs, panel);
  root.update = t => { mountTabs(t); render(t); };
  return root;
}

function shortTime(value) {
  const d = value ? new Date(value) : null;
  return d && !Number.isNaN(d.getTime()) ? d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : String(value || "");
}

// ---- Overview --------------------------------------------------------------
export function overviewView() {
  const total = state.stages.length, passed = passedCount(), stale = staleCount();
  const failed = state.stages.filter(s => ["failed", "missing"].includes(stageStatus(s.id))).length;
  const notRun = state.stages.filter(s => stageStatus(s.id) === "not-run").length;
  const next = state.stages.find(s => stageStatus(s.id) !== "passed") || state.stages[0];
  const modules = new Map();
  for (const s of state.stages) { const m = moduleName(s); if (!modules.has(m)) modules.set(m, []); modules.get(m).push(s); }
  const st = state.stats;
  const runs = historyRows().slice(-8).reverse();
  const rows = runs.map(r => ({ stage: `${r.stage} ${state.stageById.get(String(r.stage))?.title || ""}`.trim(), result: (r.result || {}).status || r.status || "not-run",
    kind: CATEGORY_LABELS[r.category || r.action] || r.category || r.action || "Run", when: shortTime(r.time || r.created_at) }));
  return h("div", { class: "overview" },
    h("div", { class: "overview-head" },
      h("div", null, h("h1", { class: "stage-title" }, passed ? "Welcome back" : "Start the course"),
        h("p", { class: "stage-lede" }, `You have passed ${passed} of ${total} stages${next ? `. Next up: stage ${next.id}, ${next.title || ""}.` : "."}`)),
      h("div", { class: "head-actions" }, next ? Button({ variant: "primary", icon: "play", label: `Continue stage ${next.id}`, href: routeHref.stage(next.id, "learn") }) : null)),
    h("div", { class: "overview-grid" },
      Card({ title: "Course progress", description: "Stages with every required automated check passed", pad: "lg", className: "span-5" },
        h("div", { class: "ring-row" }, ProgressRing(total ? passed / total * 100 : 0, { size: 132, stroke: 10, showLabel: true, ariaLabel: "Course progress" }),
          h("div", { class: "stack bs-num" },
            h("div", { class: "count-row" }, Status("passed", { variant: "text" }), h("span", { class: "muted" }, `${passed} stages`)),
            h("div", { class: "count-row" }, Status("stale", { variant: "text" }), h("span", { class: "muted" }, `${stale} stages`)),
            h("div", { class: "count-row" }, Status("failed", { variant: "text" }), h("span", { class: "muted" }, `${failed} stages`)),
            h("div", { class: "count-row" }, Status("notrun", { variant: "text" }), h("span", { class: "muted" }, `${notRun} stages`))))),
      Card({ title: "Test runs", description: "Recorded runs per day, last 14 days", pad: "lg", className: "span-7" }, activityBlock(st)),
      Card({ pad: "lg", className: "span-3" }, Stat({ label: "Stale results", value: stale, context: "Edited since the last run", badge: stale ? "Retest" : "Current", badgeTone: stale ? "warning" : "success" })),
      Card({ pad: "lg", className: "span-3" }, passRateStat(st)),
      Card({ pad: "lg", className: "span-3" }, activeTimeStat(st)),
      Card({ pad: "lg", className: "span-3" }, hintsStat(st)),
      Card({ title: "Modules", description: "Stages passed in each module", pad: "lg", className: "span-5" },
        h("div", { class: "stack-lg" }, [...modules].map(([name, stages]) => {
          const done = stages.filter(s => stageStatus(s.id) === "passed").length;
          return Progress(stages.length ? done / stages.length * 100 : 0, { label: name, valueText: `${done} of ${stages.length}`, tone: done === stages.length && stages.length ? "success" : "accent" });
        }))),
      Card({ title: "Recent runs", description: "Last recorded checks", pad: "lg", className: "span-7" },
        rows.length ? DataTable({ caption: "Recent recorded runs", columns: [
          { key: "stage", label: "Stage", strong: true }, { key: "kind", label: "Check" }, { key: "result", label: "Result", type: "status" }, { key: "when", label: "When", align: "right" }], rows })
          : EmptyState({ title: "No runs yet", description: "Results appear here after you test a stage.", icon: "history" }))));
}

function activityBlock(st) {
  const days = list(st?.activity);
  if (!days.length || days.every(d => !d.runs)) return EmptyState({ title: "No runs in the last 14 days", description: "Activity appears after you test a stage.", icon: "bar-chart" });
  const total = days.reduce((n, d) => n + d.runs, 0);
  return h("div", { class: "actbars-wrap" }, ActivityBars({ values: days.map(d => d.runs), labels: days.map(d => d.date), activeIndex: days.length - 1, ariaLabel: `${total} runs in the last 14 days` }),
    h("p", { class: "muted small mt bs-num" }, `${total} runs, ${days[0].date} to ${days.at(-1).date}`));
}
function passRateStat(st) {
  const cats = Object.entries(st?.pass_rate || {}).filter(([, v]) => v.total > 0);
  if (!cats.length) return Stat({ label: "Pass rate", value: "—", context: "No recorded results yet" });
  const passed = cats.reduce((n, [, v]) => n + v.passed, 0), total = cats.reduce((n, [, v]) => n + v.total, 0);
  const pct = Math.round(passed / total * 100);
  return Stat({ label: "Pass rate", value: pct, unit: "%", context: `${passed} of ${total} recorded results · ${cats.map(([k, v]) => `${CATEGORY_LABELS[k] || k} ${Math.round(v.rate * 100)}%`).join(", ")}`,
    badge: pct >= 80 ? "Strong" : undefined, badgeTone: "success" });
}
function activeTimeStat(st) {
  const secs = Object.values(st?.active_seconds_by_stage || {}).filter(v => v > 0).sort((a, b) => a - b);
  if (!secs.length) return Stat({ label: "Median active time per stage", value: "—", context: "Active time appears after you test a stage" });
  const med = secs[Math.floor(secs.length / 2)];
  const mins = Math.max(1, Math.round(med / 60));
  return Stat({ label: "Median active time per stage", value: mins, unit: "min", context: `Across ${secs.length} stages. Active time excludes gaps over 30 minutes.` });
}
function hintsStat(st) {
  const total = st?.hints_total ?? 0;
  const byStage = Object.entries(st?.hints_by_stage || {}).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);
  if (!total) return Stat({ label: "Hints used", value: 0, context: "No hints revealed yet" });
  return Stat({ label: "Hints used", value: total, unit: `of ${state.stages.length * 3}`, context: byStage[0] ? `Most in stage ${byStage[0][0]} (${byStage[0][1]})` : "" });
}

// ---- Documents -------------------------------------------------------------
export function documentsView() {
  const docs = list(state.course?.documents);
  const filter = Field({ label: "Search documents", id: "document-filter", type: "search", icon: "search", placeholder: "Title or path" });
  const out = h("ul", { class: "card-list", id: "document-list" });
  const render = () => {
    const q = filter.querySelector("input").value.trim().toLowerCase();
    const hits = docs.filter(d => `${d.title || ""} ${d.path || ""} ${d.type || ""}`.toLowerCase().includes(q));
    out.replaceChildren(...(hits.length ? hits.map(d => {
      const path = String(d.path || "");
      const md = path.endsWith(".md");
      const href = md ? routeHref.document(path) : d.href || `/content/${path.split("/").map(encodeURIComponent).join("/")}`;
      return h("li", { class: "doc-row" }, h("a", { class: "doc-link", href, target: md ? undefined : "_blank", rel: md ? undefined : "noopener noreferrer" },
        h("span", { class: "doc-title" }, d.title || path, !md && Icon("external-link", 14)), h("span", { class: "muted small mono" }, path)));
    }) : [h("li", null, EmptyState({ title: "No documents match", description: "Try a shorter search.", icon: "file-code" }))]));
  };
  filter.querySelector("input").addEventListener("input", render);
  render();
  return h("div", { class: "narrow" }, h("h1", { class: "stage-title" }, "Course documents"),
    h("p", { class: "stage-lede" }, "Markdown opens in the reader. PDF and protocol files open in a new tab."), h("div", { class: "narrow-field" }, filter), out);
}

export async function documentView(path, anchor) {
  const root = h("div", { class: "doc-view" });
  if (!/^[a-zA-Z0-9._/-]+$/.test(path) || path.split("/").includes("..")) {
    root.append(errorBlock("Document path is not allowed", "Open course documents from a lesson link or the document list."));
    return root;
  }
  root.append(h("div", { class: "doc-toolbar" }, Button({ variant: "ghost", icon: "arrow-left", label: "Back", onClick: () => history.length > 1 ? history.back() : actions.navigate(routeHref.documents()) }),
    h("span", { class: "muted small mono" }, path)), h("article", { class: "doc-body", id: "document-body" }, loadingBlock(`Opening ${path}…`)));
  const body = $("#document-body", root);
  try {
    const markdown = await api(`/content/${path.split("/").map(encodeURIComponent).join("/")}`);
    if (typeof markdown !== "string") throw new Error("The document response was not text.");
    const rendered = renderMarkdown(markdown, path);
    body.replaceChildren(rendered);
    // Mermaid needs laid-out DOM: render once the caller has attached this view.
    root.afterAttach = async () => {
      await renderDiagrams(body);
      if (anchor) requestAnimationFrame(() => document.getElementById(anchor)?.scrollIntoView());
    };
  } catch (error) { body.replaceChildren(errorBlock("Could not open this document", error.message)); }
  return root;
}
const $ = (s, r = document) => r.querySelector(s);

// ---- Source audit ----------------------------------------------------------
const audit = { loaded: false, loading: false, error: null, rows: [], source: "learncpp", page: 0, perPage: 40, coverage: null, onChange: null };
async function loadCoverage() {
  const res = await Promise.allSettled([api("/api/coverage?source=learncpp"), api("/api/coverage?source=riptutorial")]);
  audit.coverage = {};
  if (res[0].status === "fulfilled") audit.coverage.learncpp = res[0].value;
  if (res[1].status === "fulfilled") audit.coverage.riptutorial = res[1].value;
}
async function loadAuditIndex() {
  if (audit.loaded || audit.loading) return;
  audit.loading = true; audit.error = null; audit.onChange?.();
  try {
    const rows = [];
    for (const source of ["learncpp", "riptutorial"]) {
      let offset = 0;
      for (;;) {
        const page = await api(`/api/sources?source=${source}&offset=${offset}&limit=200`);
        for (const row of list(page.objectives)) rows.push({ ...row, stage: row.teaching_stage || row.stage || list(row.application_stages)[0] || "" });
        if (page.next_offset == null) break;
        if (page.next_offset <= offset) throw new Error(`${source} source pagination did not advance.`);
        offset = page.next_offset;
      }
    }
    const unique = new Map();
    rows.forEach(r => unique.set(`${r.source}|${r.id}`, r));
    audit.rows = [...unique.values()].sort((a, b) => `${a.source}|${a.title}|${a.id}`.localeCompare(`${b.source}|${b.title}|${b.id}`));
    audit.loaded = true;
  } catch (error) { audit.error = error.message || "Could not load the source objective index."; }
  finally { audit.loading = false; audit.onChange?.(); }
}
export async function auditView(source = "learncpp") {
  audit.source = source; audit.page = 0;
  const root = h("div", { class: "audit-view" });
  const head = h("div", { class: "overview-head" }, h("div", null, h("h1", { class: "stage-title" }, "Source coverage audit"),
    h("p", { class: "stage-lede" }, "Frozen source records stay distinct even when related concepts are shared between lessons.")),
    h("div", { class: "head-actions" }, Button({ variant: "secondary", icon: "refresh", label: "Refresh audit", attrs: { id: "refresh-audit" }, onClick: async () => {
      audit.coverage = null; audit.loaded = false; audit.rows = []; await mount(); loadAuditIndex(); } })));
  const stats = h("div", { class: "overview-grid", id: "audit-stats" });
  const controls = h("div", { class: "audit-controls" });
  const state_ = h("p", { class: "muted", id: "audit-index-state", role: "status" });
  const results = h("ul", { class: "card-list", id: "audit-results" });
  const pager = h("div", { class: "pager" });
  root.append(head, stats, controls, state_, results, pager);
  const filterField = Field({ label: "Filter objectives", id: "audit-filter", type: "search", icon: "search", placeholder: "Title, ID, concept, practice" });
  const seg = () => Segmented({ label: "Source", value: audit.source, items: [{ value: "learncpp", label: "LearnCpp" }, { value: "riptutorial", label: "RIP Tutorial" }],
    onChange: v => { audit.source = v; audit.page = 0; history.replaceState(null, "", routeHref.audit(v)); controls.replaceChildren(seg(), filterField); renderRows(); } });
  function coverageStat(label, data) {
    if (!data || data.error) return Card({ pad: "lg", className: "span-4" }, Stat({ label, value: "—", context: "Status unavailable" }));
    const count = data.objectives ?? data.total_objectives ?? "—", mapped = data.evidence_mapped ?? data.mapped ?? "—";
    const tone = data.complete === true ? "success" : data.complete === false ? "warning" : "neutral";
    return Card({ pad: "lg", className: "span-4" }, Stat({ label: `${label} objectives`, value: count, context: `${mapped} with evidence mapped`,
      badge: data.complete === true ? "Evidence mapped" : data.complete === false ? "Needs review" : "Reported", badgeTone: tone }));
  }
  async function mount() {
    stats.replaceChildren(h("div", { class: "span-12" }, Skeleton(2)));
    if (!audit.coverage) await loadCoverage();
    stats.replaceChildren(coverageStat("LearnCpp", audit.coverage.learncpp), coverageStat("RIP Tutorial", audit.coverage.riptutorial));
    controls.replaceChildren(seg(), filterField);
    renderRows();
  }
  function renderRows() {
    if (audit.loading && !audit.rows.length) state_.textContent = `Loading the frozen source index…`;
    else if (audit.error) state_.textContent = `Source index could not be completed: ${audit.error}`;
    else if (audit.loaded) {
      const l = audit.rows.filter(r => r.source === "learncpp").length, rp = audit.rows.filter(r => r.source === "riptutorial").length;
      state_.textContent = `${audit.rows.length} unique source objectives indexed · ${l} LearnCpp · ${rp} RIP Tutorial`;
    } else state_.textContent = "The source objective index loads on this page.";
    if (!audit.loaded) { results.replaceChildren(h("li", null, audit.error ? errorBlock("Could not load objectives", audit.error, () => { audit.error = null; loadAuditIndex(); }) : Skeleton(5))); pager.replaceChildren(); return; }
    const q = filterField.querySelector("input").value.trim().toLowerCase();
    const want = audit.source === "riptutorial" ? "rip" : "learn";
    const filtered = audit.rows.filter(r => String(r.source || "").toLowerCase().includes(want) &&
      `${r.title || ""} ${r.id || ""} ${r.description || ""} ${r.concept_label || ""} ${list(r.practice).join(" ")}`.toLowerCase().includes(q));
    const pages = Math.max(1, Math.ceil(filtered.length / audit.perPage));
    audit.page = Math.min(audit.page, pages - 1);
    const start = audit.page * audit.perPage;
    const vis = filtered.slice(start, start + audit.perPage);
    results.replaceChildren(...(vis.length ? vis.map(r => {
      const stages = [...new Set([r.teaching_stage, ...list(r.application_stages)].filter(Boolean))];
      const loc = r.location || r.source_evidence || {};
      const link = loc.url && /^https?:\/\//i.test(loc.url) ? h("a", { href: loc.url, target: "_blank", rel: "noopener noreferrer" }, "Open original source") : loc.pdf_page ? h("a", { href: `/content/cplusplus.pdf#page=${encodeURIComponent(loc.pdf_page)}`, target: "_blank", rel: "noopener noreferrer" }, `PDF page ${loc.pdf_page}`) : null;
      const ev = r.source_evidence || {};
      const practice = list(r.practice)[0] || (typeof r.exercise === "string" ? r.exercise : "");
      return h("li", { class: "audit-result exercise-card" },
        h("h3", { class: "reading-title" }, r.title || r.id || "Source objective"),
        h("p", { class: "exercise-desc" }, r.description || ""),
        practice ? h("p", { class: "muted small" }, `Practice: ${practice}`) : null,
        h("div", { class: "badge-row" }, stages.map(s => h("a", { class: "bs-badge bs-badge-accent", href: routeHref.stage(s, "build") }, `Stage ${s}`)), link),
        ev.retrieved_at || ev.content_sha256 ? h("p", { class: "muted small mono wrap" }, [ev.retrieved_at && `Retrieved ${ev.retrieved_at}`, ev.content_sha256 && `SHA-256 ${ev.content_sha256}`].filter(Boolean).join(" · ")) : null);
    }) : [h("li", null, EmptyState({ title: "No objectives match", description: "Clear the filter to see every record.", icon: "search" }))]));
    pager.replaceChildren(h("span", { class: "muted bs-num", id: "audit-page-label" }, `${filtered.length ? start + 1 : 0}–${Math.min(start + audit.perPage, filtered.length)} of ${filtered.length}`),
      Button({ variant: "secondary", size: "sm", icon: "arrow-left", label: "Previous", disabled: audit.page <= 0, attrs: { id: "audit-previous" }, onClick: () => { audit.page--; renderRows(); } }),
      Button({ variant: "secondary", size: "sm", label: "Next", icon: "arrow-right", disabled: audit.page >= pages - 1, attrs: { id: "audit-next" }, onClick: () => { audit.page++; renderRows(); } }));
  }
  filterField.querySelector("input").addEventListener("input", () => { audit.page = 0; renderRows(); });
  audit.onChange = renderRows;
  await mount();
  loadAuditIndex();
  return root;
}
export function resetAudit() { audit.loaded = false; audit.rows = []; audit.coverage = null; }
