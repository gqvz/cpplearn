// Data model, API client and small helpers shared by every view. No build step.

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
export const list = value => Array.isArray(value) ? value : value == null ? [] : [value];
export const text = (value, fallback = "") => value == null || value === "" ? fallback : String(value);
export const prefersReducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* unavailable */ } },
};

export const state = {
  course: null, projectCourse: null, stageById: new Map(), readingsIndex: [],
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

/** API status string -> design-system status key + optional label override. */
export function statusKey(value) {
  const raw = (typeof value === "string" ? value : value?.status) || "not-run";
  const map = {
    passed: "passed", failed: "failed", missing: "failed", stale: "stale", unsupported: "unsupported",
    "not-run": "notrun", "not-required": "na", skipped: "na", na: "na", running: "running", queued: "running",
    cancelled: "cancelled", review: "progress", progress: "progress", focused: "progress",
    blocked: "progress", self: "self", "self-reported": "self",
  };
  return map[raw] || "notrun";
}
export function statusLabelOverride(value) {
  if (value === "focused") return "Focused check passed";
  if (value === "blocked") return "Earlier milestone needs attention";
  const raw = (typeof value === "string" ? value : value?.status) || "";
  return ({ missing: "Missing", queued: "Queued", skipped: "Skipped", review: "Partly passed" })[raw] || undefined;
}

export function flattenCases(value, out = [], prefix = "") {
  if (!value) return out;
  if (Array.isArray(value)) {
    value.forEach((x, i) => flattenCases(x, out, prefix || (x?.stage ? `Stage ${x.stage}` : `Result ${i + 1}`)));
    return out;
  }
  if (typeof value !== "object") return out;
  const aggregate = ["milestones", "checks", "cases"].some(key => Array.isArray(value[key]) && value[key].length);
  if (typeof value.status === "string" && (value.name || prefix) && !aggregate) {
    out.push({ ...value, name: value.name ? `${prefix ? prefix + " · " : ""}${value.name}` : prefix });
  }
  for (const [key, child] of Object.entries(value)) {
    if (child && typeof child === "object" && key !== "details") {
      const label = ["data", "milestones", "checks", "cases"].includes(key)
        ? [prefix, key === "cases" && value.name].filter(Boolean).join(" · ")
        : [prefix, key].filter(Boolean).join(" · ");
      flattenCases(child, out, label);
    }
  }
  return out;
}

export const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
export const modKey = isMac ? "⌘" : "Ctrl";
export const runShortcut = `${modKey} ↵`;

/** Late-bound callbacks set by main.js so views never import the shell (avoids cycles). */
export const actions = {};
export const routeHref = {
  document: (path, anchor = "") => `#/document/${encodeURIComponent(path)}${anchor ? `?anchor=${encodeURIComponent(anchor)}` : ""}`,
  audit: (source = "learncpp") => `#/audit/${source}`,
  documents: () => "#/documents",
};
