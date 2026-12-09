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

The default route is `#/project`, the project-first server path. The shell has a
top bar (project progress, command palette, Tools menu, theme toggle), a
milestone rail grouped by phase, the milestone page, and a results panel.
The default theme follows the operating system and can be switched; the choice
is remembered. The interface uses vendored Geist fonts and makes no network
requests of its own.

- **Build the server** (`#/project`) opens the 22 server milestones. Each
  contains a short implementation brief, progressive hints, and the project
  labs that apply the relevant C++ rules to that feature.
- **Project lab** (`#/project/01/lab/02`, for example) gives a server change
  or experiment to carry out, the expected evidence, and its source objectives
  grouped by concept. The lab's report form saves the learner's observations.
  Old stage bookmarks open the corresponding server lab.
- **Source coverage audit** (`#/audit/learncpp`) links each source objective to
  the project lab that teaches it. LearnCpp links open the original articles.
  RIP Tutorial links open the relevant page in the supplied PDF.
- **Course documents** (`#/documents`) and the Markdown reader
  (`#/document/…`) provide protocol, world, and tooling references.
- **Command palette** (/ or Ctrl/Cmd+K) searches milestones, labs, sources, and
  workspace actions.

## Checks and progress

Use **Test through milestone** to run the existing server contracts in
sequence on the same build. **Test this milestone only** checks the current
feature while you iterate. Both actions are available from each lab within
the milestone. Select a build directory in the run bar. The Results panel
shows diagnostics, failed cases, and prior runs.

Record the implementation or experiment, how you ran it, and what you
observed in the lab. Lab reports represent learner evidence. The milestone
runner independently checks server behavior, and the final acceptance lab
asks for a two-client playtest. Relevant source edits make server check
results stale. The progress summary tracks verified milestones and saved lab
reports as the learner works through the path.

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
