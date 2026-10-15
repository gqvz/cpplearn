# Local course web UI

The browser UI is the course interface. Start it from the project
root:

```sh
python3 -m blocksmith
```

By default, it serves only on loopback at `http://127.0.0.1:8040/` and opens the
system browser. Use `python3 -m blocksmith --no-browser` to keep the server in the
terminal without launching a browser, or `python3 -m blocksmith --port PORT` to select a
different local port. Stop it with `Ctrl+C`.

To access the same workspace over a network interface, pass its IP explicitly:

```sh
python3 -m blocksmith --host 100.74.67.52 --no-browser
```

Open `http://100.74.67.52:8040/` from a device that can reach that interface.
The server accepts that exact Host and port; same-origin and session CSRF checks
also apply to network requests. Wildcard bind addresses are not accepted.

The course remains a C++ project. Use the UI to read lessons, review source
objectives, see checks and hints, and run supported course actions. Edit C++ in
CLion in this same project directory. The UI's path-copy controls provide a
project or learner-file path; they do not edit C++ files. The default web test
build uses `.blocksmith/web-build`, separate from the existing CLion build
profiles. The dependency prefix is `.blocksmith/deps` when the one-time setup
has installed the pinned dependencies there.

## Screens

The shell has a top bar (course progress, command palette, Tools menu, theme
toggle), a stage rail grouped by module, the stage page, and a results panel.
The default theme follows the operating system and can be switched; the choice
is remembered. The interface uses vendored Geist fonts and makes no network
requests of its own.

- **Overview** (`#/overview`, the brand link): progress ring and status counts,
  module progress, recent runs, and four figures from `/api/stats`: runs per
  day for the last 14 days, pass rate, median *active* time per stage, and
  hints used. Active time excludes gaps longer than 30 minutes, so it is not
  elapsed time. Each figure has an empty state before any data exists.
- **Stage page** with five sections: **Learn** (the lesson, previous/next
  stage), **Read** (LearnCpp and PDF readings), **Build** (tracked exercises and
  per-lesson practice prompts), **Check** (contracts, compile investigations,
  validation history), and **Reflect** (required explanations and the two
  evidence forms). Old links such as `#/stage/04/exercises` still resolve.
- **Stage tools** (status by category, learner file paths, hints) sit in a
  sticky column beside the lesson on wide screens and in a collapsible strip
  above it on narrow ones.
- **Source audit** (`#/audit/learncpp`), **Course documents** (`#/documents`)
  and the Markdown **document reader** (`#/document/...`).
- **Command palette**: `/` or Ctrl/Cmd+K searches stages, readings, pages and
  actions.

The generated source crosswalk stays out of the lesson text. Source links point
to LearnCpp readings (online) and the supplied `cplusplus.pdf` (offline).

Hints are revealed in order: level 1 is a conceptual nudge, level 2 a
structure, level 3 pseudocode. Each reveal is recorded locally
(`POST /api/hints`) and counted in the overview.

## Checks and progress

The UI keeps lab, compile, unit and wire results distinct from learner review
notes and real-client reports. Review and client evidence is self-reported:
recording a report does not run an instructor review or turn it into an
automated pass. An unsupported toolchain is shown as **Unsupported**, never as
a pass, and the analysis exercise stays required. Source edits make earlier
results **Stale**; historical records remain in the Check section and in the
results panel's History view.

Use **Test this stage** (Ctrl+Enter, Cmd+Enter on macOS) or **Test through
stage** in the run bar. The results panel shows each case with expandable
expected/actual values, a **Show next** control for large runs, the bounded
console output, and **Cancel running job** while a job is active. Pick the
build directory in the run bar. **Tools** runs the environment doctor, the
C++23 check and the source audit job.

Progress, evidence and statistics are stored in this local project under
`.blocksmith/`. There is no separate CLI; the same actions are available
through the JSON API (see [web/API.md](web/API.md)).

## Frontend structure

No build step. `web/index.html` loads `css/tokens.css` and `css/components.css`
(the Blocksmith design system), `styles.css` (layout) and ES modules in
`web/js/`: `lib.js` (API, status model), `ui.js` (components), `content.js`
(Markdown, code, diagrams), `views.js` (screens), `main.js` (shell and router).
marked, DOMPurify, highlight.js and Mermaid are vendored in `web/vendor/` with
their licences; Geist is in `web/vendor/fonts/` (SIL OFL). Design decisions are
recorded in [UI_REDESIGN_SPEC.md](UI_REDESIGN_SPEC.md).

## Keep CLion as the editor

Open this project's root directory (the one containing `CMakeLists.txt`) in
CLion. The browser UI does not need a CLion browser plug-in or a custom URL
scheme. Copy a project-relative or learner-file path from the UI, then use
CLion's Project view or its documented command-line launcher to open the
project/file. On Linux, the launcher accepts a path and can place the caret at
a line, for example:

```sh
clion --line 42 /absolute/path/to/cpplearn/learner/src/main.cpp
```

The launcher name and installation path depend on the local CLion installation;
JetBrains documents how to configure the launcher and the supported file/path
syntax in its [CLion command-line documentation](https://www.jetbrains.com/help/clion/opening-files-from-command-line.html).

## Verify the web workspace

The Python suite includes API, security, source completeness, progress, job
cancellation, and output-size regressions:

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
```

The optional browser smoke test uses a separately installed Playwright package
and Chromium. It reads the running workspace without recording progress or
running learner checks (job and hint traffic is mocked). It covers routing,
keyboard use, the audit, diagrams, font loading, the stats overview, both color
schemes and widths from 1440 to 320 px:

```sh
node tests/web_ui_smoke.cjs
```

`BLOCKSMITH_WEB_URL` selects another workspace URL. `PLAYWRIGHT_MODULE` and
`PLAYWRIGHT_EXECUTABLE` may specify existing installations;
`BLOCKSMITH_WEB_SCREENSHOTS` saves screenshots. Playwright and Node are only
needed for this development check, not for using the course UI.
