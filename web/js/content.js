// Markdown, code blocks and diagrams (marked, DOMPurify, highlight.js, mermaid: all vendored).
import { $$, text } from "./lib.js";
import { h, Button, toast } from "./ui.js";

let mermaidReady = null;
function ensureMermaid() {
  if (window.mermaid) return Promise.resolve(window.mermaid);
  mermaidReady ||= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "/vendor/mermaid.js";
    s.onload = () => resolve(window.mermaid);
    s.onerror = () => reject(new Error("The local Mermaid library could not be loaded."));
    document.head.append(s);
  });
  return mermaidReady;
}

function headingIds(root) {
  const used = new Map();
  for (const hd of $$("h1,h2,h3,h4,h5,h6", root)) {
    if (hd.id) continue;
    const base = hd.textContent.trim().toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g, "")
      .replace(/[^\w\s-]/g, "").replace(/\s+/g, "-").replace(/-+/g, "-") || "section";
    const n = used.get(base) || 0; used.set(base, n + 1);
    hd.id = n ? `${base}-${n}` : base;
  }
}

function rewriteLinks(root, markdownPath) {
  for (const a of $$("a[href]", root)) {
    const href = a.getAttribute("href") || "";
    if (/^(https?:|mailto:|#|\/content\/)/i.test(href)) {
      if (/^https?:/i.test(href)) { a.target = "_blank"; a.rel = "noopener noreferrer"; }
      continue;
    }
    const [pathPart, fragment] = href.split("#", 2);
    if (!pathPart) continue;
    let rel;
    try { rel = decodeURIComponent(new URL(pathPart, new URL(`http://blocksmith.local/${markdownPath}`)).pathname.replace(/^\//, "")); } catch { continue; }
    if (!/^[a-zA-Z0-9._/-]+$/.test(rel) || rel.split("/").includes("..")) continue;
    const practice = markdownPath?.startsWith("course_data/project_lessons/") &&
      rel.match(/^course_data\/lessons\/(\d{2}[ab]?)\.md$/);
    if (practice && !fragment) a.href = `#/stage/${practice[1]}/${practice[1] === "66" ? "reflect" : "learn"}`;
    else if (rel.endsWith(".md")) a.href = `#/document/${encodeURIComponent(rel)}${fragment ? `?anchor=${encodeURIComponent(fragment)}` : ""}`;
    else { a.href = `/content/${rel.split("/").map(encodeURIComponent).join("/")}${fragment ? `#${encodeURI(fragment)}` : ""}`; a.target = "_blank"; a.rel = "noopener noreferrer"; }
  }
}

/** Wrap each fenced block in the design-system CodeBlock chrome (language label, copy). */
function decorateCode(root) {
  for (const pre of $$("pre", root)) {
    const code = pre.querySelector("code");
    if (!code || /language-mermaid|lang-mermaid/.test(code.className)) continue;
    if (window.hljs) { try { window.hljs.highlightElement(code); } catch { /* keep plain */ } }
    const lang = (code.className.match(/language-([\w+-]+)/) || [])[1] || "text";
    const copy = Button({ variant: "ghost", size: "sm", icon: "copy", label: "Copy", onClick: async () => {
      try { await navigator.clipboard.writeText(code.textContent); toast("Code copied."); } catch { toast("Could not copy the code.", true); }
    } });
    copy.setAttribute("aria-label", `Copy ${lang} code`);
    const wrap = h("div", { class: "bs-code md-code" }, h("div", { class: "bs-code-head" }, h("span", { class: "bs-code-name" }, lang), h("span", { class: "bs-code-tools" }, copy)));
    pre.replaceWith(wrap);
    pre.className = "bs-code-pre"; pre.tabIndex = 0;
    wrap.append(pre);
  }
}

export function renderMarkdown(markdown, markdownPath) {
  const target = h("div", { class: "markdown-body" });
  if (!window.marked || !window.DOMPurify) { target.append(h("pre", null, text(markdown, "No text was returned."))); return target; }
  const cleaned = text(markdown).replace(/^\*\*(?:State|Authoring state|Validation status):\*\*.*\n/gmi, "");
  target.innerHTML = window.DOMPurify.sanitize(window.marked.parse(cleaned, { gfm: true, breaks: false }), { USE_PROFILES: { html: true }, ADD_ATTR: ["class"] });
  headingIds(target); rewriteLinks(target, markdownPath); decorateCode(target);
  for (const table of $$("table", target)) {
    const wrap = h("div", { class: "md-table", tabindex: "0", role: "region", "aria-label": "Table; scroll to see all columns" });
    table.replaceWith(wrap); wrap.append(table);
  }
  return target;
}

export async function renderDiagrams(root) {
  const nodes = $$("pre code.language-mermaid, pre code.lang-mermaid", root);
  if (!nodes.length) return;
  const blocks = [];
  try {
    const mermaid = await ensureMermaid();
    const dark = document.documentElement.dataset.theme !== "light";
    mermaid.initialize({ startOnLoad: false, securityLevel: "strict", suppressErrorRendering: true, theme: dark ? "dark" : "default", htmlLabels: false, flowchart: { htmlLabels: false } });
    for (const code of nodes) {
      const block = h("div", { class: "mermaid", tabindex: "0", role: "region", "aria-label": "Diagram; scroll horizontally to inspect all nodes" });
      block.textContent = code.textContent;
      code.closest("pre")?.replaceWith(block);
      blocks.push(block);
    }
    await mermaid.run({ nodes: blocks });
    for (const b of blocks) {
      const svg = b.querySelector("svg");
      if (svg && window.DOMPurify) b.innerHTML = window.DOMPurify.sanitize(svg.outerHTML, { USE_PROFILES: { svg: true, svgFilters: true } });
    }
  } catch (error) {
    for (const b of blocks) b.after(h("p", { class: "muted" }, `Diagram could not render: ${error.message}`));
  }
}
