# Local course web API

The web workspace is served by the Python standard library on loopback by default, normally at
`http://127.0.0.1:8040`. Start it with `python3 -m blocksmith`; `python3 -m blocksmith --no-browser`
leaves browser launch to the user. The API does not expose learner C++ files and
does not edit them.
Use `python3 -m blocksmith --host INTERFACE_IP` to bind an explicit network interface;
requests must use that exact address and port in their Host header.

## Read routes

- `GET /api/course` returns the ordered stage summaries, module/prerequisite
  metadata, reading search index, public document index, build-directory choices,
  CMake prefix paths, evidence categories, and a session CSRF token. Each stage
  includes its `required_categories` matrix so `not-run` optional checks can be
  shown as N/A without changing the recorded status. A new session
  receives an HttpOnly, SameSite=Strict cookie.
  `documents` contains `{path,title,type,href}` records for the public local-reader
  allowlist, excluding `docs/INSTRUCTOR.md` and private reference trees.
- `GET /api/project` returns the ordered milestones and their `labs`, the
  reverse `milestone_by_lab` map, each milestone's check state in `progress`,
  saved learner evidence in `lab_reports`, and up to 100 recent project
  receipts in `history`. `coverage` counts the project labs and the source
  objective and concept IDs they teach.
- `GET /api/project/labs/{id}` returns the lab's milestone, title, Markdown
  path, and assigned objectives. Each objective has a frozen source ID,
  concept ID, rule, any application and evidence prompts, and a source
  location.
- `GET /api/stages/{id}` returns stage metadata plus the teaching Markdown, compact
  structured readings, three progressive hints, authored stage exercises/reviews,
  and compile/offline/wire contracts. The source crosswalk and generated evidence
  inventory are omitted from the main lesson text and returned separately.
- `GET /api/stages/{id}/sources?source=learncpp&offset=0&limit=100` returns source
  objectives for that stage. `source` may be `learncpp`, `riptutorial`, or omitted.
  The response includes `total`, `offset`, `limit`, and `next_offset`; the maximum
  page size is 200. Each objective carries stable source evidence, concepts,
  version/correction notes, exercise/check IDs, and review evidence IDs.
- `GET /api/sources?source=learncpp&offset=0&limit=100` pages the full frozen source
  objective inventory. This is useful for the course-wide source audit view.
- `GET /api/progress` recomputes current evidence fingerprints in a batched snapshot.
  If files change during both snapshot attempts, it returns HTTP 503 rather than
  presenting an unstable mixture. Review and client evidence remain self-reported.
- `GET /api/stats` returns local learning statistics: `activity` (the last 14
  days as `{date, runs}`), `pass_rate` (per category `{passed, total, rate}`),
  `attempts_by_stage`, `active_seconds_by_stage` (time between recorded events,
  excluding gaps over 30 minutes), `hints_by_stage` and `hints_total`.
- `GET /api/history` returns the recorded CLI history. `GET /api/coverage?source=...`
  returns the source coverage audit for `learncpp` or `riptutorial`.
- `GET /api/jobs/{job_id}` polls an asynchronous job. Output fields are bounded
  previews with `stdout_truncated`/`stderr_truncated` indicators; `result.data`
  contains the parsed CLI result. Jobs distinguish `passed`, `failed`, and
  `unsupported`.
- `POST /api/jobs/{job_id}/cancel` uses the same-origin/CSRF rules and requests
  process-group termination (send an empty JSON object as its body). A job ends as `cancelled` with partial output retained;
  cancellation is never interpreted as a pass. Server shutdown requests cancellation
  and joins active job workers.
- `GET /content/{path}` serves only allowlisted lesson and project lesson
  Markdown, public docs/PDFs, README files, and the frozen protocol JSON files.
  It never serves C++ source, private references, history, or build outputs.

## Mutations

POST requests require the configured `Host` and port, a same-origin `Origin`, the
session cookie, and `X-Blocksmith-CSRF` set to the token from `/api/course`.
Request bodies are UTF-8 JSON objects capped at 1 MiB.

`POST /api/jobs` accepts one of:

```json
{"action":"project-test","stage":"07","through":false,"build_dir":".blocksmith/web-build"}
{"action":"project-test","stage":"07","through":true,"build_dir":".blocksmith/web-build"}
{"action":"practice-test","stage":"14a","through":false,"build_dir":".blocksmith/web-build"}
{"action":"test","stage":"14a","through":false,"build_dir":".blocksmith/web-build"}
{"action":"doctor","modernization":true}
{"action":"audit"}
```

`project-test` runs the server milestone contracts. `through: true` runs the
cumulative project path through the selected milestone. With `through: false`
the milestone runs alone. A focused success on a later milestone stays
`focused` until a cumulative run verifies the earlier checks. `practice-test`
runs the original C++ learner lab and compile
checks for the selected stage (or through the stage). Legacy `test` continues
to run the broader original course checks. Project checks and practice results
have separate progress records; project checks do not complete source
objectives, lessons, or learner exercises. Test jobs may select the default
private web build directory or an existing top-level `cmake-build-*` directory
such as a CLion build. Only one job or evidence write may be active at a time.
Jobs have a six-hour ceiling and terminate their process group on timeout.

`POST /api/hints` accepts `{"stage": "04", "level": 1}` (`level` 1 to 3) and
records that a hint was revealed. It returns 201 and is counted in
`/api/stats`; it does not require, and never blocks, a job.

`POST /api/evidence` accepts `stage`, `category` (`project-lab`, `review`, or `client`), and either
`text` or a project-relative `evidence_path`. Evidence must contain at least 40
non-whitespace characters. The server copies it into `.blocksmith/reports/` and
asks the course CLI to record it. The response labels it `self-reported` and sets
`automated_pass` to `false`; it cannot mark compilation, tests, or a real client as
passed.

The local document reader follows only the same allowlisted content routes. URL
path traversal, symlink escape, private/build components, wildcard binding, and
cross-origin POST requests are rejected.
