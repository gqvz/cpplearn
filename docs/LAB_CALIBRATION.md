# Companion lab calibration

The instructor reference implementations are outside the learner package at `/tmp/blocksmith-lab-reference/reference.cpp`. The file provides a general parser/algorithm for each stage contract; it does not special-case fixture inputs. Each executable is built as C++20 with `tests/lab_driver.cpp`, and the stage is selected from the executable name. The directory also contains the build/check scripts and binaries.

The full reference build passed for all 80 stage IDs against 720 deterministic fixtures (249 original plus 471 added visible cases) from `course_data/checks.json`. The checks ran through `tools/check_lab.py`; stage 32a includes an additional duplicate/tie case so a sort cannot discard equivalent values. This calibration validates the companion text labs only. It does not validate the Minecraft server, client wire behavior, or source coverage.

Commands used:

```sh
python /tmp/blocksmith-lab-reference/run_all.py
python /tmp/blocksmith-lab-reference/check_mutants.py
```

The adversarial mutant probes produced these results:

| Defect | Probe | Outcome |
|---|---|---|
| Wrong half-open slice bound (`length < size - offset`) | Stage 14, slice ending exactly at the buffer end | Rejected by `14.case1` |
| Constant output (`"ok"`) | Stage 01 configuration defaults/normalization | Rejected by `01.case1` |
| Treat every borrowed view as live | Stage 14a use before borrowing and after invalidation | Rejected by `14a.case1` |
| Comparator-style deduplication that drops ties | Stage 32a sort with repeated values | Rejected by `32a.case1` |

The first calibration exposed several contract/fixture mismatches, which were corrected before the passing run: stage 22 had an unclosed compound despite expecting a successful maximum depth; stage 31 expected two threshold matches from a fixture containing only one; stage 42 marked the valid `u32`/4-byte pair as unsupported; stage 48 had conflicting close/push error behavior; and stage 59a's supposed overflow fixture did not overflow. Stage 36a's postfix increment boundary was also tightened so incrementing `INT32_MAX` is rejected. These corrections are reflected in the lessons and checks inventory.

The reference calibration is reproducible in this workspace while `/tmp/blocksmith-lab-reference` remains present. It is intentionally not shipped with `learner/` and must not be counted as evidence that a learner implementation is complete.

## Compile investigations and protocol codec

The original 31 non-modernization compiler investigations and 20 C++23 overview exercises were implemented in the isolated reference tree and passed through `blocksmith.core.compile_cases` imported from a temporary course root. Ten additional probes now make historical, file-access, and ABI investigations executable: C++98 iterator traversal, C++11 move ownership, C++14 generic lambdas, C++17 structured bindings, C++17 dynamic exception-specification rejection, random-access file reads, static/shared file-codec links, and C/C++ ABI links in both library modes. A fresh run of the complete compiler matrix has **90 passed, 1 unsupported, and 0 failed of 91 cases** across 43 stages. The only unsupported case is the standard-modules probe, because GCC could not find the compiled `std` module interface (`gcm.cache/std.gcm`). Its analysis and C++20 header fallback are documented under `/tmp/blocksmith-investigation-reference/analysis/standard-modules.md`. The other 19 C++23 probes compiled and ran, but this is capability evidence for this toolchain, not a claim that all users have the same support.

The historical probes use explicit standard modes rather than the compiler default. The dynamic exception specification is tested as a C++17 rejection; `auto_ptr` is not used as a removal test because implementations may retain the deprecated library facility. The C ABI and library stages now use the normal compile runner's mixed-language and link-mode support: stage 59a builds and runs separate static and shared codec libraries; stage 64 compiles a C11 driver plus C++ implementation/caller and runs both static and shared library variants. All four link-and-run cases pass. Their individual outcomes and standard modes are recorded in `course_data/calibration.json`.

A separate codec reference at `/tmp/blocksmith-codec-reference.cpp` implements general VarInt, UTF-8 string, and incremental frame parsing behavior. It compiled against `tests/protocol_unit.cpp` with C++20 and strict warnings; protocol unit stages 07, 08, and 09 each passed. This confirms the course's codec tests and reference implementation, not a complete network server.

Stage 65's standards-history lab was corrected to compare chronological language-version ranks: C++98, C++03, C++11, C++14, C++17, C++20, C++23. It identifies `auto` and `constexpr` from C++11 and concepts/modules from C++20; it does not infer compiler support. New cases cover C++98's numerically larger token, pre-introduction versions, unknown standards, and unknown feature names.

The machine-readable report is `course_data/calibration.json`. The full raw compiler outcome is `/tmp/blocksmith-investigation-reference/compile_report.json` (SHA-256 `1ffcc83b50e8d8baa013fac4e986a01479c3168e2222db00115e5f845e87937a`). Its `companion_passed_stages` field reports companion-lab fixtures only. `cumulative_regression_verified` is true for the instructor reference checkout: the final cumulative run covered all 80 stages and 249 fixtures. It does not claim learner review evidence; the integration receipt records those reviews as not run.

The instructor reference bundle is retained outside the learner package as `/tmp/blocksmith-teaching-reference.tar.gz`. Its Python runners accept `--course-root` or `BLOCKSMITH_COURSE_ROOT`; each uses a unique temporary directory beneath the caller's `tmp/` directory and writes its report beside the reference sources. The 80-stage lab runner passed all 249 fixtures; all four representative mutants were rejected. The final course CLI integration passed all registered unit, offline-stage, and wire checks, and all 90 executable compiler cases; the standard-modules probe remains unsupported. Its report is `/tmp/blocksmith-integration-course/final-integration-report.json` (SHA-256 `c311cf59766774e9ea2f5d4ac22a758c94b3da8f90f886b14bf2b9af396131d7`). The report SHA-256 is `1ffcc83b50e8d8baa013fac4e986a01479c3168e2222db00115e5f845e87937a`.
