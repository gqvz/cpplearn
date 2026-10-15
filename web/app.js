(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const state = {
    course: null, stages: [], stageById: new Map(), currentId: null, currentStage: null, currentDoc: null,
    sourceData: null, progress: null, history: null, readingsIndex: [], tab: "lesson",
    searchItems: [], selectedSearch: 0, activeJob: null, jobTimer: null, jobCaseVisible: 80,
    sourceAudit: { loaded: false, loading: false, error: null, rows: [], source: "learncpp", page: 0, perPage: 40 },
    auditCoverage: null, mobileMenuOpen: false, lastFocusedSearch: null, mermaidReady: null,
  };

  const TABS = [
    ["lesson", "Lesson"], ["readings", "Readings"], ["exercises", "Exercises"],
    ["hints", "Hints"], ["checks", "Checks"], ["history", "History"],
  ];
  const AUTO_CATEGORIES = ["lab", "compile", "unit", "wire"];
  const CATEGORY_LABELS = { lab: "Companion lab", compile: "Compile probes", unit: "Unit / offline", wire: "Wire checks", review: "Learner review", client: "Real client" };
  const FALLBACK_MODULES = [
    [1, 6, "Foundations"], [7, 12, "First networking milestone"], [13, 18, "Ownership and interfaces"],
    [19, 26, "Login and terrain"], [27, 32, "Playable multiplayer"], [33, 38, "Runtime abstraction"],
    [39, 46, "Generic programming"], [47, 54, "Concurrency"], [55, 60, "Performance and resilience"],
    [61, 66, "Coverage completion"],
  ];

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  }
  function text(value, fallback = "") { return value == null || value === "" ? fallback : String(value); }
  function list(value) { return Array.isArray(value) ? value : value == null ? [] : [value]; }
  function idNumber(id) { return Number.parseInt(String(id).match(/^\d+/)?.[0] || "0", 10); }
  function statusName(value) {
    const normalized = typeof value === "string" ? value : value?.status;
    return normalized || "not-run";
  }
  function statusLabel(value) {
    const s = statusName(value);
    return ({ "not-run": "Not run", stale: "Stale", passed: "Passed", failed: "Failed", missing: "Missing", unsupported: "Unsupported", "not-required": "Not required", queued: "Queued", running: "Running", skipped: "Skipped" })[s] || s.replaceAll("-", " ");
  }
  function statusClass(value) {
    const s = statusName(value);
    if (["passed", "failed", "missing", "unsupported", "stale", "running", "queued", "not-required"].includes(s)) return s;
    return "not-run";
  }

  async function api(path, options = {}) {
    const headers = new Headers(options.headers || {});
    const method = (options.method || "GET").toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      headers.set("Content-Type", "application/json");
      const token = state.course?.csrf_token || document.querySelector('meta[name="csrf-token"]')?.content;
      if (token) headers.set("X-Blocksmith-CSRF", token);
    }
    let response;
    try {
      response = await fetch(path, { ...options, headers, credentials: "same-origin", cache: "no-store" });
    } catch (error) {
      throw new Error(`The local course service is unavailable. Start it with ./course web. ${error.message || ""}`.trim());
    }
    const contentType = response.headers.get("content-type") || "";
    const body = contentType.includes("application/json") ? await response.json().catch(() => ({})) : await response.text();
    if (!response.ok) {
      const message = typeof body === "string" ? body : body.error || body.message || body.detail;
      throw new Error(message || `Request failed (${response.status}).`);
    }
    return body;
  }

  function setHash(route, replace = false) {
    const value = `#/${route.replace(/^\//, "")}`;
    if (replace) history.replaceState(null, "", value); else location.hash = value;
  }
  function readRoute() {
    const raw = location.hash.replace(/^#\/?/, "");
    const parts = raw.split("/").filter(Boolean);
    if (parts[0] === "document") {
      const tail = parts.slice(1).join("/");
      const [encodedPath, query = ""] = tail.split("?", 2);
      let path = encodedPath || "";
      try { path = decodeURIComponent(path); } catch { /* Keep malformed paths inert. */ }
      const params = new URLSearchParams(query);
      return { view: "document", path, anchor: params.get("anchor") || "" };
    }
    if (parts[0] === "audit") return { view: "audit", source: parts[1] || "learncpp" };
    if (parts[0] === "stage") return { view: "stage", id: parts[1] || null, tab: parts[2] || "lesson" };
    return { view: "stage", id: null, tab: "lesson" };
  }
  function routeToStage(id, tab = "lesson", replace = false) { setHash(`stage/${encodeURIComponent(id)}/${encodeURIComponent(tab)}`, replace); }
  function routeToDocument(path, anchor = "", replace = false) {
    const query = anchor ? `?anchor=${encodeURIComponent(anchor)}` : "";
    setHash(`document/${encodeURIComponent(path)}${query}`, replace);
  }

  function moduleName(stage) {
    if (stage.module) return typeof stage.module === "string" ? stage.module : stage.module.title || stage.module.name;
    if (stage.category) return typeof stage.category === "string" ? stage.category : stage.category.title;
    const n = idNumber(stage.id);
    return FALLBACK_MODULES.find(([a, b]) => n >= a && n <= b)?.[2] || "Course stages";
  }
  function normalizedStages(course) {
    const raw = list(course.stages);
    const byId = new Map(raw.map(stage => [String(stage.id), stage]));
    const order = list(course.stage_order).map(item => typeof item === "string" ? item : item.id);
    const ids = order.length ? order : raw.map(x => String(x.id));
    return ids.map(id => ({ ...(byId.get(String(id)) || { id: String(id) }), id: String(id) }));
  }
  function currentProgressEntry(id) {
    return list(state.progress?.stages).find(row => String(row.id || row.stage) === String(id)) || {};
  }
  function requiredCategories(stageId, row = currentProgressEntry(stageId)) {
    const stage = state.stageById.get(String(stageId));
    const explicit = list(row?.required_categories || stage?.required_categories).map(item => typeof item === "string" ? item : item.id || item.key).filter(Boolean);
    return explicit.length ? explicit : AUTO_CATEGORIES;
  }
  function automatedStageStatus(row, stageId) {
    const required = requiredCategories(stageId, row);
    const values = required.map(key => row?.[key]).filter(value => value != null).map(statusName);
    if (!values.length) return "not-run";
    if (values.includes("failed")) return "failed";
    if (values.includes("missing")) return "missing";
    if (values.includes("stale")) return "stale";
    if (values.includes("unsupported")) return "unsupported";
    const requiredValues = values.filter(value => value !== "not-required");
    if (requiredValues.length && requiredValues.every(value => value === "passed")) return "passed";
    if (requiredValues.some(value => value === "passed")) return "review";
    return "not-run";
  }
  function refreshProgressSummary() {
    if (!state.stages.length) return;
    const done = state.stages.filter(stage => automatedStageStatus(currentProgressEntry(stage.id), stage.id) === "passed").length;
    $("#path-progress-label").textContent = "Required automated checks passed";
    $("#path-progress-count").textContent = `${done} / ${state.stages.length}`;
    $("#path-progress-bar").style.width = `${state.stages.length ? Math.round(done / state.stages.length * 100) : 0}%`;
  }

  function renderStageTree(filter = "") {
    const nav = $("#stage-tree");
    const query = filter.trim().toLowerCase();
    const groups = new Map();
    for (const stage of state.stages) {
      const haystack = `${stage.id} ${stage.title || ""} ${list(stage.concepts).join(" ")} ${stage.objective || ""}`.toLowerCase();
      if (query && !haystack.includes(query)) continue;
      const group = moduleName(stage);
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(stage);
    }
    if (!groups.size) {
      nav.innerHTML = `<div class="empty-state">No stages match “${escapeHtml(filter)}”. Try a number such as 14a or a topic such as VarInt.</div>`;
      return;
    }
    nav.innerHTML = [...groups].map(([name, stages]) => `<section class="module-group"><button type="button" class="module-heading" aria-expanded="true"><span>${escapeHtml(name)}</span><span>${stages.length} stages</span></button><div class="stage-list">${stages.map(stage => {
      const status = automatedStageStatus(currentProgressEntry(stage.id), stage.id);
      return `<button type="button" class="stage-nav-item" data-stage="${escapeHtml(stage.id)}" aria-current="${stage.id === state.currentId && readRoute().view === "stage" ? "page" : "false"}" title="Stage ${escapeHtml(stage.id)} · ${escapeHtml(stage.title || "")}"><span class="stage-nav-id">${escapeHtml(stage.id)}</span><span class="stage-nav-title">${escapeHtml(stage.title || "Untitled stage")}</span><span class="stage-state-dot ${escapeHtml(statusClass(status))}" aria-label="Automated checks ${escapeHtml(statusLabel(status))}" title="Automated checks: ${escapeHtml(statusLabel(status))}"></span></button>`;
    }).join("")}</div></section>`).join("");
    $$(".stage-nav-item", nav).forEach(button => button.addEventListener("click", () => { routeToStage(button.dataset.stage); closeMobileMenu(); }));
    $$(".module-heading", nav).forEach(button => button.addEventListener("click", () => {
      const listNode = button.nextElementSibling;
      const open = button.getAttribute("aria-expanded") === "true";
      button.setAttribute("aria-expanded", String(!open));
      listNode.hidden = open;
    }));
  }

  function stagePath(stage = state.currentStage) {
    const root = state.course?.project?.root;
    const files = [];
    if (stage?.id) files.push({ label: "Lab", path: `learner/labs/${stage.id}.cpp` });
    for (const check of list(stage?.contracts?.compile)) {
      if (check.file) files.push({ label: check.name || "Investigation", path: `learner/investigations/${stage.id}/${check.file}` });
    }
    return { root: root || "", files };
  }

  function renderStageHeader() {
    const stage = state.currentStage;
    if (!stage) return;
    const stageMeta = state.stageById.get(stage.id) || {};
    const title = stage.title || stageMeta.title || `Stage ${stage.id}`;
    const concepts = list(stage.concepts || stageMeta.concepts);
    const prerequisites = list(stage.prerequisites || stageMeta.prerequisites);
    const objective = stage.objective || stageMeta.objective;
    $("#context-stage-title").textContent = title;
    $("#context-stage-id").textContent = stage.id;
    $("#mobile-stage-context").textContent = `STAGE ${stage.id} · ${title}`;
    const body = `<div class="stage-breadcrumb"><span>Course</span><span class="breadcrumb-sep">/</span><span>${escapeHtml(moduleName(stageMeta))}</span><span class="breadcrumb-sep">/</span><span class="stage-kicker">STAGE ${escapeHtml(stage.id)}</span></div><h1 class="stage-title">${escapeHtml(title)}</h1>${objective ? `<p class="stage-subtitle">${escapeHtml(objective)}</p>` : ""}<div class="stage-meta">${prerequisites.length ? `<span class="meta-chip"><strong>Prerequisites</strong> ${escapeHtml(prerequisites.join(", "))}</span>` : `<span class="meta-chip">Start here</span>`}${concepts.slice(0, 8).map(c => `<span class="meta-chip concept-chip">${escapeHtml(c)}</span>`).join("")}${concepts.length > 8 ? `<span class="meta-chip">+${concepts.length - 8} concepts</span>` : ""}</div>`;
    return body;
  }

  function updateTabStrip() {
    const sourceCount = list(state.sourceData?.objectives).length;
    const readingCount = list(state.currentStage?.readings).length;
    const tabsHtml = TABS.map(([key, label]) => {
      const count = key === "readings" ? readingCount : key === "exercises" ? sourceCount : null;
      return `<button class="tab-button" id="tab-${key}" type="button" role="tab" aria-selected="${state.tab === key}" aria-controls="tab-panel" data-tab="${key}">${label}${count ? `<span class="tab-count">${count}</span>` : ""}</button>`;
    }).join("");
    const strip = $(".tab-strip");
    if (strip) strip.innerHTML = tabsHtml;
    $$(".tab-button", strip || document).forEach(button => button.addEventListener("click", () => selectTab(button.dataset.tab)));
  }
  function selectTab(tab, updateRoute = true) {
    if (!TABS.some(([key]) => key === tab)) tab = "lesson";
    state.tab = tab;
    if (updateRoute && state.currentId && readRoute().view === "stage") routeToStage(state.currentId, tab, true);
    renderStageView();
  }

  function rewriteContentLinks(root, markdownPath) {
    for (const anchor of $$('a[href]', root)) {
      const href = anchor.getAttribute("href") || "";
      if (/^(https?:|mailto:|#|\/content\/)/i.test(href)) {
        if (/^https?:/i.test(href)) { anchor.target = "_blank"; anchor.rel = "noopener noreferrer"; }
        continue;
      }
      const [pathPart, fragment] = href.split("#", 2);
      if (!pathPart) continue;
      let relative;
      try {
        const base = new URL(`http://blocksmith.local/${markdownPath}`);
        const resolved = new URL(pathPart, base);
        relative = decodeURIComponent(resolved.pathname.replace(/^\//, ""));
      } catch { continue; }
      if (!/^[a-zA-Z0-9._/-]+$/.test(relative) || relative.split("/").includes("..")) continue;
      if (relative.endsWith(".md")) {
        anchor.href = `#/document/${encodeURIComponent(relative)}${fragment ? `?anchor=${encodeURIComponent(fragment)}` : ""}`;
      } else {
        anchor.href = `/content/${relative.split("/").map(encodeURIComponent).join("/")}${fragment ? `#${encodeURI(fragment)}` : ""}`;
        anchor.target = "_blank"; anchor.rel = "noopener noreferrer";
      }
    }
  }
  function addMarkdownHeadingIds(root) {
    const used = new Map();
    for (const heading of $$('h1, h2, h3, h4, h5, h6', root)) {
      if (heading.id) continue;
      const base = heading.textContent.trim().toLowerCase().normalize("NFKD")
        .replace(/[\u0300-\u036f]/g, "").replace(/[^\w\s-]/g, "")
        .replace(/\s+/g, "-").replace(/-+/g, "-") || "section";
      const count = used.get(base) || 0;
      used.set(base, count + 1);
      heading.id = count ? `${base}-${count}` : base;
    }
  }
  async function ensureMermaid() {
    if (window.mermaid) return window.mermaid;
    if (state.mermaidReady) return state.mermaidReady;
    state.mermaidReady = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "/vendor/mermaid.js";
      script.onload = () => resolve(window.mermaid);
      script.onerror = () => reject(new Error("The local Mermaid library could not be loaded."));
      document.head.append(script);
    });
    return state.mermaidReady;
  }
  async function renderDiagrams(markdownRoot) {
    const nodes = $$('pre code.language-mermaid, pre code.lang-mermaid', markdownRoot);
    if (!nodes.length) return;
    const fallbackTargets = [];
    try {
      const mermaid = await ensureMermaid();
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict", suppressErrorRendering: true,
        theme: "default", htmlLabels: false, flowchart: { htmlLabels: false } });
      const diagrams = [];
      for (const code of nodes) {
        const block = document.createElement("div");
        block.className = "mermaid";
        block.tabIndex = 0;
        block.setAttribute("aria-label", "Diagram; scroll horizontally to inspect all nodes");
        block.textContent = code.textContent;
        const pre = code.closest("pre");
        if (pre) pre.replaceWith(block);
        fallbackTargets.push(block);
        diagrams.push(block);
      }
      await mermaid.run({ nodes: diagrams });
      for (const node of diagrams) {
        const svg = node.querySelector("svg");
        if (svg && window.DOMPurify) {
          const clean = DOMPurify.sanitize(svg.outerHTML, { USE_PROFILES: { svg: true, svgFilters: true } });
          node.innerHTML = clean;
        }
      }
    } catch (error) {
      fallbackTargets.forEach(target => {
        if (target) { const note = document.createElement("p"); note.className = "muted"; note.textContent = `Diagram could not render: ${error.message}`; target.after(note); }
      });
    }
  }
  function renderMarkdown(markdown, markdownPath) {
    const target = document.createElement("div");
    target.className = "markdown-body";
    if (!window.marked || !window.DOMPurify) {
      const pre = document.createElement("pre"); pre.textContent = text(markdown, "No lesson text was returned."); target.append(pre); return target;
    }
    const cleaned = text(markdown).replace(/^\*\*(?:State|Authoring state|Validation status):\*\*.*\n/gmi, "");
    const raw = window.marked.parse(cleaned, { gfm: true, breaks: false });
    target.innerHTML = DOMPurify.sanitize(raw, { USE_PROFILES: { html: true }, ADD_ATTR: ["class"] });
    addMarkdownHeadingIds(target);
    rewriteContentLinks(target, markdownPath);
    if (window.hljs) $$("pre code", target).filter(code => !code.classList.contains("language-mermaid") && !code.classList.contains("lang-mermaid")).forEach(code => window.hljs.highlightElement(code));
    return target;
  }

  function readingHref(reading) {
    if (reading.url) return reading.url;
    if (reading.path) return `/content/${String(reading.path).split("/").map(encodeURIComponent).join("/")}`;
    const source = String(reading.source || "").toLowerCase();
    const pages = list(reading.pages || reading.pdf_pages);
    const page = reading.pdf_page || pages[0];
    if (source.includes("rip") && page) return `/content/cplusplus.pdf#page=${encodeURIComponent(page)}`;
    return "#";
  }
  function renderReadings() {
    const readings = list(state.currentStage?.readings);
    if (!readings.length) return `<h2 class="section-heading">Readings</h2><p class="section-intro">No reading records were returned for this stage. Check the source audit for the frozen inventory.</p><div class="empty-state">Reading data is unavailable for this stage.</div>`;
    return `<h2 class="section-heading">Readings</h2><p class="section-intro">Frozen source references for this stage. The PDF opens at its cited page; LearnCpp links open the original lesson.</p><div class="reading-list">${readings.map(r => {
      const source = String(r.source || "source").toLowerCase();
      const isRip = source.includes("rip");
      const pages = list(r.pages || r.pdf_pages);
      const count = r.objective_count ?? r.objectives?.length;
      const pageLabel = pages.length ? `PDF page${pages.length === 1 ? "" : "s"} ${pages.join(", ")}` : "";
      const href = readingHref(r);
      return `<article class="reading-card"><div class="reading-card-head"><span class="source-badge ${isRip ? "rip" : ""}">${isRip ? "RIP PDF" : escapeHtml(r.source || "LEARNCPP").toUpperCase()}</span><div><h3>${escapeHtml(r.title || "Untitled reading")}</h3>${href !== "#" ? `<a href="${escapeHtml(href)}" ${isRip ? "" : "target=\"_blank\" rel=\"noopener noreferrer\""}>${escapeHtml(isRip ? (pageLabel || "Open course PDF") : (r.url || "Open reading"))}</a>` : `<span class="reading-meta">${escapeHtml(pageLabel || "Source link unavailable")}</span>`}</div><span class="source-objective-count">${count != null ? `${escapeHtml(count)} objectives` : ""}</span></div>${(pageLabel && !isRip) ? `<div class="reading-meta">${escapeHtml(pageLabel)}</div>` : ""}${r.description ? `<div class="reading-meta">${escapeHtml(r.description)}</div>` : ""}${list(r.objectives).length ? `<details><summary>Learning objectives (${r.objectives.length})</summary><ul class="reading-objectives">${r.objectives.map(x => `<li>${escapeHtml(typeof x === "string" ? x : x.description || x.id)}</li>`).join("")}</ul></details>` : ""}</article>`;
    }).join("")}</div>`;
  }

  function renderExerciseItem(exercise, index = 0) {
    const name = exercise.title || exercise.name || exercise.id || `Required task ${index + 1}`;
    const description = exercise.description || exercise.prompt || exercise.task || "Complete the stage exercise and retain the requested evidence.";
    const ids = [exercise.id, exercise.check_id].filter(Boolean);
    const paths = stagePath().files;
    return `<article class="exercise-item" data-search-text="${escapeHtml(`${name} ${description} ${ids.join(" ")}`.toLowerCase())}"><h4>${escapeHtml(name)}</h4><p>${escapeHtml(description)}</p>${ids.length ? `<div class="exercise-ids">${ids.map(x => `<span class="code-id">${escapeHtml(x)}</span>`).join("")}</div>` : ""}${paths.length ? `<div class="exercise-actions">${paths.map(f => `<button class="path-copy" type="button" data-copy-path="${escapeHtml(f.path)}" title="Copy exact project-relative path"><span aria-hidden="true">⧉</span><code>${escapeHtml(f.path)}</code></button>`).join("")}</div>` : ""}</article>`;
  }
  function normalizedReviews() {
    const stageReviews = list(state.currentStage?.reviews);
    const sourceReviews = list(state.sourceData?.reviews);
    const all = [...stageReviews, ...sourceReviews];
    return all.map((review, index) => typeof review === "string" ? { id: `review-${index + 1}`, prompt: review } : review);
  }
  function renderSourceObjective(obj, index) {
    const ids = [...list(obj.exercises), ...list(obj.checks), ...list(obj.review_evidence)];
    const location = obj.location && typeof obj.location === "object" ? obj.location : {};
    const evidence = obj.source_evidence || {};
    const loc = obj.location ? (typeof obj.location === "string" ? obj.location : JSON.stringify(obj.location)) : "";
    const sourceUrl = location.url || obj.source_evidence?.url || obj.url;
    const page = location.pdf_page || obj.source_evidence?.pdf_page;
    const source = String(obj.source || "").toLowerCase();
    const href = sourceUrl && /^https?:\/\//i.test(sourceUrl) ? sourceUrl : source.includes("rip") && page ? `/content/cplusplus.pdf#page=${encodeURIComponent(page)}` : "";
    const exercise = typeof obj.exercise === "string" ? { prompt: obj.exercise } : (obj.exercise || {});
    const exerciseText = exercise.prompt || exercise.description || exercise.task || exercise.text;
    const review = typeof obj.required_review_evidence === "string" ? obj.required_review_evidence : obj.required_review_evidence?.prompt || obj.required_review_evidence?.description;
    const qualification = [obj.version, obj.correction].filter(Boolean).map(x => typeof x === "string" ? x : JSON.stringify(x));
    const snapshotMeta = [evidence.retrieved_at ? `Retrieved ${evidence.retrieved_at}` : "", evidence.content_sha256 ? `SHA-256 ${evidence.content_sha256}` : "", obj.authoring_state ? `Authoring ${obj.authoring_state}` : ""].filter(Boolean);
    const searchable = `${obj.title || ""} ${obj.description || ""} ${obj.id || ""} ${obj.source || ""} ${loc} ${exerciseText || ""} ${review || ""} ${qualification.join(" ")}`.toLowerCase();
    return `<article class="exercise-item source-task" data-search-text="${escapeHtml(searchable)}"><h4>${escapeHtml(obj.title || `Source objective ${index + 1}`)} <span class="muted">· ${escapeHtml(obj.source || "source")}</span></h4><p>${escapeHtml(obj.description || "No objective text was returned.")}</p>${exerciseText ? `<div class="source-task-detail"><strong>Required exercise</strong><p>${escapeHtml(exerciseText)}</p></div>` : ""}${review ? `<div class="source-task-detail review-prompt"><strong>Required review evidence</strong><p>${escapeHtml(review)}</p></div>` : ""}${obj.reconciliation_rationale ? `<details class="source-rationale"><summary>Why this mapping is used</summary><p>${escapeHtml(obj.reconciliation_rationale)}</p>${list(obj.related_concept_ids).length ? `<div class="exercise-ids">${list(obj.related_concept_ids).map(id => `<span class="code-id">${escapeHtml(id)}</span>`).join("")}</div>` : ""}</details>` : ""}${qualification.length ? `<details class="source-rationale"><summary>Version and correction notes</summary>${qualification.map(note => `<p>${escapeHtml(note)}</p>`).join("")}</details>` : ""}${snapshotMeta.length ? `<details class="source-rationale"><summary>Frozen source evidence</summary><p>${snapshotMeta.map(escapeHtml).join(" · ")}</p>${evidence.hash_basis ? `<p>${escapeHtml(evidence.hash_basis)}</p>` : ""}</details>` : ""}${ids.length ? `<div class="exercise-ids">${ids.map(id => `<span class="code-id">${escapeHtml(id)}</span>`).join("")}</div>` : ""}${loc ? `<div class="reading-meta">Source location: ${escapeHtml(loc)}${href ? ` · <a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">Open original source</a>` : ""}</div>` : href ? `<div class="reading-meta"><a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">Open original source</a></div>` : ""}</article>`;
  }
  function renderEvidenceForm(stageId, category, label, hint) {
    const cid = `evidence-${category}`;
    return `<details class="evidence-form"><summary>${escapeHtml(label)}</summary><form class="evidence-submit" data-category="${escapeHtml(category)}"><label for="${cid}-text">What did you investigate? <span class="required-note">Required · self-reported</span></label><textarea id="${cid}-text" name="text" rows="4" required minlength="40" placeholder="${escapeHtml(hint)}"></textarea><label for="${cid}-path">Local evidence file path <span class="optional-note">Optional</span></label><input id="${cid}-path" name="evidence_path" type="text" autocomplete="off" placeholder="e.g. notes/stage-${escapeHtml(stageId)}.md"><p class="field-note">The course stores this as self-reported evidence. It does not mark an automated or real-client check as passed.</p><button class="button button-secondary" type="submit">Record ${escapeHtml(category === "client" ? "client report" : "review")}</button><div class="form-message" aria-live="polite"></div></form></details>`;
  }
  function renderExercises() {
    const stage = state.currentStage || {};
    const exercises = list(stage.exercises);
    const sourceObjects = list(state.sourceData?.objectives);
    const byLesson = new Map();
    for (const obj of sourceObjects) {
      const sourceUrl = String(obj.location?.url || obj.source_evidence?.url || obj.url || obj.id || "").replace(/#.*$/, "");
      const chapter = obj.location?.chapter || obj.source_evidence?.chapter;
      const key = `${obj.source || "Source"}|||${String(obj.source || "").toLowerCase().includes("rip") ? `chapter-${chapter || sourceUrl}` : sourceUrl || obj.title || "Source lesson"}`;
      if (!byLesson.has(key)) {
        const rip = String(obj.source || "").toLowerCase().includes("rip");
        const displayTitle = rip && chapter ? `Chapter ${chapter} · ${obj.location?.title || obj.title || "RIP Tutorial"}` : obj.title || obj.id || "Source lesson";
        byLesson.set(key, { source: obj.source || "Source", title: displayTitle, items: [] });
      }
      byLesson.get(key).items.push(obj);
    }
    const reviews = normalizedReviews();
    const moduleTasks = exercises.length ? `<section class="check-section"><h3>Stage work</h3><div class="exercise-list">${exercises.map(renderExerciseItem).join("")}</div></section>` : "";
    const sourceTasks = byLesson.size ? `<section class="check-section"><h3>Required source-objective exercises</h3><p class="section-intro">Every mapped lesson objective remains available here. Open a reading group to inspect its original server challenge, check, and required review evidence.</p><div class="exercise-toolbar"><span class="muted">${sourceObjects.length} objectives across ${byLesson.size} frozen readings</span><input class="filter-input" id="exercise-filter" type="search" placeholder="Filter source tasks" aria-label="Filter source objective tasks"></div><div class="source-task-groups">${[...byLesson.values()].map(group => `<details class="exercise-group"><summary><strong>${escapeHtml(group.title)}</strong><span>${group.items.length} objectives · ${escapeHtml(group.source)}</span></summary>${group.items.map(renderSourceObjective).join("")}</details>`).join("")}</div></section>` : `<div class="empty-state">Source objective details are not available. Retry this stage or open Source audit.</div>`;
    const reviewsHtml = reviews.length ? `<section class="check-section"><h3>Required learner explanations</h3><div class="evidence-list">${reviews.map(r => `<div class="review-card"><span class="review-mark" aria-hidden="true">✳</span><p>${escapeHtml(r.prompt || r.description || r.title || "Write the required review evidence.")}<span class="review-id">${escapeHtml(r.id || "review evidence")}</span></p></div>`).join("")}</div><div class="evidence-forms">${renderEvidenceForm(stage.id, "review", "Record a review", "Explain the reasoning, boundary cases, and evidence you collected.")}</div></section>` : "";
    return `<h2 class="section-heading">Exercises and evidence</h2><p class="section-intro">Complete each implementation task and its required explanation. Recorded review text is self-reported; automated checks are shown separately.</p>${moduleTasks}${sourceTasks}${reviewsHtml}<section class="check-section"><h3>Real-client evidence</h3><p class="muted">Use this only after testing the relevant milestone with a real Minecraft client. A report is self-reported and does not substitute for wire checks.</p>${renderEvidenceForm(stage.id, "client", "Record a client report", "Describe client version, connection, observed behavior, and any failure or limitation.")}</section>`;
  }

  function renderHints() {
    const hints = list(state.currentStage?.hints).sort((a, b) => (a.level || 0) - (b.level || 0));
    if (!hints.length) return `<h2 class="section-heading">Progressive hints</h2><p class="section-intro">Hints stay hidden until you ask for them.</p><div class="empty-state">No hint text was returned for this stage. The course manifest should provide three levels.</div>`;
    const kinds = ["Conceptual direction", "Structural suggestion", "Pseudocode"];
    let revealed = 0;
    return `<h2 class="section-heading">Progressive hints</h2><p class="section-intro">Each level gives a more concrete nudge. Reveal only the next level when you need it.</p><div class="hint-stack">${hints.map((hint, index) => {
      const level = hint.level || index + 1;
      const canShow = index === 0;
      const content = typeof hint === "string" ? hint : hint.text || hint.hint || "";
      return `<section class="hint-step" data-hint-level="${level}"><div class="hint-step-head"><span class="hint-number">${level}</span><span class="hint-label">${escapeHtml(hint.title || kinds[level - 1] || `Hint ${level}`)}</span><span class="hint-kind">Level ${level}</span><button type="button" class="hint-reveal" data-reveal-hint="${level}" ${canShow ? "" : "disabled hidden"}>Reveal</button></div><div class="hint-content" id="hint-content-${level}" hidden>${renderMarkdown(content, state.currentStage?.lesson_path || `course_data/lessons/${state.currentId}.md`).innerHTML}</div></section>`;
    }).join("")}</div>`;
  }

  function compileContracts() {
    const contracts = state.currentStage?.contracts || {};
    const cases = list(contracts.compile);
    return `<h2 class="section-heading">Checks and contracts</h2><p class="section-intro">Automated outcomes are fresh only while their inputs remain unchanged. “Unsupported” means this toolchain cannot execute the probe; its analysis task remains required.</p><section class="check-section"><h3>Companion lab</h3><div class="contract-card"><div class="contract-status supported">Executable behavior contract</div><p>The stage lab runs from CTest and the course CLI. Input/output fixtures are listed with the stage files; they are separate from server protocol checks.</p>${stagePath().files.length ? `<div class="exercise-actions">${stagePath().files.map(f => `<button class="path-copy" type="button" data-copy-path="${escapeHtml(f.path)}"><span aria-hidden="true">⧉</span><code>${escapeHtml(f.path)}</code></button>`).join("")}</div>` : ""}</div></section><section class="check-section"><h3>Compile investigations <span class="muted">${cases.length}</span></h3>${cases.length ? `<div class="check-contract-list">${cases.map(item => `<article class="contract-card"><h4>${escapeHtml(item.name || "Compile probe")} <span class="code-id">${escapeHtml(item.expect || "accept")}${item.standard ? ` · ${escapeHtml(item.standard)}` : ""}</span></h4><p>${escapeHtml(item.task || item.description || "Investigate the required C++ language behavior.")}</p>${item.capability_id ? `<div class="reading-meta">Capability: ${escapeHtml(item.capability_id)}</div>` : ""}${item.file ? `<div class="reading-meta">Source: learner/investigations/${escapeHtml(state.currentId)}/${escapeHtml(item.file)}</div>` : ""}</article>`).join("")}</div>` : `<div class="empty-state">No standalone compile investigation is registered for this stage.</div>`}</section>${renderServerContract("offline", contracts.offline)}${renderServerContract("wire", contracts.wire)}<section class="check-section"><h3>Evidence categories</h3><div class="check-contract-list"><div class="contract-card"><h4>Automated</h4><p>Companion output, compilation, shared-code unit tests, offline behavior, and wire checks retain separate statuses.</p></div><div class="contract-card"><h4>Self-reported</h4><p>Review explanations and real-client reports are learner evidence. Their entry never changes an automated result.</p></div></div></section>`;
  }
  function renderServerContract(kind, contract) {
    const c = contract || {};
    const supported = c.supported === true;
    const label = supported ? "Registered check" : c.supported === false ? "Not registered for this stage" : "No contract supplied";
    return `<section class="check-section"><h3>${kind === "offline" ? "Offline server contract" : "Wire protocol contract"}</h3><div class="contract-card"><div class="contract-status ${supported ? "supported" : ""}">${label}</div><p>${escapeHtml(c.contract || c.description || (supported ? "Run the stage check to inspect current details." : "This stage has no registered check in this category."))}</p></div></section>`;
  }

  function historyRows() {
    return list(state.history?.runs || state.history?.history?.runs).filter(item => String(item.stage) === String(state.currentId)).slice().reverse();
  }
  function renderHistory() {
    const entries = historyRows();
    if (!entries.length) return `<h2 class="section-heading">Validation history</h2><p class="section-intro">Runs are recorded with a source fingerprint. Editing related files can make a past result stale without removing it from history.</p><div class="empty-state">No run history for Stage ${escapeHtml(state.currentId)} yet. Use “Test this stage” to create the first record.</div>`;
    return `<h2 class="section-heading">Validation history</h2><p class="section-intro">Past outcomes remain visible; current status is checked separately against the latest source fingerprint.</p><div class="history-list">${entries.map((run, index) => {
      const result = run.result || {};
      const category = run.category || run.action || "run";
      const raw = JSON.stringify(result, null, 2);
      return `<article class="history-item"><h4>${escapeHtml(CATEGORY_LABELS[category] || category)} · ${escapeHtml(statusLabel(result.status || run.status))}</h4><p>${escapeHtml(run.time || run.created_at || "Time unavailable")}${run.fingerprint ? ` · fingerprint ${escapeHtml(run.fingerprint.slice(0, 12))}…` : ""}</p>${run.evidence_path ? `<p>Self-reported evidence: ${escapeHtml(run.evidence_path)}${run.evidence_sha256 ? ` · SHA-256 ${escapeHtml(run.evidence_sha256)}` : ""}</p>` : ""}<details><summary>Show recorded result</summary><pre>${escapeHtml(raw)}</pre></details></article>`;
    }).join("")}</div>`;
  }

  function tabContent() {
    if (state.tab === "lesson") {
      const article = renderMarkdown(state.currentStage?.lesson_markdown || "No lesson text was returned.", state.currentId);
      const footer = stageNavFooter();
      article.classList.add("article-reading");
      return `<div class="lesson-content"></div>${footer}`;
    }
    if (state.tab === "readings") return renderReadings();
    if (state.tab === "exercises") return renderExercises();
    if (state.tab === "hints") return renderHints();
    if (state.tab === "checks") return compileContracts();
    if (state.tab === "history") return renderHistory();
    return "";
  }
  function stageNavFooter() {
    const idx = state.stages.findIndex(s => s.id === state.currentId);
    const previous = state.stages[idx - 1], next = state.stages[idx + 1];
    return `<div class="lesson-footer-nav">${previous ? `<button class="button button-secondary" type="button" data-nav-stage="${escapeHtml(previous.id)}">← ${escapeHtml(previous.id)} · ${escapeHtml(previous.title || "Previous stage")}</button>` : `<span></span>`}${next ? `<button class="button button-secondary" type="button" data-nav-stage="${escapeHtml(next.id)}">${escapeHtml(next.id)} · ${escapeHtml(next.title || "Next stage")} →</button>` : ""}</div>`;
  }

  function renderStageView() {
    const view = $("#stage-view");
    if (!state.currentStage) return;
    const header = renderStageHeader();
    view.innerHTML = `<div class="stage-header">${header}</div><div class="tab-strip" role="tablist" aria-label="Stage content">${TABS.map(([key,label]) => `<button class="tab-button" id="tab-${key}" type="button" role="tab" aria-selected="${state.tab === key}" aria-controls="tab-panel" data-tab="${key}">${label}${key === "readings" && list(state.currentStage.readings).length ? `<span class="tab-count">${list(state.currentStage.readings).length}</span>` : ""}${key === "exercises" && list(state.sourceData?.objectives).length ? `<span class="tab-count">${list(state.sourceData.objectives).length}</span>` : ""}</button>`).join("")}</div><section class="tab-panel" id="tab-panel" role="tabpanel" aria-labelledby="tab-${state.tab}"></section>`;
    const panel = $("#tab-panel", view);
    if (state.tab === "lesson") {
      const content = renderMarkdown(state.currentStage.lesson_markdown || "No lesson text was returned.", state.currentStage.lesson_path || `course_data/lessons/${state.currentId}.md`);
      const body = document.createElement("div"); body.className = "article-reading"; body.append(content); panel.append(body);
      const firstHeading = $("h1", content);
      const firstText = firstHeading?.textContent.trim().toLowerCase() || "";
      const stageTitle = String(state.currentStage.title || "").trim().toLowerCase();
      if (firstHeading && (firstText === stageTitle || firstText.startsWith(`${state.currentId} —`.toLowerCase()) || firstText.startsWith(`${state.currentId}:`.toLowerCase()))) firstHeading.remove();
      renderDiagrams(panel);
      const footer = document.createElement("div"); footer.innerHTML = stageNavFooter(); panel.append(footer.firstElementChild);
    } else {
      panel.innerHTML = tabContent();
    }
    $$(".tab-button", view).forEach(button => button.addEventListener("click", () => selectTab(button.dataset.tab)));
    $$(".tab-button", view).forEach(button => button.addEventListener("keydown", event => {
      const tabs = $$(".tab-button", view);
      const index = tabs.indexOf(button);
      const nextIndex = event.key === "ArrowRight" || event.key === "ArrowDown" ? (index + 1) % tabs.length :
        event.key === "ArrowLeft" || event.key === "ArrowUp" ? (index - 1 + tabs.length) % tabs.length :
          event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : -1;
      if (nextIndex >= 0) { event.preventDefault(); tabs[nextIndex].focus(); tabs[nextIndex].click(); }
    }));
    $$('[data-nav-stage]', view).forEach(button => button.addEventListener("click", () => routeToStage(button.dataset.navStage)));
    bindExerciseFilter(); bindCopyPaths(); bindEvidenceForms(); bindHints();
    renderStageTree($("#stage-search").value);
  }

  function statusRecord(row, key) { return row?.[key] ?? "not-run"; }
  function renderContext() {
    const row = currentProgressEntry(state.currentId);
    const configured = list(state.course?.categories?.automated);
    const manual = list(state.course?.categories?.self_reported);
    const categories = [...new Set([...(configured.length ? configured : AUTO_CATEGORIES), ...manual])];
    const requiredSet = new Set(requiredCategories(state.currentId, row));
    $("#check-list").innerHTML = categories.map(item => {
      const key = typeof item === "string" ? item : item.id || item.key;
      const label = typeof item === "string" ? CATEGORY_LABELS[key] || key : item.label || CATEGORY_LABELS[key] || key;
      const isRequired = key === "review" || key === "client" || requiredSet.has(key);
      const val = isRequired ? statusRecord(row, key) : "not-required";
      return `<div class="check-row"><span class="check-icon ${escapeHtml(statusClass(val))}" aria-hidden="true"></span><button type="button" data-check-tab="${key === "review" || key === "client" ? "exercises" : "checks"}"><span class="check-name">${escapeHtml(label)}</span></button><span class="check-tag">${escapeHtml(isRequired ? statusLabel(val) : "N/A")}</span></div>`;
    }).join("");
    $$("#check-list [data-check-tab]").forEach(button => button.addEventListener("click", () => selectTab(button.dataset.checkTab)));
    const automated = requiredCategories(state.currentId, row);
    const freshness = automated.some(key => ["stale", "missing"].includes(statusName(statusRecord(row, key)))) ? "Needs recheck" : "Current status";
    $("#validation-freshness").textContent = freshness;
    $("#validation-freshness").className = `freshness-label ${freshness === "Needs recheck" ? "stale" : ""}`;
    $("#run-stage").disabled = Boolean(state.activeJob);
    $("#run-through").disabled = Boolean(state.activeJob);
    $("#run-doctor").disabled = Boolean(state.activeJob);
    $("#run-modernization").disabled = Boolean(state.activeJob);
    $("#run-audit").disabled = Boolean(state.activeJob);
    $("#cancel-job").hidden = !(state.activeJob && typeof state.activeJob === "object" && state.activeJob.id);
    $("#cancel-job").disabled = Boolean(state.activeJob?.cancelling);
    refreshProgressSummary();
    renderStageTree($("#stage-search").value);
  }

  async function loadStage(id, tab = "lesson") {
    if (!id || !state.stageById.has(id)) id = state.stages[0]?.id;
    if (!id) { showFatal("No stages were returned by the course service."); return; }
    state.currentId = id;
    state.tab = TABS.some(([key]) => key === tab) ? tab : "lesson";
    state.currentStage = null; state.sourceData = null; state.currentDoc = null;
    $("#stage-view").innerHTML = `<div class="loading-page"><span class="spinner" aria-hidden="true"></span><p>Loading Stage ${escapeHtml(id)}…</p></div>`;
    $("#run-stage").disabled = true; $("#run-through").disabled = true;
    try {
      const [detail, sources] = await Promise.all([api(`/api/stages/${encodeURIComponent(id)}`), fetchStageSources(id)]);
      if (state.currentId !== id || state.currentDoc) return;
      state.currentStage = detail.stage || detail;
      state.currentStage.readings = detail.readings || state.currentStage.readings || [];
      state.currentStage.contracts = detail.contracts || state.currentStage.contracts || {};
      state.sourceData = sources || { objectives: [], reviews: [] };
      state.sourceData.objectives ||= [];
      state.sourceData.reviews ||= [];
      state.currentDoc = null;
      renderStageView(); renderContext();
      localStorage.setItem("blocksmith:last-stage", id);
      document.title = `Stage ${id} · ${state.currentStage.title || "Blocksmith"}`;
      if (state.mobileMenuOpen) closeMobileMenu();
      $("#main-content").focus({ preventScroll: true });
    } catch (error) {
      $("#stage-view").innerHTML = `<div class="error-card"><h2>Could not load Stage ${escapeHtml(id)}</h2><p>${escapeHtml(error.message)}</p><button class="button button-secondary" id="retry-stage" type="button">Retry</button></div>`;
      $("#retry-stage")?.addEventListener("click", () => loadStage(id, state.tab));
    }
  }

  async function fetchStageSources(id) {
    const all = { stage: id, objectives: [], reviews: [] };
    let offset = 0;
    do {
      const page = await api(`/api/stages/${encodeURIComponent(id)}/sources?offset=${offset}&limit=200`);
      all.objectives.push(...list(page.objectives));
      all.reviews.push(...list(page.reviews));
      if (page.next_offset == null) break;
      if (page.next_offset <= offset) throw new Error("Source objective pagination did not advance.");
      offset = page.next_offset;
    } while (true);
    return all;
  }

  async function loadDocument(path, anchor = "") {
    if (!/^[a-zA-Z0-9._/-]+$/.test(path) || path.split("/").includes("..")) {
      $("#stage-view").hidden = false; $("#audit-view").hidden = true;
      $("#stage-view").innerHTML = `<div class="error-card"><h2>Document path is not allowed</h2><p>Open course documents from a lesson link or the course document index.</p><button class="button button-secondary" id="return-to-stage" type="button">Return to Stage ${escapeHtml(state.currentId || "01")}</button></div>`;
      $("#return-to-stage")?.addEventListener("click", () => routeToStage(state.currentId || state.stages[0]?.id, state.tab));
      return;
    }
    state.currentDoc = { path, anchor };
    $("#audit-view").hidden = true; $("#stage-view").hidden = false;
    $("#stage-view").innerHTML = `<div class="loading-page"><span class="spinner" aria-hidden="true"></span><p>Opening ${escapeHtml(path)}…</p></div>`;
    try {
      const encoded = path.split("/").map(encodeURIComponent).join("/");
      const markdown = await api(`/content/${encoded}`);
      if (state.currentDoc?.path !== path) return;
      if (typeof markdown !== "string") throw new Error("The document response was not text.");
      const title = list(state.course?.documents).find(item => item.path === path)?.title || path.split("/").at(-1);
      $("#stage-view").innerHTML = `<div class="document-toolbar"><button class="button button-secondary" id="back-to-stage" type="button">← Back to Stage ${escapeHtml(state.currentId || "01")}</button><div><div class="eyebrow">Course document</div><div class="document-path">${escapeHtml(path)}</div></div></div><article class="markdown-body article-reading document-reading" id="document-body"></article>`;
      const article = $("#document-body"); article.append(renderMarkdown(markdown, path));
      renderDiagrams(article);
      $("#back-to-stage").addEventListener("click", () => routeToStage(state.currentId || state.stages[0]?.id, state.tab));
      document.title = `${title} · Blocksmith`;
      if (anchor) requestAnimationFrame(() => document.getElementById(anchor)?.scrollIntoView());
      $("#main-content").focus({ preventScroll: true });
    } catch (error) {
      $("#stage-view").innerHTML = `<div class="error-card"><h2>Could not open this document</h2><p>${escapeHtml(error.message)}</p><button class="button button-secondary" id="back-to-stage" type="button">← Back to Stage ${escapeHtml(state.currentId || "01")}</button></div>`;
      $("#back-to-stage")?.addEventListener("click", () => routeToStage(state.currentId || state.stages[0]?.id, state.tab));
    }
  }

  function bindExerciseFilter() {
    const input = $("#exercise-filter");
    if (!input) return;
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      for (const group of $$(".exercise-group")) {
        const items = $$(".source-task", group);
        let visible = 0;
        for (const item of items) { const show = !q || item.dataset.searchText.includes(q); item.hidden = !show; if (show) visible++; }
        group.hidden = q && visible === 0;
        if (q && visible) group.open = true;
      }
      for (const item of $$(".exercise-item:not(.source-task)")) item.hidden = q && !item.dataset.searchText.includes(q);
    });
  }
  async function copyText(value) {
    try {
      await navigator.clipboard.writeText(value);
      toast(`Copied ${value}`);
    } catch {
      const field = document.createElement("textarea"); field.value = value; field.style.position = "fixed"; field.style.opacity = "0"; document.body.append(field); field.select();
      const ok = document.execCommand("copy"); field.remove(); toast(ok ? `Copied ${value}` : "Could not copy path. Select and copy it from the lesson.", !ok);
    }
  }
  function bindCopyPaths() { $$('[data-copy-path]').forEach(button => button.addEventListener("click", () => copyText(button.dataset.copyPath))); }
  function bindEvidenceForms() {
    $$(".evidence-submit").forEach(form => form.addEventListener("submit", async event => {
      event.preventDefault();
      const button = $("button[type=submit]", form), message = $(".form-message", form);
      const textValue = $("[name=text]", form).value.trim();
      if (textValue.length < 40) { message.textContent = "Add at least 40 characters so the self-reported record has enough detail."; return; }
      button.disabled = true; message.textContent = "Recording self-reported evidence…";
      const body = { stage: state.currentId, category: form.dataset.category, text: textValue };
      const path = $("[name=evidence_path]", form).value.trim(); if (path) body.evidence_path = path;
      try {
        const result = await api("/api/evidence", { method: "POST", body: JSON.stringify(body) });
        message.textContent = `Recorded as self-reported ${form.dataset.category} evidence. Automated checks are unchanged.`;
        toast("Evidence recorded as self-reported.");
        await refreshProgress(); await refreshHistory(); renderContext();
      } catch (error) {
        message.textContent = `Could not record evidence: ${error.message}`;
      } finally { button.disabled = false; }
    }));
  }
  function bindHints() {
    const hints = $$(".hint-step");
    for (const button of $$('[data-reveal-hint]')) button.addEventListener("click", () => {
      const level = Number(button.dataset.revealHint);
      const content = $(`#hint-content-${level}`);
      if (!content) return;
      content.hidden = false; button.textContent = "Revealed"; button.disabled = true;
      const next = hints.find(h => Number(h.dataset.hintLevel) === level + 1);
      if (next) { const nextButton = $("[data-reveal-hint]", next); if (nextButton) { nextButton.hidden = false; nextButton.disabled = false; } }
      if (window.hljs) $$("pre code", content).forEach(code => window.hljs.highlightElement(code));
      renderDiagrams(content);
    });
  }

  async function refreshProgress() {
    state.progress = await api("/api/progress");
    renderContext();
  }
  async function refreshHistory() { state.history = await api("/api/history"); }
  async function refreshAllStatus() {
    const [progress, history] = await Promise.allSettled([api("/api/progress"), api("/api/history")]);
    if (progress.status === "fulfilled") state.progress = progress.value;
    if (history.status === "fulfilled") state.history = history.value;
    refreshProgressSummary(); renderStageTree($("#stage-search").value); if (state.currentStage) renderContext();
    if (state.currentStage && !state.currentDoc && state.tab === "history" && readRoute().view === "stage") renderStageView();
  }
  function initBuildDirs() {
    const select = $("#build-dir"), project = state.course?.project || {};
    const dirs = list(project.build_dirs);
    const defaultDir = project.default_build_dir || "build";
    const all = dirs.length ? dirs : [{ path: defaultDir, label: defaultDir, exists: true }];
    if (!all.some(d => d.path === defaultDir)) all.unshift({ path: defaultDir, label: `${defaultDir} · default`, exists: false });
    select.innerHTML = all.map(d => `<option value="${escapeHtml(d.path)}" ${d.path === defaultDir ? "selected" : ""}>${escapeHtml(d.label || d.path)}${d.exists === false ? " · new" : ""}</option>`).join("");
    select.disabled = false;
    const saved = localStorage.getItem("blocksmith:build-dir"); if (saved && all.some(d => d.path === saved)) select.value = saved;
    select.addEventListener("change", () => localStorage.setItem("blocksmith:build-dir", select.value));
    const root = project.root;
    if (root) { $("#project-location").hidden = false; $("#copy-project-path").addEventListener("click", () => copyText(root)); }
    if (project.cmake_prefix_path) $("#build-dir-note").textContent = `Dependency prefix: ${project.cmake_prefix_path}`;
    initDocumentIndex();
  }
  function initDocumentIndex() {
    const docs = list(state.course?.documents);
    const panel = $("#document-index");
    if (!docs.length || !panel) return;
    panel.hidden = false;
    const render = () => {
      const query = $("#document-filter").value.trim().toLowerCase();
      const matches = docs.filter(doc => `${doc.title || ""} ${doc.path || ""} ${doc.type || ""}`.toLowerCase().includes(query));
      $("#document-index-list").innerHTML = matches.length ? matches.map(doc => {
        const path = String(doc.path || "");
        if (path.endsWith(".md")) return `<button type="button" class="document-index-item" data-open-document="${escapeHtml(path)}"><span>${escapeHtml(doc.title || path)}</span><small>${escapeHtml(path)}</small></button>`;
        const href = doc.href || `/content/${path.split("/").map(encodeURIComponent).join("/")}`;
        return `<a class="document-index-item" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer"><span>${escapeHtml(doc.title || path)}</span><small>${escapeHtml(path)}</small></a>`;
      }).join("") : `<div class="empty-state">No course documents match this search.</div>`;
      $$("[data-open-document]", $("#document-index-list")).forEach(button => button.addEventListener("click", () => routeToDocument(button.dataset.openDocument)));
    };
    $("#document-filter").addEventListener("input", render);
    render();
  }

  function jobStatusText(job) {
    const status = String(job.status || "unknown");
    const label = status === "queued" ? "Queued" : status === "running" ? "Running" : status === "completed" || status === "finished" ? "Finished" : status;
    const action = job.action === "test" ? (job.through ? `Testing through Stage ${job.stage}` : `Testing Stage ${job.stage}`) : job.action === "doctor" ? "Running doctor" : job.action === "audit" ? "Running source audit" : "Course job";
    return `${action} · ${label}${job.started_at ? ` · started ${new Date(job.started_at).toLocaleTimeString()}` : ""}`;
  }
  function flattenCases(value, out = [], prefix = "") {
    if (!value) return out;
    if (Array.isArray(value)) { value.forEach((x, index) => flattenCases(x, out, x?.stage ? `Stage ${x.stage}` : prefix || `Result ${index + 1}`)); return out; }
    if (typeof value !== "object") return out;
    if (typeof value.status === "string" && (value.name || prefix)) out.push({ ...value,
      name: value.name ? `${prefix ? prefix + " · " : ""}${value.name}` : prefix });
    for (const [key, child] of Object.entries(value)) if (typeof child === "object" && child && key !== "details") {
      const label = ["data", "cases"].includes(key) ? prefix : [prefix, CATEGORY_LABELS[key] || key].filter(Boolean).join(" · ");
      flattenCases(child, out, label);
    }
    return out;
  }
  function renderJob(job) {
    const status = String(job.status || "unknown");
    const terminal = ["complete", "completed", "finished", "done", "success", "succeeded", "failed", "cancelled"].includes(status) || job.exit_code != null;
    const successful = Number(job.exit_code) === 0 && !(job.result?.status === "failed") && !["failed", "cancelled", "unsupported"].includes(String(job.status));
    const statusNode = $("#job-status"); statusNode.hidden = false; statusNode.className = `job-status ${terminal ? (successful ? "" : "failed") : "running"}`; statusNode.textContent = jobStatusText(job);
    $("#cancel-job").hidden = terminal || !state.activeJob?.id;
    $("#job-output-section").hidden = false;
    const stdout = job.stdout || ""; const stderr = job.stderr || "";
    $("#job-console code").textContent = [stdout, stderr ? `\n[stderr]\n${stderr}` : "",
      job.stdout_truncated || job.stderr_truncated ? "\n[Console preview truncated. Parsed results are available below.]" : ""].filter(Boolean).join("");
    const result = job.result || {};
    const unsupported = flattenCases(result).filter(c => c.status === "unsupported").length;
    const failed = flattenCases(result).filter(c => ["failed", "missing"].includes(c.status)).length;
    $("#job-result-summary").textContent = terminal ? `Exit code ${job.exit_code ?? "not reported"}${unsupported ? ` · ${unsupported} unsupported` : status === "unsupported" ? " · unsupported capabilities; analysis required" : ""}${failed ? ` · ${failed} failed or missing` : ""}${!failed && !unsupported && successful ? " · command completed successfully" : ""}` : "Live output from the local course command. Results are not final until the job completes.";
    const cases = flattenCases(result);
    renderJobCases(cases);
    if (terminal) {
      state.activeJob = null; clearTimeout(state.jobTimer); state.jobTimer = null;
      renderContext(); refreshAllStatus();
      if (job.action === "audit") refreshAuditCoverage();
      if (job.action === "test" && job.stage && state.currentId === job.stage) selectTab("history", false);
    }
  }
  function renderJobCases(cases) {
    const visible = cases.slice(0, state.jobCaseVisible);
    $("#job-cases").innerHTML = `${visible.map(c => `<article class="job-case"><div class="job-case-head"><strong>${escapeHtml(c.name)}</strong><span class="status-text ${escapeHtml(statusClass(c.status))}">${escapeHtml(statusLabel(c.status))}</span></div>${c.reason ? `<p class="muted">${escapeHtml(c.reason)}</p>` : ""}<details><summary>Result details</summary><pre>${escapeHtml(JSON.stringify(c, null, 2))}</pre></details></article>`).join("")}${cases.length > visible.length ? `<button class="button button-secondary more-cases" type="button">Show next ${Math.min(80, cases.length - visible.length)} of ${cases.length - visible.length} remaining cases</button>` : cases.length > 80 ? `<p class="muted case-list-end">All ${cases.length} case results are visible.</p>` : ""}`;
    $(".more-cases")?.addEventListener("click", () => { state.jobCaseVisible += 80; renderJobCases(cases); });
  }
  async function pollJob(jobId) {
    try {
      const job = await api(`/api/jobs/${encodeURIComponent(jobId)}`);
      renderJob(job);
      if (state.activeJob && !["complete", "completed", "finished", "done", "success", "succeeded", "failed", "cancelled"].includes(String(job.status)) && job.exit_code == null) {
        state.jobTimer = setTimeout(() => pollJob(jobId), 700);
      }
    } catch (error) {
      const statusNode = $("#job-status"); statusNode.hidden = false; statusNode.className = "job-status failed"; statusNode.textContent = `Could not read job status: ${error.message}`;
      state.activeJob = null; renderContext();
    }
  }
  async function startJob(action, opts = {}) {
    if (state.activeJob) { toast("A course job is already running.", true); return; }
    state.activeJob = true; renderContext();
    state.jobCaseVisible = 80;
    const statusNode = $("#job-status"); statusNode.hidden = false; statusNode.className = "job-status running"; statusNode.textContent = "Starting a local course job…";
    $("#job-output-section").hidden = false; $("#job-console code").textContent = ""; $("#job-cases").innerHTML = "";
    const payload = { action };
    if (action === "test") {
      payload.stage = opts.stage || state.currentId;
      payload.through = Boolean(opts.through);
      payload.build_dir = $("#build-dir").value || undefined;
    }
    if (opts.modernization) payload.modernization = true;
    try {
      const response = await api("/api/jobs", { method: "POST", body: JSON.stringify(payload) });
      const jobId = response.job_id || response.id;
      if (!jobId) throw new Error("The course service did not return a job ID.");
      state.activeJob = { id: jobId, action, stage: payload.stage, through: payload.through };
      pollJob(jobId);
    } catch (error) {
      state.activeJob = null; statusNode.className = "job-status failed"; statusNode.textContent = `Could not start job: ${error.message}`; renderContext();
    }
  }
  async function cancelJob() {
    if (!state.activeJob?.id) return;
    const job = state.activeJob;
    job.cancelling = true;
    $("#cancel-job").disabled = true;
    $("#job-status").textContent = "Requesting cancellation… the job will be polled until it stops.";
    try {
      await api(`/api/jobs/${encodeURIComponent(job.id)}/cancel`, { method: "POST", body: JSON.stringify({}) });
      toast("Cancellation requested.");
      pollJob(job.id);
    } catch (error) {
      job.cancelling = false; $("#cancel-job").disabled = false;
      $("#job-status").textContent = `Could not cancel job: ${error.message}`;
    }
  }

  function toast(message, error = false) {
    const region = $("#toast-region"), node = document.createElement("div"); node.className = `toast ${error ? "error" : ""}`; node.textContent = message; region.append(node);
    setTimeout(() => node.remove(), 3800);
  }
  function showFatal(message) {
    $("#stage-view").innerHTML = `<div class="error-card"><h2>Course service could not load</h2><p>${escapeHtml(message)}</p><button class="button button-secondary" id="retry-course" type="button">Retry connection</button></div>`;
    $("#retry-course")?.addEventListener("click", initialize);
  }

  async function openAudit(source = "learncpp") {
    setHash(`audit/${source}`, true);
    state.currentDoc = null;
    state.sourceAudit.source = source;
    $("#stage-view").hidden = true; $("#audit-view").hidden = false;
    await renderAudit();
    if (state.sourceAudit.loaded) renderAuditRows();
    $("#main-content").focus({ preventScroll: true }); closeMobileMenu();
  }
  async function refreshAuditCoverage() {
    const results = await Promise.allSettled([api("/api/coverage?source=learncpp"), api("/api/coverage?source=riptutorial")]);
    state.auditCoverage = {};
    if (results[0].status === "fulfilled") state.auditCoverage.learncpp = results[0].value;
    if (results[1].status === "fulfilled") state.auditCoverage.riptutorial = results[1].value;
    return state.auditCoverage;
  }
  async function loadAuditIndex() {
    if (state.sourceAudit.loaded || state.sourceAudit.loading) return;
    state.sourceAudit.loading = true; state.sourceAudit.error = null; renderAuditRows();
    try {
      const rows = [];
      for (const source of ["learncpp", "riptutorial"]) {
        let offset = 0;
        do {
          const page = await api(`/api/sources?source=${source}&offset=${offset}&limit=200`);
          for (const row of list(page.objectives)) rows.push({ ...row, stage: row.teaching_stage || row.stage || list(row.application_stages)[0] || "" });
          if (page.next_offset == null) break;
          if (page.next_offset <= offset) throw new Error(`${source} source pagination did not advance.`);
          offset = page.next_offset;
        } while (true);
      }
      const unique = new Map();
      rows.forEach(row => unique.set(`${row.source}|${row.id}`, row));
      state.sourceAudit.rows = [...unique.values()];
      state.sourceAudit.loaded = true;
      state.sourceAudit.rows.sort((a,b) => `${a.source}|${a.title}|${a.id}`.localeCompare(`${b.source}|${b.title}|${b.id}`));
    } catch (error) {
      state.sourceAudit.error = error.message || "Could not load the source objective index.";
    } finally { state.sourceAudit.loading = false; renderAuditRows(); }
  }
  async function renderAudit() {
    const view = $("#audit-view");
    view.innerHTML = `<div class="loading-page"><span class="spinner" aria-hidden="true"></span><p>Loading source coverage…</p></div>`;
    const coverage = state.auditCoverage || await refreshAuditCoverage();
    const learn = coverage?.learncpp || {}, rip = coverage?.riptutorial || {};
    view.innerHTML = `<div class="audit-title-row"><div><div class="eyebrow">Source evidence</div><h2>Coverage audit</h2><p class="audit-summary">Frozen source records remain distinct even when related concepts share an exercise. Search the original objectives, inspect their evidence links, and jump to the stage that teaches them.</p></div><button class="button button-secondary" id="refresh-audit" type="button">Refresh audit</button></div><div class="audit-coverage-stats">${renderCoverageStats("LearnCpp", learn)}${renderCoverageStats("RIP Tutorial", rip)}</div><div class="audit-toolbar"><div class="audit-source-tabs" role="group" aria-label="Choose source"><button type="button" data-audit-source="learncpp" aria-pressed="${state.sourceAudit.source === "learncpp"}">LearnCpp</button><button type="button" data-audit-source="riptutorial" aria-pressed="${state.sourceAudit.source === "riptutorial"}">RIP Tutorial</button></div><input id="audit-filter" class="filter-input" type="search" placeholder="Search lesson, objective, stage, or evidence ID" aria-label="Search source objectives"></div><p class="muted" id="audit-index-state">${state.sourceAudit.loaded ? `${state.sourceAudit.rows.length} source objectives indexed` : "Source objective index loads on this page; stage view remains available while it builds."}</p><div class="audit-results" id="audit-results"></div><div class="audit-pages"><button class="button button-secondary" id="audit-previous" type="button">Previous</button><span id="audit-page-label"></span><button class="button button-secondary" id="audit-next" type="button">Next</button></div>`;
    $$("[data-audit-source]", view).forEach(button => button.addEventListener("click", () => { state.sourceAudit.source = button.dataset.auditSource; state.sourceAudit.page = 0; $$("[data-audit-source]", view).forEach(x => x.setAttribute("aria-pressed", String(x === button))); renderAuditRows(); }));
    $("#audit-filter").addEventListener("input", () => { state.sourceAudit.page = 0; renderAuditRows(); });
    $("#audit-previous").addEventListener("click", () => { state.sourceAudit.page = Math.max(0, state.sourceAudit.page - 1); renderAuditRows(); });
    $("#audit-next").addEventListener("click", () => { state.sourceAudit.page++; renderAuditRows(); });
    $("#refresh-audit").addEventListener("click", async () => { state.auditCoverage = null; state.sourceAudit.loaded = false; state.sourceAudit.rows = []; await renderAudit(); loadAuditIndex(); });
    loadAuditIndex();
  }
  function renderCoverageStats(label, data) {
    if (!data || data.error) return `<div class="audit-stat"><strong>${escapeHtml(label)}</strong> Status unavailable</div>`;
    const count = data.objectives ?? data.total_objectives ?? "—";
    const mapped = data.evidence_mapped ?? data.mapped ?? "—";
    const stateText = data.complete === true ? "Evidence mapped" : data.complete === false ? "Needs review" : "Status reported";
    return `<div class="audit-stat"><strong>${escapeHtml(count)}</strong>${escapeHtml(label)} objectives</div><div class="audit-stat"><strong>${escapeHtml(mapped)}</strong>evidence mapped</div><div class="audit-stat"><strong>${escapeHtml(stateText)}</strong>${data.freeze_complete ? " · source frozen" : " · freeze status unknown"}</div>`;
  }
  function renderAuditRows() {
    const box = $("#audit-results"); if (!box) return;
    const src = state.sourceAudit.source;
    const indexState = $("#audit-index-state");
    if (indexState) {
      if (state.sourceAudit.loading) indexState.textContent = `Loading the frozen source index… ${state.sourceAudit.rows.length} records received.`;
      else if (state.sourceAudit.error) indexState.textContent = `Source index could not be completed: ${state.sourceAudit.error}`;
      else if (state.sourceAudit.loaded) {
        const learnCount = state.sourceAudit.rows.filter(row => row.source === "learncpp").length;
        const ripCount = state.sourceAudit.rows.filter(row => row.source === "riptutorial").length;
        indexState.textContent = `${state.sourceAudit.rows.length} unique source objectives indexed · ${learnCount} LearnCpp · ${ripCount} RIP Tutorial`;
      } else indexState.textContent = "Source objective index loads on this page; stage view remains available while it builds.";
    }
    if (state.sourceAudit.loading && !state.sourceAudit.rows.length) { box.innerHTML = `<div class="loading-state"><span class="spinner" aria-hidden="true"></span>Indexing source objectives…</div>`; return; }
    const query = $("#audit-filter")?.value.trim().toLowerCase() || "";
    const filtered = state.sourceAudit.rows.filter(row => String(row.source || "").toLowerCase().includes(src === "riptutorial" ? "rip" : "learn") && `${row.title || ""} ${row.id || ""} ${row.description || ""} ${row.stage || ""} ${JSON.stringify(row.application_stages || [])} ${JSON.stringify(row.exercises || [])} ${JSON.stringify(row.checks || [])} ${JSON.stringify(row.exercise || "")} ${JSON.stringify(row.required_review_evidence || "")} ${JSON.stringify(row.version || "")} ${JSON.stringify(row.correction || "")}`.toLowerCase().includes(query));
    const pages = Math.max(1, Math.ceil(filtered.length / state.sourceAudit.perPage));
    state.sourceAudit.page = Math.min(state.sourceAudit.page, pages - 1);
    const start = state.sourceAudit.page * state.sourceAudit.perPage;
    const visible = filtered.slice(start, start + state.sourceAudit.perPage);
    box.innerHTML = visible.length ? visible.map(row => {
      const exercise = typeof row.exercise === "string" ? row.exercise : row.exercise?.prompt || row.exercise?.description || row.exercise?.task;
      const review = typeof row.required_review_evidence === "string" ? row.required_review_evidence : row.required_review_evidence?.prompt || row.required_review_evidence?.description;
      const stageList = [...new Set([row.teaching_stage, ...list(row.application_stages)].filter(Boolean))];
      const loc = row.location || row.source_evidence;
      const evidence = row.source_evidence || {};
      const sourceLink = loc?.url && /^https?:\/\//i.test(loc.url) ? `<a href="${escapeHtml(loc.url)}" target="_blank" rel="noopener noreferrer">Open original source</a>` : loc?.pdf_page ? `<a href="/content/cplusplus.pdf#page=${encodeURIComponent(loc.pdf_page)}" target="_blank" rel="noopener noreferrer">Open PDF page ${escapeHtml(loc.pdf_page)}</a>` : "";
      const frozen = [evidence.retrieved_at ? `Retrieved ${evidence.retrieved_at}` : "", evidence.content_sha256 ? `SHA-256 ${evidence.content_sha256}` : "", row.authoring_state ? `Authoring ${row.authoring_state}` : ""].filter(Boolean).join(" · ");
      return `<article class="audit-result"><div><h3>${escapeHtml(row.title || row.id || "Source objective")} <span class="muted">· Stage ${escapeHtml(row.stage || "?")}</span></h3><p>${escapeHtml(row.description || "Objective text is unavailable.")}</p>${exercise ? `<div class="source-task-detail"><strong>Required exercise</strong><p>${escapeHtml(exercise)}</p></div>` : ""}${review ? `<div class="source-task-detail review-prompt"><strong>Required review evidence</strong><p>${escapeHtml(review)}</p></div>` : ""}${row.reconciliation_rationale ? `<details class="source-rationale"><summary>Concept mapping note</summary><p>${escapeHtml(row.reconciliation_rationale)}</p></details>` : ""}${frozen ? `<details class="source-rationale"><summary>Frozen source evidence</summary><p>${escapeHtml(frozen)}</p>${evidence.hash_basis ? `<p>${escapeHtml(evidence.hash_basis)}</p>` : ""}</details>` : ""}<div class="audit-location">${escapeHtml(row.id || "")} ${loc ? `· ${escapeHtml(typeof loc === "string" ? loc : JSON.stringify(loc))}` : ""} ${sourceLink ? `· ${sourceLink}` : ""}${stageList.length ? ` · applies ${escapeHtml(stageList.join(", "))}` : ""}</div><div class="exercise-ids">${[...list(row.exercises), ...list(row.checks), ...list(row.review_evidence)].map(x => `<span class="code-id">${escapeHtml(x)}</span>`).join("")}</div></div><button class="text-button" type="button" data-audit-stage="${escapeHtml(row.stage || "")}">Open stage</button></article>`;
    }).join("") : `<div class="empty-state">${state.sourceAudit.error ? `Could not load source objectives: ${escapeHtml(state.sourceAudit.error)} · use Refresh audit to retry.` : state.sourceAudit.loaded ? `No ${src === "riptutorial" ? "RIP Tutorial" : "LearnCpp"} objectives match this search.` : "Preparing the objective index…"}</div>`;
    $("#audit-page-label").textContent = `${filtered.length ? start + 1 : 0}–${Math.min(start + state.sourceAudit.perPage, filtered.length)} of ${filtered.length}`;
    $("#audit-previous").disabled = state.sourceAudit.page <= 0;
    $("#audit-next").disabled = state.sourceAudit.page >= pages - 1;
    $$("[data-audit-stage]", box).forEach(button => button.addEventListener("click", () => { if (button.dataset.auditStage) routeToStage(button.dataset.auditStage); }));
  }

  function createSearchIndex() {
    const items = [];
    for (const stage of state.stages) {
      items.push({ kind: "stage", stage: stage.id, title: stage.title || `Stage ${stage.id}`, subtitle: `${moduleName(stage)} · ${list(stage.concepts).join(", ")}` });
    }
    for (const row of state.readingsIndex) items.push({ kind: "reading", stage: row.stage, title: row.title || row.id || "Reading", subtitle: `${row.source || "Source"} · ${list(row.pages).length ? `pages ${list(row.pages).join(", ")}` : row.url || ""}` });
    state.searchItems = items;
  }
  function renderSearchResults(query) {
    const box = $("#search-results");
    if (!query.trim()) { box.innerHTML = `<p class="muted">Search by stage number, topic, or lesson title.</p>`; state.selectedSearch = 0; return; }
    const q = query.toLowerCase();
    const found = state.searchItems.filter(x => `${x.stage} ${x.title} ${x.subtitle}`.toLowerCase().includes(q)).slice(0, 60);
    if (!found.length) { box.innerHTML = `<div class="empty-state">No stages or indexed readings match “${escapeHtml(query)}”.</div>`; return; }
    state.selectedSearch = Math.min(state.selectedSearch, found.length - 1);
    box.innerHTML = found.map((item, index) => `<button class="search-result" type="button" role="option" aria-selected="${index === state.selectedSearch}" data-search-index="${index}" data-stage="${escapeHtml(item.stage)}"><span class="search-result-id">${escapeHtml(item.stage)}</span><span><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.subtitle)}</small></span></button>`).join("");
    $$(".search-result", box).forEach(button => button.addEventListener("click", () => { closeSearch(); routeToStage(button.dataset.stage, "readings"); }));
  }
  function openSearch() {
    const dialog = $("#search-dialog"); state.lastFocusedSearch = document.activeElement;
    dialog.showModal(); $("#global-search").value = ""; renderSearchResults(""); $("#global-search").focus();
  }
  function closeSearch() { const dialog = $("#search-dialog"); if (dialog.open) dialog.close(); state.lastFocusedSearch?.focus?.(); }
  function closeMobileMenu(restoreFocus = false) {
    const wasOpen = state.mobileMenuOpen;
    state.mobileMenuOpen = false; $("#course-sidebar").classList.remove("open"); $("#drawer-scrim").hidden = true; $("#mobile-menu-button").setAttribute("aria-expanded", "false"); $("#mobile-menu-button").setAttribute("aria-label", "Open course navigation");
    if (restoreFocus && wasOpen) $("#mobile-menu-button").focus();
  }
  function toggleMobileMenu() {
    state.mobileMenuOpen = !state.mobileMenuOpen;
    $("#course-sidebar").classList.toggle("open", state.mobileMenuOpen);
    $("#drawer-scrim").hidden = !state.mobileMenuOpen;
    $("#mobile-menu-button").setAttribute("aria-expanded", String(state.mobileMenuOpen));
    $("#mobile-menu-button").setAttribute("aria-label", state.mobileMenuOpen ? "Close course navigation" : "Open course navigation");
    if (state.mobileMenuOpen) $("#stage-search").focus();
  }

  async function initialize() {
    $("#stage-view").hidden = false; $("#audit-view").hidden = true;
    $("#stage-view").innerHTML = `<div class="loading-page"><span class="spinner" aria-hidden="true"></span><p>Connecting to the local course service…</p></div>`;
    try {
      const [course, progress, historyData] = await Promise.all([api("/api/course"), api("/api/progress").catch(() => null), api("/api/history").catch(() => null)]);
      state.course = course; state.stages = normalizedStages(course); state.stageById = new Map(state.stages.map(s => [s.id, s])); state.progress = progress; state.history = historyData;
      $("#course-name").textContent = course.title || "C++ server course"; $("#stage-total").textContent = String(state.stages.length);
      initBuildDirs(); refreshProgressSummary(); renderStageTree();
      const allReadings = list(course.reading_index || course.readings);
      state.readingsIndex = allReadings;
      createSearchIndex();
      const route = readRoute();
      if (route.view === "audit") await openAudit(route.source);
      else if (route.view === "document") {
        const last = localStorage.getItem("blocksmith:last-stage");
        await loadStage(state.stageById.has(last) ? last : state.stages[0]?.id, "lesson");
        await loadDocument(route.path, route.anchor);
      }
      else {
        const last = localStorage.getItem("blocksmith:last-stage");
        const id = state.stageById.has(route.id) ? route.id : state.stageById.has(last) ? last : state.stages[0]?.id;
        await loadStage(id, route.id ? route.tab : "lesson");
        if (!route.id) routeToStage(id, "lesson", true);
      }
      const sourceIndex = state.readingsIndex.length > 0;
      if (!sourceIndex) state.readingsIndex = [];
    } catch (error) { showFatal(error.message); }
  }

  function bindGlobalEvents() {
    $("#stage-search").addEventListener("input", event => renderStageTree(event.target.value));
    $("#global-search-trigger").addEventListener("click", openSearch);
    $("#close-search").addEventListener("click", closeSearch);
    $("#search-dialog").addEventListener("click", event => { if (event.target === event.currentTarget) closeSearch(); });
    $("#global-search").addEventListener("input", event => { state.selectedSearch = 0; renderSearchResults(event.target.value); });
    $("#global-search").addEventListener("keydown", event => {
      const results = $$(".search-result");
      if (event.key === "ArrowDown" && results.length) { event.preventDefault(); state.selectedSearch = (state.selectedSearch + 1) % results.length; results.forEach((r,i) => r.setAttribute("aria-selected", String(i === state.selectedSearch))); results[state.selectedSearch].scrollIntoView({ block: "nearest" }); }
      if (event.key === "ArrowUp" && results.length) { event.preventDefault(); state.selectedSearch = (state.selectedSearch - 1 + results.length) % results.length; results.forEach((r,i) => r.setAttribute("aria-selected", String(i === state.selectedSearch))); results[state.selectedSearch].scrollIntoView({ block: "nearest" }); }
      if (event.key === "Enter" && results.length) { event.preventDefault(); results[state.selectedSearch]?.click(); }
    });
    document.addEventListener("keydown", event => {
      const target = event.target;
      const typing = target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName));
      if (event.key === "/" && !typing && !$("#search-dialog").open) { event.preventDefault(); openSearch(); }
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); openSearch(); }
      if (event.key === "Escape" && state.mobileMenuOpen) closeMobileMenu(true);
    });
    $("#audit-link").addEventListener("click", () => openAudit("learncpp"));
    $("#refresh-data").addEventListener("click", async () => { await initialize(); toast("Course data refreshed."); });
    $("#run-stage").addEventListener("click", () => startJob("test", { stage: state.currentId }));
    $("#run-through").addEventListener("click", () => startJob("test", { stage: state.currentId, through: true }));
    $("#run-doctor").addEventListener("click", () => startJob("doctor"));
    $("#run-modernization").addEventListener("click", () => startJob("doctor", { modernization: true }));
    $("#run-audit").addEventListener("click", () => startJob("audit"));
    $("#cancel-job").addEventListener("click", cancelJob);
    $("#clear-output").addEventListener("click", () => { $("#job-output-section").hidden = true; $("#job-console code").textContent = ""; $("#job-cases").innerHTML = ""; $("#job-status").hidden = true; });
    $("#mobile-menu-button").addEventListener("click", toggleMobileMenu);
    $("#drawer-scrim").addEventListener("click", () => closeMobileMenu(true));
    window.addEventListener("hashchange", async () => {
      const route = readRoute();
      if (route.view === "audit") await openAudit(route.source);
      else if (route.view === "document") await loadDocument(route.path, route.anchor);
      else if (route.id && (state.currentDoc || route.id !== state.currentId || route.tab !== state.tab)) await loadStage(route.id, route.tab);
    });
    $("#build-dir").addEventListener("change", () => renderContext());
  }

  bindGlobalEvents();
  initialize();
})();
