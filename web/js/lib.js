// Data model, API client and small helpers shared by every view. No build step.

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
export const list = value => Array.isArray(value) ? value : value == null ? [] : [value];
export const text = (value, fallback = "") => value == null || value === "" ? fallback : String(value);
export const idNumber = id => Number.parseInt(String(id).match(/^\d+/)?.[0] || "0", 10);
export const prefersReducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* unavailable */ } },
};

export const state = {
  course: null, stages: [], stageById: new Map(), currentId: null, stage: null, sources: null,
  progress: null, history: null, stats: null, readingsIndex: [],
  job: null, lastJob: null, jobCaseVisible: 80,
};

export async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const method = (options.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    headers.set("Content-Type", "application/json");
    if (state.course?.csrf_token) headers.set("X-Blocksmith-CSRF", state.course.csrf_token);
  }
  let response;
  try {
    response = await fetch(path, { ...options, headers, credentials: "same-origin", cache: "no-store" });
  } catch (error) {
    throw new Error(`The local course service is unavailable. Start it with python3 -m blocksmith. ${error.message || ""}`.trim());
  }
  const type = response.headers.get("content-type") || "";
  const body = type.includes("application/json") ? await response.json().catch(() => ({})) : await response.text();
  if (!response.ok) {
    const message = typeof body === "string" ? body : body.error || body.message || body.detail;
    throw new Error(message || `Request failed (${response.status}).`);
  }
  return body;
}

/** All source-objective pages for one stage. */
export async function fetchStageSources(id) {
  const all = { stage: id, objectives: [], reviews: [] };
  let offset = 0;
  for (;;) {
    const page = await api(`/api/stages/${encodeURIComponent(id)}/sources?offset=${offset}&limit=200`);
    all.objectives.push(...list(page.objectives));
    all.reviews.push(...list(page.reviews));
    if (page.next_offset == null) break;
    if (page.next_offset <= offset) throw new Error("Source objective pagination did not advance.");
    offset = page.next_offset;
  }
  return all;
}

// ---- status model ----------------------------------------------------------
export const AUTO_CATEGORIES = ["lab", "compile", "unit", "wire"];
export const CATEGORY_LABELS = { lab: "Companion lab", compile: "Compile probes", unit: "Unit and offline", wire: "Wire checks", review: "Learner review", client: "Real client" };

/** API status string -> design-system status key + optional label override. */
export function statusKey(value) {
  const raw = (typeof value === "string" ? value : value?.status) || "not-run";
  const map = {
    passed: "passed", failed: "failed", missing: "failed", stale: "stale", unsupported: "unsupported",
    "not-run": "notrun", "not-required": "na", skipped: "na", na: "na", running: "running", queued: "running",
    cancelled: "cancelled", review: "progress", progress: "progress", self: "self", "self-reported": "self",
  };
  return map[raw] || "notrun";
}
export function statusLabelOverride(value) {
  const raw = (typeof value === "string" ? value : value?.status) || "";
  return ({ missing: "Missing", queued: "Queued", skipped: "Skipped", review: "Partly passed" })[raw] || undefined;
}

const FALLBACK_MODULES = [
  [1, 6, "Foundations"], [7, 12, "First networking milestone"], [13, 18, "Ownership and interfaces"],
  [19, 26, "Login and terrain"], [27, 32, "Playable multiplayer"], [33, 38, "Runtime abstraction"],
  [39, 46, "Generic programming"], [47, 54, "Concurrency"], [55, 60, "Performance and resilience"],
  [61, 66, "Coverage completion"],
];
export function moduleName(stage) {
  if (stage.module) return typeof stage.module === "string" ? stage.module : stage.module.title || stage.module.name;
  if (stage.category) return typeof stage.category === "string" ? stage.category : stage.category.title;
  const n = idNumber(stage.id);
  return FALLBACK_MODULES.find(([a, b]) => n >= a && n <= b)?.[2] || "Course stages";
}
export function normalizedStages(course) {
  const raw = list(course.stages);
  const byId = new Map(raw.map(s => [String(s.id), s]));
  const order = list(course.stage_order).map(i => typeof i === "string" ? i : i.id);
  const ids = order.length ? order : raw.map(s => String(s.id));
  return ids.map(id => ({ ...(byId.get(String(id)) || { id: String(id) }), id: String(id) }));
}
export function progressRow(id) {
  return list(state.progress?.stages).find(r => String(r.id || r.stage) === String(id)) || {};
}
export function requiredCategories(id, row = progressRow(id)) {
  const stage = state.stageById.get(String(id));
  const explicit = list(row?.required_categories || stage?.required_categories).map(i => typeof i === "string" ? i : i.id || i.key).filter(Boolean);
  return explicit.length ? explicit : AUTO_CATEGORIES;
}
const rawName = v => (typeof v === "string" ? v : v?.status) || "not-run";
/** Aggregate automated result for a stage. Self-reported categories never count. */
export function stageStatus(id) {
  const row = progressRow(id);
  const values = requiredCategories(id, row).map(k => row?.[k]).filter(v => v != null).map(rawName);
  if (!values.length) return "not-run";
  for (const bad of ["failed", "missing", "stale", "unsupported"]) if (values.includes(bad)) return bad;
  const req = values.filter(v => v !== "not-required");
  if (req.length && req.every(v => v === "passed")) return "passed";
  if (req.some(v => v === "passed")) return "review";
  return "not-run";
}
export function categoryStatus(id, key) {
  const row = progressRow(id);
  const required = key === "review" || key === "client" || requiredCategories(id, row).includes(key);
  return required ? rawName(row?.[key]) : "not-required";
}
export function passedCount() { return state.stages.filter(s => stageStatus(s.id) === "passed").length; }
export function staleCount() { return state.stages.filter(s => stageStatus(s.id) === "stale").length; }

export function flattenCases(value, out = [], prefix = "") {
  if (!value) return out;
  if (Array.isArray(value)) { value.forEach((x, i) => flattenCases(x, out, x?.stage ? `Stage ${x.stage}` : prefix || `Result ${i + 1}`)); return out; }
  if (typeof value !== "object") return out;
  const aggregate = Array.isArray(value.cases) && value.cases.length > 0;   // children carry the detail
  if (typeof value.status === "string" && (value.name || prefix) && !aggregate) {
    out.push({ ...value, name: value.name ? `${prefix ? prefix + " · " : ""}${value.name}` : prefix });
  }
  for (const [key, child] of Object.entries(value)) {
    if (child && typeof child === "object" && key !== "details") {
      const label = ["data", "cases"].includes(key) ? prefix : [prefix, CATEGORY_LABELS[key] || key].filter(Boolean).join(" · ");
      flattenCases(child, out, label);
    }
  }
  return out;
}

export function stageFiles(stage) {
  const files = [];
  if (stage?.id) files.push({ label: "Lab", path: `learner/labs/${stage.id}.cpp` });
  for (const check of list(stage?.contracts?.compile)) {
    if (check.file) files.push({ label: check.name || "Investigation", path: `learner/investigations/${stage.id}/${check.file}` });
  }
  return files;
}

export function historyRows(stageId) {
  const runs = list(state.history?.runs || state.history?.history?.runs);
  return stageId == null ? runs : runs.filter(r => String(r.stage) === String(stageId));
}

export const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
export const modKey = isMac ? "⌘" : "Ctrl";
export const runShortcut = `${modKey} ↵`;

/** Late-bound callbacks set by main.js so views never import the shell (avoids cycles). */
export const actions = {};
export const routeHref = {
  stage: (id, tab = "learn") => `#/stage/${encodeURIComponent(id)}/${encodeURIComponent(tab)}`,
  document: (path, anchor = "") => `#/document/${encodeURIComponent(path)}${anchor ? `?anchor=${encodeURIComponent(anchor)}` : ""}`,
  audit: (source = "learncpp") => `#/audit/${source}`,
  overview: () => "#/overview",
  documents: () => "#/documents",
};
export const TAB_ALIASES = { lesson: "learn", readings: "read", exercises: "build", hints: "build", checks: "check", history: "check", evidence: "reflect" };
export const TABS = ["learn", "read", "build", "check", "reflect"];
export function normalizeTab(tab) { const t = TAB_ALIASES[tab] || tab; return TABS.includes(t) ? t : "learn"; }
