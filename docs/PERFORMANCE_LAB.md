# Repeatable performance investigations

Stages 53 and 55–58 use a seeded codec workload. First pass the typed codec
checks; a fast incorrect encoder is not useful evidence. Build an optimized
target separately from sanitizer/debug builds:

```sh
cmake -S . -B build-release -DCMAKE_BUILD_TYPE=Release
cmake --build build-release --target codec_benchmark -j 2
python3 tools/benchmark.py --binary build-release/codec_benchmark \
  --iterations 1000000 --seed 340 --repeat 5 --output reports/before.json
OMP_NUM_THREADS=2 python3 tools/benchmark.py --binary build-release/codec_benchmark \
  --parallel --output reports/parallel.json
```

The workload mixes reproducible 32-bit values, encodes each with the same core
codec used by the server, and consumes all encoded bytes into a checksum. It
does not perform networking. One warmup precedes the measured runs. The report
retains individual timings, seed, count, checksum, host metadata, and explicit
OpenMP thread setting. Preserve compiler version, CMake cache/build flags, code
hash, CPU model, and other machine activity alongside it. An unavailable OpenMP
build returns `unsupported`; the unfinished encoder returns a failure.

Complete these required investigations in your stage reviews:

- **53:** Compare serial with 1, 2, and available-core OpenMP runs, keeping seed
  and count fixed. Confirm equal checksums. Explain scheduling, thread startup,
  allocator contention, and when parallel overhead exceeds useful work.
- **55:** Profile a run with an available profiler, preserve its command/output,
  and identify a measured cost. If the platform denies profiling, record the
  error and analyze the measurement limits; do not manufacture a profile.
- **56:** Reduce one measured allocation or repeated operation. Repeat the
  original correctness checks and workload. Compare distributions and explain
  whether the observed difference supports the claim.
- **57:** In the separate expression-template lab, compare materialized
  intermediate buffers with lazy evaluation. Measure construction and evaluation
  separately, and demonstrate operand lifetime safety. Do not add this machinery
  to the production server solely to satisfy the lab.
- **58:** Refactor the measured code, then repeat correctness checks and the
  same workload. Preserve both artifacts so another learner can reproduce the
  behavior-preservation argument.

No absolute timing threshold is graded. Microbenchmark measurements do not
establish server throughput, latency under slow readers, or queue fairness;
those require the independent wire/load workloads and real-client evidence.
