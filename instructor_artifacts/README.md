# Separate instructor artifacts

These archives contain solutions and are excluded from the learner export.
Verify them with `sha256sum -c SHA256SUMS` from this directory.

- `blocksmith-server-checkpoint.tar.gz`: source-only C++20 server, independent
  checks, generated feature-stage variants, framework comparison, and exact
  cumulative, sanitizer, and real-client receipts. Rebuild after extraction;
  no compiled server is bundled.
- `blocksmith-teaching-checkpoint.tar.gz`: all 80 companion references, 91
  compiler investigations, typed codec, initial blocking status server,
  debugging/coverage evidence, and performance sources and measurements.
  Its runners take `--course-root` or `BLOCKSMITH_COURSE_ROOT`.
- `blocksmith-client-evidence.tar.gz`: UI captures, client/server logs, saved
  block-state observations, provenance, and reproduction scripts. The final
  source run is separate from the earlier restart chronology. Mojang client
  binaries, assets, accounts, and the Java runtime are excluded.

The final source hash is
`f2889bfaa0e52024445280eba14f218d7a7878f917c7ccb616374ebd65746fb0`.
Its release binary passed 21 cumulative checks. The earlier feature variants
passed 6, 9, and 16 checks respectively; they are deliberately generated
variants rather than historical learner submissions. The independent blocking
status implementation also passed its six-check prefix.

All 249 companion fixtures pass. Compiler investigations report 90 passes,
one unsupported standard-module case, and zero failures; the unsupported case
has reviewed analysis and is never recorded as an executable pass. Two actual
vanilla clients joined, mutually rendered, moved, flew, chatted, and edited
persistent glass. Exact scope and restart chronology are in the receipts.
Instructor validation does not populate learner completion records.
