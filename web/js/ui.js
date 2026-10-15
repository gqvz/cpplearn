// Vanilla DOM implementations of the Blocksmith design-system components.
// Class names come from css/components.css (the exported design system bundle).
import { statusKey, statusLabelOverride } from "./lib.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const SVG_TAGS = new Set(["svg", "path", "circle", "rect", "g", "filter", "feTurbulence", "feColorMatrix", "polyline", "line"]);

/** h(tag, props, ...children). Strings become text nodes (never HTML). */
export function h(tag, props, ...children) {
  const el = SVG_TAGS.has(tag) ? document.createElementNS(SVG_NS, tag) : document.createElement(tag);
  if (props) {
    for (const [key, value] of Object.entries(props)) {
      if (value == null || value === false) continue;
      if (key === "class") el.setAttribute("class", value);
      else if (key === "text") el.textContent = value;
      else if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2).toLowerCase(), value);
      else if (key === "value" || key === "checked" || key === "disabled" || key === "hidden" || key === "open") el[key] = value;
      else el.setAttribute(key, value === true ? "" : String(value));
    }
  }
  add(el, children);
  return el;
}
export function add(el, children) {
  for (const child of children.flat(Infinity)) {
    if (child == null || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}
export const cx = (...names) => names.filter(Boolean).join(" ");
export function clear(el) { el.replaceChildren(); return el; }

// ---- Icon ------------------------------------------------------------------
const C = (cx_, cy, r) => ["circle", { cx: cx_, cy, r }];
const R = (x, y, width, height, rx) => ["rect", { x, y, width, height, rx }];
const ICONS = {
  check: ["M20 6 9 17l-5-5"], x: ["M18 6 6 18", "M6 6l12 12"], plus: ["M5 12h14", "M12 5v14"], minus: ["M5 12h14"],
  play: ["m6 3 14 9-14 9Z"], stop: [R(6, 6, 12, 12, 2)], search: [C(11, 11, 8), "m21 21-4.3-4.3"],
  "chevron-right": ["m9 18 6-6-6-6"], "chevron-down": ["m6 9 6 6 6-6"], "arrow-right": ["M5 12h14", "m12 5 7 7-7 7"],
  "arrow-left": ["M19 12H5", "m12 19-7-7 7-7"],
  "arrow-up-right": ["M7 7h10v10", "M7 17 17 7"],
  copy: [R(9, 9, 13, 13, 2), "M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"],
  terminal: ["m4 17 6-6-6-6", "M12 19h8"],
  alert: ["m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3", "M12 9v4", "M12 17h.01"],
  refresh: ["M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8", "M21 3v5h-5", "M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16", "M8 16H3v5"],
  circle: [C(12, 12, 9)], "circle-half": [C(12, 12, 9), ["path", { d: "M12 3a9 9 0 0 1 0 18Z", fill: "currentColor" }]],
  "circle-check": [C(12, 12, 9), "m9 12 2 2 4-4"], "circle-x": [C(12, 12, 9), "m15 9-6 6", "m9 9 6 6"],
  "circle-alert": [C(12, 12, 9), "M12 8v4", "M12 16h.01"],
  diamond: ["M2.7 10.3a2.41 2.41 0 0 0 0 3.41l7.59 7.59a2.41 2.41 0 0 0 3.41 0l7.59-7.59a2.41 2.41 0 0 0 0-3.41l-7.59-7.59a2.41 2.41 0 0 0-3.41 0Z"],
  pencil: ["M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"],
  book: ["M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"],
  "file-code": ["M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z", "M14 2v6h6", "m10 13-2 2 2 2", "m14 17 2-2-2-2"],
  "list-checks": ["m3 17 2 2 4-4", "m3 7 2 2 4-4", "M13 6h8", "M13 12h8", "M13 18h8"],
  history: ["M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8", "M3 3v5h5", "M12 7v5l4 2"],
  lightbulb: ["M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5", "M9 18h6", "M10 22h4"],
  "panel-left": [R(3, 3, 18, 18, 2), "M9 3v18"],
  sun: [C(12, 12, 4), "M12 2v2", "M12 20v2", "m4.93 4.93 1.41 1.41", "m17.66 17.66 1.41 1.41", "M2 12h2", "M20 12h2", "m6.34 17.66-1.41 1.41", "m19.07 4.93-1.41 1.41"],
  moon: ["M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"], clock: [C(12, 12, 9), "M12 6v6l4 2"],
  folder: ["M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"],
  "external-link": ["M15 3h6v6", "M10 14 21 3", "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"],
  info: [C(12, 12, 9), "M12 16v-4", "M12 8h.01"], loader: ["M21 12a9 9 0 1 1-6.22-8.56"],
  wrench: ["M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"],
  "layout-grid": [R(3, 3, 7, 7, 1), R(14, 3, 7, 7, 1), R(14, 14, 7, 7, 1), R(3, 14, 7, 7, 1)],
  "bar-chart": ["M12 20V10", "M18 20V4", "M6 20v-4"], lock: [R(3, 11, 18, 11, 2), "M7 11V7a5 5 0 0 1 10 0v4"],
  more: [C(5, 12, 1), C(12, 12, 1), C(19, 12, 1)], menu: ["M4 6h16", "M4 12h16", "M4 18h16"],
};
export function Icon(name, size = 16, className) {
  const nodes = ICONS[name] || [];
  const svg = h("svg", { class: cx("bs-icon", className), width: size, height: size, viewBox: "0 0 24 24", fill: "none",
    stroke: "currentColor", "stroke-width": 1.75, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false" });
  for (const n of nodes) svg.append(typeof n === "string" ? h("path", { d: n }) : h(n[0], n[1]));
  return svg;
}

// ---- Actions ---------------------------------------------------------------
export function Kbd(label, inverse) { return h("kbd", { class: cx("bs-kbd", inverse && "bs-kbd-inverse") }, label); }

/** opts: variant, size, icon, iconOnly, label, kbd, loading, disabled, href, onClick, ariaLabel, title, id, attrs */
export function Button(opts = {}) {
  const { variant = "secondary", size = "md", icon, iconOnly, label, kbd, loading, disabled, href, onClick, ariaLabel, title, id, attrs } = opts;
  const isz = size === "sm" ? 14 : 16;
  const kids = [];
  if (loading) kids.push(Icon("loader", isz, "bs-spin")); else if (icon) kids.push(Icon(icon, isz));
  if (!iconOnly && label != null) kids.push(h("span", null, label));
  if (kbd && !iconOnly) kids.push(Kbd(kbd, variant === "primary"));
  const props = {
    id, class: cx("bs-btn", `bs-btn-${variant}`, `bs-btn-${size}`, iconOnly && "bs-btn-icon", loading && "bs-btn-loading", opts.className),
    "aria-label": ariaLabel || (iconOnly ? label : undefined), title, onclick: onClick, ...attrs,
  };
  if (href) return h("a", { ...props, href }, kids);
  return h("button", { ...props, type: "button", disabled: disabled || loading, "aria-busy": loading ? "true" : undefined }, kids);
}

// ---- Status ----------------------------------------------------------------
const STATUS = {
  passed: ["Passed", "circle-check", "success"], failed: ["Failed", "circle-x", "danger"], stale: ["Stale", "refresh", "warning"],
  self: ["Self-reported", "pencil", "info"], unsupported: ["Unsupported", "diamond", "neutral"], notrun: ["Not run", "circle", "neutral"],
  progress: ["In progress", "circle-half", "accent"], na: ["Not applicable", "minus", "neutral"],
  running: ["Running", "loader", "accent", true], cancelled: ["Cancelled", "stop", "neutral"],
};
/** Status from an API value or a design key. variant: badge (default) | text | glyph */
export function Status(value, { variant = "badge", label, size } = {}) {
  const key = STATUS[value] ? value : statusKey(value);
  const [defLabel, icon, tone, spin] = STATUS[key];
  const text = label || statusLabelOverride(value) || defLabel;
  if (variant === "glyph") return h("span", { class: cx("bs-glyph", `bs-tone-${tone}`) }, Icon(icon, size || 16, spin && "bs-spin"), h("span", { class: "bs-sr" }, text));
  if (variant === "text") return h("span", { class: cx("bs-status-text", `bs-tone-${tone}`) }, Icon(icon, 16, spin && "bs-spin"), text);
  return h("span", { class: cx("bs-badge", tone !== "neutral" && `bs-badge-${tone}`, size === "sm" && "bs-badge-sm") }, Icon(icon, 12, spin && "bs-spin"), text);
}
export function Badge(label, { tone = "neutral", icon, size } = {}) {
  return h("span", { class: cx("bs-badge", tone !== "neutral" && `bs-badge-${tone}`, size === "sm" && "bs-badge-sm") }, icon && Icon(icon, 12), label);
}

// ---- Progress --------------------------------------------------------------
export function ProgressRing(value, { size = 28, stroke = 4, label, showLabel = false, ariaLabel = "Progress" } = {}) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, v = Math.max(0, Math.min(100, value));
  const arc = h("circle", { class: "bs-ring-arc", cx: size / 2, cy: size / 2, r, fill: "none", "stroke-width": stroke, "stroke-linecap": "round",
    "stroke-dasharray": c, "stroke-dashoffset": c });
  requestAnimationFrame(() => arc.setAttribute("stroke-dashoffset", String(c * (1 - v / 100))));
  return h("span", { class: "bs-ring", style: `width:${size}px;height:${size}px`, role: "img", "aria-label": `${ariaLabel}: ${Math.round(v)} percent` },
    h("svg", { width: size, height: size, viewBox: `0 0 ${size} ${size}`, "aria-hidden": "true" },
      h("circle", { class: "bs-ring-track", cx: size / 2, cy: size / 2, r, fill: "none", "stroke-width": stroke }), arc),
    showLabel ? h("span", { class: "bs-ring-label" }, label ?? `${Math.round(v)}%`) : null);
}
export function Progress(value, { label, valueText, tone = "accent" } = {}) {
  const v = Math.max(0, Math.min(100, value));
  const fill = h("div", { class: "bs-progress-fill", style: "width:0%" });
  requestAnimationFrame(() => { fill.style.width = `${v}%`; });
  return h("div", { class: cx("bs-progress", tone !== "accent" && `bs-progress-${tone}`) },
    h("div", { class: "bs-progress-top" }, h("span", null, label), h("span", { class: "bs-progress-value" }, valueText ?? `${Math.round(v)}%`)),
    h("div", { class: "bs-progress-track", role: "progressbar", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": Math.round(v), "aria-label": label }, fill));
}

// ---- Surfaces --------------------------------------------------------------
export function Card({ title, description, action, pad, as = "section", titleAs = "h2", className, id } = {}, ...children) {
  const head = title || action ? h("header", { class: "bs-card-head" },
    h("div", { style: "min-width:0" }, title && h(titleAs, { class: "bs-card-title" }, title), description && h("p", { class: "bs-card-desc" }, description)), action) : null;
  return h(as, { id, class: cx("bs-card", pad && pad !== "md" && `bs-card-pad-${pad}`, className) }, head, h("div", { class: "bs-card-body" }, children));
}
let discId = 0;
export function Disclosure({ title, summary, open = false, onToggle } = {}, ...children) {
  const n = ++discId;
  const root = h("div", { class: "bs-disc", "data-open": String(open) });
  const head = h("button", { class: "bs-disc-head", type: "button", "aria-expanded": String(open), "aria-controls": `disc-${n}`,
    onclick: () => {
      const next = root.dataset.open !== "true";
      root.dataset.open = String(next); head.setAttribute("aria-expanded", String(next)); body.toggleAttribute("inert", !next);
      onToggle?.(next);
    } },
    h("span", { class: "bs-disc-chev" }, Icon("chevron-right", 16)), h("span", { class: "bs-disc-title" }, title), summary && h("span", { class: "bs-disc-sum" }, summary));
  const body = h("div", { class: "bs-disc-body", id: `disc-${n}` }, h("div", { class: "bs-disc-inner" }, h("div", { class: "bs-disc-content" }, children)));
  if (!open) body.setAttribute("inert", "");
  root.append(head, body);
  return root;
}
export function Callout({ tone = "info", title, icon } = {}, ...children) {
  const iconName = icon || ({ info: "info", success: "circle-check", warning: "alert", danger: "circle-alert" })[tone] || "info";
  return h("div", { class: cx("bs-callout", `bs-callout-${tone}`), role: tone === "danger" ? "alert" : undefined },
    h("span", { class: `bs-tone-${tone}` }, Icon(iconName, 16)),
    h("div", { class: "bs-callout-body" }, title && h("p", { class: "bs-callout-title" }, title), children.length ? h("div", null, children) : null));
}
export function EmptyState({ title, description, icon = "circle" } = {}, ...children) {
  return h("div", { class: "bs-empty" }, h("span", { class: "bs-empty-icon" }, Icon(icon, 24)), h("h3", { class: "bs-empty-title" }, title),
    description && h("p", { class: "bs-empty-desc" }, description), children);
}
export function Skeleton(lines = 3) {
  return h("div", { class: "bs-skel", "aria-hidden": "true" }, Array.from({ length: lines }, (_, i) => h("div", { class: "bs-skel-line", style: `width:${i === lines - 1 ? 60 : 100}%` })));
}

// ---- Navigation ------------------------------------------------------------
/** Accessible tabs: roving tabindex + arrow keys. items: [{value,label,num,count}] */
export function Tabs({ items, value, label, onChange, idPrefix = "tab", variant }) {
  const root = h("div", { class: cx("bs-tabs", variant === "line" && "bs-tabs-line"), role: "tablist", "aria-label": label });
  const buttons = items.map(it => h("button", { class: cx("bs-tab", it.value === value && "bs-tab-on"), role: "tab", type: "button",
    id: `${idPrefix}-${it.value}`, "aria-selected": String(it.value === value), "aria-controls": `${idPrefix}-panel`, tabindex: it.value === value ? "0" : "-1",
    "data-tab": it.value,
    onclick: () => onChange(it.value),
    onkeydown: ev => {
      const i = items.findIndex(x => x.value === it.value);
      let n = -1;
      if (ev.key === "ArrowRight") n = (i + 1) % items.length; else if (ev.key === "ArrowLeft") n = (i - 1 + items.length) % items.length;
      else if (ev.key === "Home") n = 0; else if (ev.key === "End") n = items.length - 1;
      if (n >= 0) { ev.preventDefault(); onChange(items[n].value); requestAnimationFrame(() => document.getElementById(`${idPrefix}-${items[n].value}`)?.focus()); }
    } },
    it.num != null && h("span", { class: "bs-tab-num" }, it.num), it.label, it.count ? h("span", { class: "bs-tab-count" }, it.count) : null));
  root.append(...buttons);
  return root;
}
export function Segmented({ items, value, label, onChange }) {
  return h("div", { class: "bs-seg", role: "radiogroup", "aria-label": label }, items.map(it => h("button", { class: "bs-seg-item", type: "button", role: "radio",
    "aria-checked": String(it.value === value), onclick: () => onChange(it.value) }, it.label)));
}

// ---- Data / code -----------------------------------------------------------
export function Stat({ label, value, unit, context, badge, badgeTone } = {}, ...children) {
  return h("div", { class: "bs-stat" },
    h("div", { class: "bs-stat-top" }, h("span", null, label), badge && Badge(badge, { tone: badgeTone, size: "sm" })),
    h("div", { class: "bs-stat-value" }, String(value), unit && h("span", { class: "bs-stat-unit" }, unit)),
    (context || children.length) ? h("div", { class: "bs-stat-foot" }, h("span", null, context), children) : null);
}
export function DataTable({ columns, rows, caption }) {
  const head = h("tr", null, columns.map(c => h("th", { scope: "col", class: c.align === "right" ? "bs-r" : undefined }, c.label)));
  const body = rows.map(r => h("tr", null, columns.map(c => {
    const v = r[c.key];
    const td = h("td", { class: cx(c.align === "right" && "bs-r", c.mono && "bs-mono", c.strong && "bs-strong") });
    if (c.type === "status") td.append(Status(v, { variant: "text" })); else if (v instanceof Node) td.append(v); else td.append(String(v ?? ""));
    return td;
  })));
  return h("div", { class: "bs-table-wrap", tabindex: "0", role: "region", "aria-label": caption },
    h("table", { class: "bs-table" }, h("caption", null, caption), h("thead", null, head), h("tbody", null, body)));
}

export function Field({ label, id, value = "", placeholder, hint, error, multiline, rows = 4, maxLength, icon, name, type = "text", required, minLength, oninput }) {
  const input = h(multiline ? "textarea" : "input", { class: "bs-input", id, name, placeholder, rows: multiline ? rows : undefined, type: multiline ? undefined : type,
    maxlength: maxLength, minlength: minLength, required, "aria-invalid": error ? "true" : undefined, "aria-describedby": `${id}-note`, value, oninput });
  if (!multiline) input.value = value;
  return h("div", { class: "bs-field" }, h("label", { class: "bs-label", for: id }, label),
    h("div", { class: cx("bs-input-wrap", error && "bs-input-wrap-error", multiline && "bs-input-multi") }, icon && Icon(icon, 16), input),
    h("div", { class: "bs-field-foot", id: `${id}-note` }, h("span", { class: error ? "bs-field-error" : undefined }, error || hint || "")));
}
export function Switch({ label, checked, onChange }) {
  const btn = h("button", { class: "bs-switch", type: "button", role: "switch", "aria-checked": String(!!checked),
    onclick: () => { const next = btn.getAttribute("aria-checked") !== "true"; btn.setAttribute("aria-checked", String(next)); onChange?.(next); } },
    h("span", { class: "bs-switch-track" }, h("span", { class: "bs-switch-thumb" })), label);
  return btn;
}

export function Brand(name = "blocksmith") {
  return h("span", { class: "bs-brand" }, h("svg", { width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", "aria-hidden": "true" },
    h("rect", { x: 3.5, y: 3.5, width: 11, height: 11, rx: 3, stroke: "currentColor", "stroke-width": 1.75 }),
    h("rect", { x: 9.5, y: 9.5, width: 11, height: 11, rx: 3, fill: "var(--accent)" })), name);
}
export function Backdrop(variant) {
  return h("div", { class: cx("bs-backdrop", variant && `bs-backdrop-${variant}`), "aria-hidden": "true" },
    h("svg", { class: "bs-grain", xmlns: SVG_NS }, h("filter", { id: "bs-grain-filter" },
      h("feTurbulence", { type: "fractalNoise", baseFrequency: "0.85", numOctaves: "2", stitchTiles: "stitch" }),
      h("feColorMatrix", { type: "saturate", values: "0" })), h("rect", { width: "100%", height: "100%", filter: "url(#bs-grain-filter)" })));
}

// ---- Toast / live region ---------------------------------------------------
export function toast(message, isError = false) {
  const region = document.getElementById("toast-region");
  if (!region) return;
  const node = h("div", { class: cx("app-toast", isError && "app-toast-error"), role: isError ? "alert" : "status" }, Icon(isError ? "circle-alert" : "circle-check", 16), message);
  region.append(node);
  setTimeout(() => node.remove(), isError ? 7000 : 3500);
}
export function announce(message) {
  const live = document.getElementById("live-region");
  if (!live) return;
  live.textContent = "";
  requestAnimationFrame(() => { live.textContent = message; });
}
export async function copyText(value, okMessage = "Copied to the clipboard.") {
  try { await navigator.clipboard.writeText(value); toast(okMessage); return; } catch { /* fall back */ }
  const area = h("textarea", { "aria-hidden": "true", style: "position:fixed;opacity:0;top:0" });
  area.value = value; document.body.append(area); area.select();
  try { document.execCommand("copy"); toast(okMessage); } catch { toast("Could not copy. Select the text and copy it manually.", true); }
  area.remove();
}

export function ActivityBars({ values, labels, activeIndex, ariaLabel }) {
  const max = Math.max(1, ...values);
  return h("div", { class: "bs-actbars", role: "img", "aria-label": ariaLabel }, values.map((v, i) => h("div", { class: cx("bs-actbar", i === activeIndex && "bs-actbar-on"), "data-activity": v, title: `${labels[i]}: ${v}` },
    h("div", { class: "bs-actbar-track" }, h("div", { class: "bs-actbar-fill", style: `height:${v ? Math.max(6, v / max * 100) : 0}%` })),
    h("span", { class: "bs-actbar-label", "aria-hidden": "true" }, labels[i].slice(-2)))));
}
/** Right-hand tool column: always visible and sticky when wide; a collapsible strip above content when narrow. */
export function ToolsAside({ label, summary, collapsed = true }, ...children) {
  const root = h("aside", { class: cx("tools side-stack", collapsed && "is-collapsed"), "aria-label": label });
  const body = h("div", { class: "tools-body", id: `tools-${++discId}` }, children);
  const btn = h("button", { class: "bs-btn bs-btn-secondary bs-btn-md tools-toggle", type: "button", "aria-expanded": String(!collapsed), "aria-controls": body.id,
    onclick: () => { const c = root.classList.toggle("is-collapsed"); btn.setAttribute("aria-expanded", String(!c)); } },
    h("span", null, `${label}: ${summary}`), Icon("chevron-down", 16));
  root.append(btn, body);
  return root;
}
