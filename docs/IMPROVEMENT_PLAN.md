# Blocksmith improvement plan (non-UI)

UI redesign is specified separately in `docs/UI_REDESIGN_SPEC.md`.

## Findings that drive this plan

| # | Finding | Evidence |
|---|---------|----------|
| F1 | 89% of lesson bytes are generated "source-objective crosswalk" rows, not teaching | 4.26 MB of 4.78 MB in `course_data/lessons/*.md`; `07a.md` is 350 KB, 344 KB generated |
| F2 | Auto-graded checks are thin: 249 cases over 80 stages (3 to 6 each), one `std::string solve(string_view)` shape | `course_data/checks.json`, `learner/include/blocksmith/lab.hpp` |
| F3 | Most "exercises" are review/prose items with no automated signal | `course_data/stages.json` (`kind: review`) |
| F4 | Grading data lives in the repo next to the learner (expected outputs, checks) | `course_data/checks.json` is learner-readable |
| F5 | Reference solution lives in `/tmp` / tarballs outside the repo; nothing in CI proves the stages are solvable | `docs/INSTRUCTOR.md` |
| F6 | Authoring pipeline is ~2,500 lines of ad-hoc scripts and ~15 MB of generated JSON committed as source | `tools/freeze_sources.py`, `reconcile_concepts.py`, `course_data/coverage-*.json` |
| F7 | Two lesson numbering schemes (`07a`, `14a`, `65b`) and a 66-lesson / 80-stage mismatch | `course_data/lessons`, `stages.json` |
| F8 | Testing is a handful of unittest files plus a Node smoke test; no CI, no coverage of `course_cli` job/fingerprint logic | `tests/` |
| F9 | `web_server.py` (1.5k lines) and `course_cli.py` (680 lines) mix HTTP, job control, grading and file I/O | `tools/` |
| F10 | Progress state is a single JSON file with fingerprint invalidation; no schema/versioning/migration | `.blocksmith/history.json` |
| F11 | Repo hygiene: committed `cplusplus.pdf` (5 MB), `.pyc`, `build*/`, no CI, no license/notice, no pinned Python | repo root |

## Phase 0: safety net (1-2 days)
1. Add CI (GitHub Actions): `python -m unittest`, `./course doctor`, `./course audit`, CMake build of the scaffold.
2. Add `pyproject.toml` (Python >= 3.10 pin, ruff, mypy config), `.editorconfig`, LICENSE/NOTICE decision for LearnCpp/RIP-derived material.
3. Move `cplusplus.pdf` and tarballs to Git LFS or a release asset; keep a hash manifest in-repo.
4. Characterization tests for `course_cli`: fingerprinting, `record/current`, compile_cases, check runner result parsing.

## Phase 1: separate lesson content from generated audit data (core fix for F1, F6, F7)
1. Split each lesson into `lessons/NN/lesson.md` (hand-authored, target 3-8 KB) and `lessons/NN/sources.json` (generated crosswalk).
2. Render the crosswalk on demand (collapsed in UI, `--sources` in CLI), never stored in markdown.
3. Replace `BLOCKSMITH_SOURCE_SYNC_START/END` splicing in `tools/sync_readings.py` with a pure generator; delete markers.
4. Collapse the generated ledgers into one SQLite/JSONL build artifact produced by `tools/build_catalog.py` and gitignored; commit only the authored inputs (`authored/*.json`) and frozen hashes.
5. One stage id scheme (`NN`, no letter suffixes) with a `stages.yaml` listing order, prerequisites, track (core/lc/rip), and a lesson-to-stage map that is validated by the audit.

## Phase 2: real, hidden, richer checks (F2, F3, F4)
1. Define a check DSL per stage: `{id, kind: io|property|compile-pass|compile-fail|ub-probe|perf|wire, ...}` with a JSON Schema.
2. Raise coverage: >= 8 cases/stage (edge, boundary, malformed, large, property-based seeds); generate cases from the instructor reference with a seeded fuzzer, then freeze.
3. Convert `review` exercises into checkable artifacts where possible (required file present, required sentinel tests added, sanitizer-clean run, `-Werror` clean).
4. Run learner code under ASan/UBSan and a hard timeout/memory cap in the check runner; report sanitizer findings as structured diagnostics.
5. Move hidden expected outputs to the instructor package; learner repo ships only a visible sample subset plus a checker binary/server that returns pass/fail and a minimal diff. Keep the "offline" claim by shipping a sealed, hashed checks bundle rather than readable JSON.

## Phase 3: instructor reference in-repo and verified (F5)
1. Check the reference server in under `reference/` (excluded from the learner export by `tools/package.py`), not `/tmp`.
2. CI job builds the reference, runs every stage's checks against it, and fails if any stage is unsolvable or flaky.
3. Add a mutation test job: seed N bug variants per stage and require the checks to catch them (measures check strength).

## Phase 4: backend restructuring (F9, F10)
1. Split `tools/` into a package `blocksmith/` with modules: `catalog`, `checks`, `runner` (sandboxed process execution), `progress` (store + migrations), `jobs`, `api` (HTTP), `cli` (thin).
2. Replace hand-rolled `http.server` routing with a small typed router (stdlib `http.server` kept, or `aiohttp` as an optional extra); generate `docs/web/API.md` from an OpenAPI spec.
3. Progress store: versioned schema, atomic write, explicit migration, per-stage attempt log (append-only) instead of overwrite.
4. Job runner: one result schema (`status, phase, diagnostics[], artifacts[]`) shared by CLI and web; stream via SSE instead of polling.
5. Type-annotate and add mypy to CI.

## Phase 5: authoring workflow and content quality
1. `course author` commands: `new-stage`, `add-check`, `lint-lesson` (length, reading level, broken links, missing objective/exercise mapping).
2. Linter budget: each lesson has Objective, Prerequisites, Worked example, Exercise, Common mistakes, Review prompts; fail audit otherwise.
3. Replace repetitive per-objective boilerplate ("Required review ...evidence") with shared, concept-level exercises referenced by id.
4. Add a spaced-review/regression mechanism: `progressive.py` cumulative regression surfaced as a learner-facing "refresh" queue.

## Phase 6: packaging and distribution
1. `course export --learner` builds a clean zip (no instructor material, no generated ledgers), with a verified manifest.
2. Dev container / `uv`-based setup so the pinned toolchain (zlib 1.3.2, GTest, Catch2) is one command.
3. Release process: tag, changelog, signed `SHA256SUMS`.

## Order of work and acceptance
- Do Phase 0, then Phase 1 (largest win, low risk), then 3 before 2 (need the reference to generate/validate richer checks), then 4, 5, 6.
- Each phase is done when: CI green, `./course audit` passes, learner scaffold still builds and fails with "not implemented", and no learner-visible regression in `./course test` output format.

## Risks
- Hiding checks conflicts with the stated "fully offline, inspectable" design; mitigate with sealed hashed bundle and an explicit instructor/learner mode flag.
- Re-authoring lessons loses the audit trail tied to frozen LearnCpp hashes; keep hashes in `sources.json` and migrate with a one-time script and diff report.
- Stage-id renumbering breaks stored progress; ship a migration in Phase 4 step 3 before renaming in Phase 1.

## Status (implemented)

| Phase | State |
|-------|-------|
| 0 CI, pyproject, tests | Done (`.github/workflows/ci.yml`, `pyproject.toml`, `tests/test_repo_health.py`). LFS move of `cplusplus.pdf` not done. |
| 1 Lessons vs generated data | Done: `course_data/lessons/NN.sources.md` holds the crosswalk. Stage-id unification not done. |
| 2 Richer checks | Done, visible: 249 -> 720 fixtures via `tools/extend_checks.py` (hidden checks intentionally skipped). |
| 3 Reference in repo | Done: `tools/verify_reference.py` runs the archived reference in CI (80/80). |
| 4 Backend | Done: `blocksmith/` package (`core`, `server`, `jobs`, `worker`, `progress_store`), shared fingerprint, public CLI removed. SSE and OpenAPI not done. |
| 5 Authoring | Lesson linter in `blocksmith/lint_lessons.py` (run by tests). `new-stage`/`add-check` commands not done. |
| 6 Packaging | `tools/package.py` updated and verified (audit passes from the extracted bundle). |

### Exercise consolidation (implemented)

`tools/consolidate_exercises.py` (one-time, idempotent) turned the per-source-objective tracked
exercises/reviews into optional prompts. Tracked items fell from 2,133 exercises / 1,959 reviews
to 508 / 334 (median 4 exercises and 2 reviews per stage). The authored prompt text now lives on the
source objective as `practice` / `reflection` and is rendered in each stage's `NN.sources.md`.
`coverage()` counts an objective as covered when it is author-reviewed and has a stage-owned
exercise or check, or an authored prompt.
