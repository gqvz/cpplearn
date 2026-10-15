# Web UI design decisions

Record of the decisions behind the current web UI (`web/`). For usage see
[WEB_UI.md](WEB_UI.md); for the API see [web/API.md](web/API.md). The visual
source of truth is the Blocksmith design system (tokens and components).

## Constraints

- The server is Python standard library and serves static files only with the
  suffixes `.html .js .css .svg .png .jpg .webp .ico .woff .woff2 .ttf .map`.
- The browser never edits C++ (CLion is the editor) and the API never exposes
  learner source. The UI offers path and CLion-command copy instead.
- Offline after dependency setup: all libraries and fonts are vendored.

## Decisions

1. **No build step.** Plain ES modules in `web/js/`, CSS custom properties,
   vendored marked, DOMPurify, highlight.js, Mermaid and Geist. A bundler would
   add a Node requirement for learners, which the course avoids.
2. **Design system as the contract.** `css/tokens.css` and `css/components.css`
   are exported from the Blocksmith design system unchanged; `ui.js`
   re-implements each component in vanilla DOM with the same class names.
3. **Information architecture.** Rail of 80 stages grouped by module, one stage
   page with five sections (Learn, Read, Build, Check, Reflect), a run bar
   docked under the content, and a results panel (results and history). Hints
   live with the stage tools rather than in a tab. Old route names are aliased.
4. **Honest status.** Eight statuses, each with a glyph and a word, never colour
   alone. Self-reported review and client evidence is labelled and never counted
   as an automated pass. Stale and unsupported are distinct from failed.
5. **Dark first, light supported.** Theme follows the OS, can be switched, and
   is remembered; highlight.js tokens map to the design system's code colours.
6. **Responsive by container.** Overview and stage layouts use container
   queries, because the available width depends on whether the rail and results
   panel are docked. Under 1280 px results become a drawer, under 900 px the
   rail becomes a sheet, under 768 px controls are touch sized and results are
   full screen. Stage tools are a sticky column when wide and a collapsible
   strip when narrow.
7. **Motion explains state.** Press scale, tab/panel fade, drawer slide, hint
   reveal, progress ring and bars. Everything collapses under reduced motion;
   hover styles require a fine pointer. No decorative tilt or 3D effects.
8. **Accessibility.** Landmarks and skip link, roving tab keys, focus-visible
   ring, one polite live region for job transitions, `role=alert` for errors,
   labelled forms, scrollable regions focusable, reflow to 320 px.
9. **Statistics are local and honest.** `/api/stats` feeds the overview. Time
   is labelled "active time" because gaps over 30 minutes are excluded.
10. **Shortcuts.** `/` or Ctrl/Cmd+K opens the palette; Ctrl/Cmd+Enter runs the
    current stage (ignored inside text areas). Ctrl+R is left to the browser.

## Verification

`python3 -m unittest discover -s tests` and `node tests/web_ui_smoke.cjs`
(Playwright; job and hint traffic mocked). The smoke test checks routing,
keyboard use, audit paging, diagram sanitization, font loading, stats rendering,
no external requests, and no horizontal overflow at 1440, 1100, 768, 390, 360
and 320 px in both colour schemes.

## Known limits

- Durations come from recorded events only; a stage never tested shows no time.
- LearnCpp readings need an internet connection.
- An instructor view does not exist; `docs/INSTRUCTOR.md` stays outside the
  public document allowlist.
