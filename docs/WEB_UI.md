# Local course web UI

The browser UI is a local companion to the course CLI. Start it from the project
root:

```sh
./course web
```

By default, it serves only on loopback at `http://127.0.0.1:8040/` and opens the
system browser. Use `./course web --no-browser` to keep the server in the
terminal without launching a browser, or `./course web --port PORT` to select a
different local port. Stop it with `Ctrl+C`.

To access the same workspace over a network interface, pass its IP explicitly:

```sh
./course web --host 100.74.67.52 --no-browser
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

## Lessons and required source work

Each stage's authored lesson presents the objective, implementation contract,
and boundary cases. Its required source exercises and evidence prompts are
available in the separate Exercises/Source objectives area, grouped by source
and lesson. The generated coverage crosswalk is kept out of the main lesson
flow so it does not bury the implementation task. Use the source links for
LearnCpp readings and the supplied `cplusplus.pdf` for RIP Tutorial page
references. LearnCpp article bodies are not included in the course package, so
those readings need an internet connection; local lessons, checks, and the PDF
remain available offline after dependency setup.

Reveal hints in order: level 1 gives a conceptual nudge, level 2 suggests a
structure, and level 3 gives pseudocode. The later hints are more specific.

## Checks and progress

The UI keeps lab, compilation, unit, and wire results distinct from learner
review notes and real-client reports. Review and client evidence is
self-reported: recording a report does not run an instructor review or turn it
into an automated pass. A successful C++23 probe is reported separately from
an unsupported toolchain; unsupported required features retain their analysis
exercise instead of being counted as passing executable checks. Source edits
can make earlier results stale, while historical records remain available.

Use **Test this stage** or **Test through stage** beside the lesson. The live
output panel shows individual results and expandable diagnostics, including
expected/actual values. Large runs have a **Show next** control for the remaining
results. **Cancel running job** stops the command and its child processes.
Under **Course tools**, run the environment doctor, check C++23 support, or run
the source audit. **Browse course documents** opens local Markdown in the reader;
PDF and frozen protocol files open in separate tabs. Large diagrams scroll
horizontally and can receive keyboard focus.

Progress and evidence are stored in this local project under `.blocksmith/`.
The browser interface does not replace the CLI; `./course progress`,
`./course test`, `./course hint`, and `./course doctor` remain available.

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
running learner checks:

```sh
node tests/web_ui_smoke.cjs
```

`BLOCKSMITH_WEB_URL` selects another workspace URL. `PLAYWRIGHT_MODULE` and
`PLAYWRIGHT_EXECUTABLE` may specify existing installations;
`BLOCKSMITH_WEB_SCREENSHOTS` saves screenshots. Playwright and Node are only
needed for this development check, not for using the course UI.
