# Stage 55: measured work and profiler limits

Read RIP Tutorial chapter 85, printed 493–497 / PDF 536–540. The whole chapter
body was reviewed, including its GNU gprof workflow, callgraph conversion, and
Google CPU-profiler example. Use the seeded workload in
[PERFORMANCE_LAB.md](PERFORMANCE_LAB.md) rather than reproducing the source's
example program.

For **55.gprof**, compile and link the workload and your codec with `-pg`, then
run it in an isolated report directory. Preserve the executable identity,
`gmon.out`, workload JSON, and `gprof` text output. Instrument both compilation
and linking; partially instrumented code gives incomplete call information.
[GNU gprof compilation manual](https://sourceware.org/binutils/docs/gprof/Compiling.html).

Explain self time, cumulative time, call count, and total time including callees.
Sampling resolution limits small measurements: a missing row or zero sampled
time does not prove a function never ran. Separate instrumented profiles from
ordinary wall-clock benchmarks. [GNU gprof flat-profile manual](https://sourceware.org/binutils/docs/gprof/Flat-Profile.html).

For **55.callgraph**, convert the profile to a graph using an available converter
and renderer, preserving tool versions and the original text. Identify one
parent/child relationship and explain its costs. The PDF alternates between
`gperf2dot` and `gprof2dot`; the referenced conversion tool is
[`gprof2dot`](https://github.com/jrfonseca/gprof2dot). A diagram is an alternate
view of the same observations, not additional measurement evidence. If the
converter is unavailable, annotate three call relationships in the text profile
and record the missing capability.

For **55.sampling**, investigate a sampling profiler independently of gprof.
Use Google gperftools if installed, or record its absence and explain the
documented setup. Its CPU profiler can use `CPUPROFILE` and `libprofiler`; check
the local library location, sampling-frequency bounds, and correct profile
postprocessor before running. Do not copy the PDF's arbitrary `/usr/local`
library path or unusually high sampling frequency as a universal configuration.
[gperftools CPU-profiler documentation](https://gperftools.github.io/gperftools/cpuprofile.html).

For **55.interpret**, compare the profiler observations with elapsed time and
ordinary serial/parallel measurements. Discuss sampling error, instrumentation,
uninstrumented shared libraries, waiting, and unrelated system activity. Select
an optimization candidate based on the observed workload and validate it in
stage 56. A codec microbenchmark cannot establish network latency or server
throughput.

An authoring calibration on this host profiled 20 million operations with seed
340. Its wall-clock workload took about 2.16 seconds, while the gprof flat
profile accounted for 0.54 seconds. It attributed 0.42 sampled seconds to the
encoder and recorded 20 million calls. This difference demonstrates why the
flat-profile percentages cannot be treated as percentages of all wall time.
The isolated instructor artifacts preserve the raw reports; this result is
not learner completion or a full server profile.

Conceptual hint: define the cost being measured. Structural hint: preserve the
build and raw samples before interpreting a graph. Pseudocode hint: freeze a
workload; measure; identify a candidate; change one thing; check behavior;
repeat the same measurements.
