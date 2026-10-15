# Blocksmith

A local C++20 course built around implementing a Minecraft Java 1.12.2 server
(protocol 340). The learner owns the implementation. The package separates
unfinished learner code, original lessons, and independent checks.

**Course authoring and instructor verification:** 80 required stages, 356 frozen
LearnCpp lessons, and all 147 RIP Tutorial chapters. `course audit` checks the
source and concept ledgers, instructor calibration, cumulative regression, and
current-source real-client evidence. Learner progress begins uncompleted.

Install dependencies once if the exact versions are unavailable:

```sh
python3 tools/setup_dependencies.py --frameworks
cmake -S . -B build -DCMAKE_PREFIX_PATH="$PWD/.blocksmith/deps"
```

The setup script verifies the frozen upstream archive hashes and installs into a
private prefix. Preserve its download cache and prefix for offline use; pass
`--offline` to rebuild from the verified cache without network access.

Start the web workspace:

```sh
./course web
```

It opens **http://127.0.0.1:8040**. Keep this process running while you use the UI;
`Ctrl+C` stops it. Use `./course web --port 8041 --no-browser` to choose another
port or open the page yourself.

Open this same project in **CLion** and edit the files under `learner/` there.
The browser handles rendered lessons, readings and local documents, required
exercises, progressive hints, test runs and diagnostics, progress/history, and
review/client reports. It has no code editor. Tests default to a separate
`.blocksmith/web-build` directory; an existing CLion `cmake-build-*` profile can
also be selected in the UI.

All UI libraries are bundled locally, including Markdown, code highlighting,
and diagrams. No Node installation or build step is required. LearnCpp article
links need internet access; the supplied PDF and course documents are local.
See [the web workspace guide](docs/WEB_UI.md) for the full workflow.

The CLI remains available for automation:

```sh
./course doctor
./course list
./course show 01
./course test 01
./course hint 01 --level 1
```

The unfinished scaffold builds, then fails learner checks with explicit
unimplemented messages. That is the intended starting state. Implement a lab
in `learner/labs/STAGE.cpp` and the server in `learner/src/`. Read
[learner/README.md](learner/README.md) for contracts and project structure.

Requirements are Linux, Python 3.10+, CMake 3.20+, a C++20 compiler, pthreads,
and zlib **1.3.2**. Optional comparison labs use GTest 1.18.0 and Catch2 3.8.1.
Dependencies are pinned in [sources/dependencies.lock.json](sources/dependencies.lock.json).
There is no automatic download during builds or stage execution. Source reading
uses the supplied `cplusplus.pdf` and LearnCpp links; LearnCpp articles are not
redistributed. Setup/source-authoring refresh is separate from offline testing.

Useful commands:

```sh
./course show 14a
./course show 14a --sources
./course test 14a
./course test --through 14a
./course hint 14a --level 2
./course progress
./course progress --history
./course coverage --source learncpp
./course coverage --source riptutorial --strict
./course doctor --modernization
./course audit
```

Suffix stages are mandatory and run immediately after their numbered stage.
Direct access remains available; prerequisites guide the recommended order.
`show` displays the lesson with a compact reading list; `show STAGE --sources`
adds the required source exercises, exact evidence mappings, and freeze metadata.
Every lesson has an objective, frozen source references, required server
work, a companion contract, boundary cases, review prompts, and three hints.
Required compilation investigations appear in `course show` and
`course_data/compile_checks.json`; unfinished investigations are missing evidence,
not successful expected-rejection checks.

Validation categories remain separate: companion output, compiled language
investigations, shared-code unit tests, wire behavior, learner reviews, and
real-client reports. Code changes invalidate relevant current results while
history remains available. See [docs/VALIDATION.md](docs/VALIDATION.md).
Run `./course record-review STAGE --evidence REPORT.md` and
`./course record-client STAGE --evidence REPORT.md` to record hashed,
**self-reported** investigations. These do not become automated passes.

Build/test commands:

```sh
cmake -S . -B build
cmake --build build -j 2
ctest --test-dir build --output-on-failure
python3 -m unittest discover -s tests -p 'test_*.py'
```

CTest runs unfinished learner targets too, so an untouched scaffold produces
failures. The infrastructure tests validate ordering, test failure handling,
and progress invalidation independently from learner correctness. Stages 07–09
also run [typed codec and framing checks](docs/CODEC_CONTRACT.md) against the
same core source linked into the server. Wire tests use independent Python
clients and are unsupported when the environment denies loopback sockets.

The final project is a bounded 9×9 flat creative Overworld with offline login,
two real clients, flying, chat, whitelisted block edits, custom persistence, and
joined shutdown. Begin with blocking networking, then introduce `poll`, bounded
queues, simulation ownership, and worker results. The [ownership progression](docs/ARCHITECTURE.md)
shows how these boundaries fit together. Survival, authentication,
encryption, Anvil compatibility, multiple protocol versions, and distributed
deployment are outside the contract. The protocol snapshot is pinned under
[sources/protocol](sources/protocol/freeze.json).

Instructor implementations and their setup guide are excluded from the learner
export. [docs/LAB_CALIBRATION.md](docs/LAB_CALIBRATION.md) summarizes validation
and limitations. Separate instructor archives are retained in the authoring
workspace under `instructor_artifacts/`.
The source ledger records body-reviewed objectives, shared and distinct concepts,
exact source locations, corrections, and assessment evidence.
[docs/SOURCE_AUDIT.md](docs/SOURCE_AUDIT.md) records the inventory and reconciliation.

The instructor references pass all 249 companion fixtures and the available
compiler checks (90 passed; one C++23 standard-module case unsupported).
The module case retains a required analysis exercise. Server validation includes
21 cumulative checks, earlier feature-stage implementations, sanitizer workloads,
and observations from two official vanilla 1.12.2 clients. These instructor
results do not complete a learner's review or client milestones.

Export a learner-only bundle:

```sh
python3 tools/package.py --include-pdf
```

The export excludes instructor solutions, progress history, build directories,
and fetched article bodies. A SHA-256 file manifest is written alongside the archive. Existing learner
files are preserved by `python3 tools/scaffold.py`; use that command only to
create missing stubs.
