# Local toolchain evidence

Probed at 2026-10-07T02:30:48.697392+00:00 in the resumed root environment. These are capability probes, not server workload checks.

| Capability | Observed support |
|---|---|
| loopback-sockets | supported |
| c++20 | supported |
| zlib | supported |
| asan-ubsan | supported |
| tsan | supported |
| openmp | supported |
| c++23-print | supported |
| c++23-expected | supported |
| c++23-constexpr-math | supported |
| c++23-constexpr-unique-ptr | supported |
| c++23-explicit-object | supported |
| c++23-fixed-floats | supported |
| c++23-size-suffix | supported |
| c++23-multidimensional-subscript | supported |
| c++23-mdspan | supported |
| c++23-elifdef | supported |
| c++23-warning | supported |
| c++23-stacktrace | supported |
| c++23-standard-modules | unsupported |
| c++23-static-call-subscript | supported |
| c++23-constexpr-bitset | supported |
| c++23-ranges-search | supported |
| c++23-string-contains | supported |
| c++23-to-underlying | supported |
| c++23-unreachable | supported |
| c++23-unknown-reference-constexpr | supported |

The earlier restricted execution denied sockets and LeakSanitizer runtime access. After permissions changed, the root environment supports both loopback sockets and the ASan/UBSan capability probe. Child agents may retain their previous restricted execution context; record the environment associated with each workload rather than extrapolating a failure to all machines.

TSan and OpenMP executed small probes. Their availability does not establish race freedom or server throughput. The C++23 standard-modules compile case is unsupported because this invocation could not find `gcm.cache/std.gcm`; the required fallback and capability analysis is recorded in `course_data/lessons/65a.md` and `/tmp/blocksmith-investigation-reference/analysis/standard-modules.md`. Full diagnostic output is stored in `course_data/toolchain.json`.

Re-run the environment doctor with C++23 probes (`python3 -m blocksmith.worker doctor --modernization`) on the machine where you implement the course. GCC language support and libstdc++ library support must be investigated separately: [GCC standards status](https://gcc.gnu.org/projects/cxx-status.html), [libstdc++ status](https://gcc.gnu.org/onlinedocs/libstdc++/manual/status.html).

## Server workload validation

The final root environment ran 19 ASan/UBSan server workloads with leak detection enabled and eight ThreadSanitizer workloads: all 27 passed. These include live multiplayer, malformed-input/slow-reader behavior, worker queues, and shutdown. The stage-49 worker-interest assertion was also rerun under both configurations after its test was moved out of stage 26. Exact commands, flags, source/binary hashes, diagnostics, and outcomes are preserved under `root-validation/current/` in the separate instructor archive. These scoped runs establish sanitizer results for the exercised workloads.
