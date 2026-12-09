// Document reader and source audit.
import { $, state, list, api, actions, routeHref } from "./lib.js";
import { h, Icon, Button, Card, Callout, EmptyState, Skeleton, Segmented, Field, Stat } from "./ui.js";
import { renderMarkdown, renderDiagrams } from "./content.js";

function loadingBlock(label) {
  return h("div", { class: "loading-block", role: "status" }, h("p", { class: "muted" }, label), Skeleton(4));
}
function errorBlock(title, message, retry) {
  return h("div", { class: "narrow" }, Callout({ tone: "danger", title }, message), retry && h("div", { class: "mt" }, Button({ variant: "secondary", icon: "refresh", label: "Try again", onClick: retry })));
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
        h("div", { class: "badge-row" }, stages.map(s => {
          const milestone = state.projectCourse?.milestone_by_lab?.[s];
          return milestone ? h("a", { class: "bs-badge bs-badge-accent", href: `#/project/${milestone}/lab/${s}` }, `Server lab ${s}`) : null;
        }), link),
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
