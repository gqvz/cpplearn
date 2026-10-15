# Evidence and completion

There are three separate kinds of work: course authoring, learner checks, and
server acceptance. An authored check that correctly rejects an unfinished lab
does not establish that the reference solution passes. A compiler accepting a
reference server does not establish that a real Minecraft client can join.

`course test` reports companion lab behavior, compile investigations, supported
wire tests, review records, and real-client records independently. A passing
text companion lab establishes only the exact examples exercised. The main
server and required language-feature reviews still need their own evidence.
`course test --through STAGE` runs the entire fixed prefix, including suffix
stages. A failure does not discard earlier results or prevent later direct access.

The progress journal in `.blocksmith/history.json` records timestamps and SHA256
fingerprints of code, relevant lesson/check definitions, compiler identity, and
evidence. It keeps historical results even when current results are stale.
Restoring identical source content restores its content-based validation.
The latest failure takes precedence over a previous passing run of that category.
Changing an investigation invalidates its compile result; changing server source
invalidates wire results and review/client records. Shared headers invalidate
all affected stages. Build directories and saves are not part of fingerprints.
Local companion documents linked from a lesson are included too, so editing a
required investigation invalidates the associated validation while preserving
its historical receipt.

`course doctor` probes the actual local compiler/runtime for C++20, zlib,
ASan/UBSan, TSan, OpenMP, and representative C++23 facilities. A tool that can
compile but cannot execute its probe is unsupported in the current environment.
These probes are capability detection, not sanitizer coverage of the server.
Unsupported capabilities require the corresponding analysis exercises and must
not be counted as passing workload checks. C++23 investigations use their own
standard flag; the main project remains C++20.

`course coverage --source SOURCE --strict` returns failure until the frozen
source inventory and every substantive objective have reviewed evidence maps.
`course audit` also requires all 80 stage documents, hints, checks, and reviews.
An automatically extracted section inventory remains draft until a human or
author has actually read and reconciled its content. Titles and counts are not
proof of full coverage.

Before claiming course completion, validate the separate instructor reference
against every check, validate representative faulty solutions, and run previous
valid implementations cumulatively. Before claiming server completion, collect
two real-client observations, restart/persistence evidence, corrupt-save and
load results, supported sanitizer/concurrency workloads, bounded-queue shutdown,
and reproducible performance measurements. The automated wire suite supplements
these observations; it cannot replace them.
