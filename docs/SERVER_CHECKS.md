# Server check interfaces

The server executable is `build/blocksmith_server`. The learner implements these
interfaces in `learner/src/`; the starter deliberately implements none of them.
Diagnostic modes exercise the same serializers, world store, queues, and codecs
as the running server. They must not contain separate implementations that exist
only to satisfy fixtures.

The [project milestones](../course_data/project_lessons/README.md) introduce
those contracts in runnable increments. The socket lifecycle precedes packet
handling. Status and ping then exercise the numeric, string and framing code
over TCP. The project checks defer edit persistence, statistics, and asynchronous
save failure until their respective milestones. The single-stage diagnostic
commands below still expose the complete independent contracts.

The live interface is:

```sh
build/blocksmith_server --host 127.0.0.1 --port 25565 --players 2 --world ./world
python3 tests/wire.py --server build/blocksmith_server --stage 12 --json
```

Bind loopback by default. Print a readiness message only after successful bind
and listen. Report startup and corrupt-save errors on stderr and return nonzero.
Accept only named, nonduplicated `--host`, `--port`, `--players`, and `--world`
options. Port is `1..65535`; players is `1..20` and defaults to two. `--help`
documents these options. `--check-config` prints the normalized defaults or
explicit values and exits without opening the world or a socket. Invalid input
must fail before world access.
SIGINT/SIGTERM must request orderly shutdown, flush accepted save work, close
sockets, and join threads. Tests choose an ephemeral port and isolated world.

Offline diagnostics avoid sockets, allowing serializer and concurrency checks
in restricted environments. Output files contain ordinary uncompressed framed
protocol packets, except the explicitly compressed fixture in stage 59.

| Stage | Diagnostic interface | Observable result |
| --- | --- | --- |
| 01, 04 | `--help`, `--check-config`, invalid option probes | Stable defaults; exact full-token parsing; reject duplicate, unknown, missing, malformed, and out-of-range host/port/player values before world access. |
| 23 | `--dump-nbt FILE`, `--validate-nbt FILE` | Encode and validate a bounded NBT root (`TAG_End` or `TAG_Compound`), types 1–12, big-endian primitive/array lengths, and depth, element, byte, and trailing-data limits. Python compares the encoder output with an independently specified all-tag vector. |
| 24 | `--dump-palette-probe FILE --world DIR` | Chunk `(0,0)`, dynamic section mask, contiguous palette bit packing, sky/block light, biomes, and block-entity count. Synthetic palette states exist only in this in-memory diagnostic fixture and never enter the save format. |
| 26 | `--dump-chunk-view FILE` | Production interest-set transitions: 81 clipped spawn chunks; unload and reload exactly nine edge chunks; no changes within a chunk; negative positions use floor-based chunk coordinates. |
| 28 | `--dump-player-packets FILE` | Named-player spawn, entity teleport, and negative-coordinate block change. Fixture entity ID is 42, position is `(-12.25,70.5,9.75)`, yaw/pitch are zero, and block `(-1,64,-1)` has state 32. |
| 29 | `--self-test-place DIR` | Feed creative slot selection, face-based placement, negative-coordinate placement and breaking through the production packet handler; persist the resulting world. The Python test reloads glass at `(5,63,5)`. |
| 31 | `--world DIR --set-block X Y Z STATE`, `--world DIR --get-block X Y Z` | Set persists atomically; get prints the decimal state and newline. Corrupt, truncated, unsupported, or unreadable saves return nonzero with a useful diagnostic. |
| 32 | `--dump-stats-probe FILE`; `/stats` in Play | Production chat command emits a stable snapshot of process-lifetime join, accepted-movement, edit, and chat counters; counters saturate instead of wrapping, and online count is read from simulation-owned sessions. |
| 49 | `--self-test-chunk-workers` | Bounded chunk-job submission and completion, futures, queue saturation rejection, close wakeup, and joined worker shutdown. `--dump-worker-revision FILE WORLD_DIR` delays a production chunk job, applies a block edit, then writes the actual framed result; Python independently verifies that the stale snapshot was discarded and the updated chunk was delivered. `--dump-chunk-view FILE` additionally emits `unload-before-worker-result` and `discard-unloaded-worker-result` snapshots at stage49, proving a delayed result is dropped after unload. These worker snapshots are not required by the earlier stage26 contract. The live server routes completed immutable-snapshot chunks to the simulation owner through a bounded result queue. |
| 54 | `--self-test-save-worker DIR`, `--self-test-runtime-queues` | Concurrent producers, a final persisted snapshot, saturation rejection, FIFO drain, close wakeup, joined shutdown, and production keepalive deadline decisions under an injected clock. |
| 59 | `--dump-compression FILE`, `--self-test-decompression` | Compress packet ID `0x55` with 300 bytes repeating `ABCDEFG` at threshold 256; reject oversized output, truncated/trailing streams, and invalid threshold envelopes. |
| 25, 26, 27, 28, 29, 30, 31, 59, 60 | `python3 tests/wire.py --stage STAGE --json` | Live login/compression/chunk delivery and border streaming, two-client visibility and movement, creative placement/breaking and whitelist rejection, JSON-safe chat/commands/statistics, persistence across restart, malformed frames, churn, slow-reader responsiveness, and compressed chunks; requires loopback sockets. |

`--set-block` accepts only whitelisted metadata-zero states. Stage 24 uses a
separate in-memory palette fixture to force five-bit values across 64-bit
boundaries; those synthetic states never pass through save loading. Keep the
bounded world and creative placement rules in [WORLD_CONTRACT.md](WORLD_CONTRACT.md).

Run an offline contract with:

```sh
python3 tests/offline.py --server build/blocksmith_server --stage 31 --json
```

Both test runners emit JSON and exit zero only for `passed`. `unsupported`
means the environment cannot execute the check; it is not successful evidence.
Diagnostic self-checks supplement the Python observations. Their success alone
does not prove live queue behavior, real clients, sanitizer cleanliness, or
complete protocol coverage. Required client observations are specified in
[CLIENT_ACCEPTANCE.md](CLIENT_ACCEPTANCE.md).
