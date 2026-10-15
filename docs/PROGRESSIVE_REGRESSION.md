# Progressive server regression gates

`tests/progressive.py` runs real wire and offline contracts against one already
built implementation. `--through` is cumulative: each later gate reruns the
checks from every earlier gate. The script records the binary SHA-256 and a
source fingerprint for the root used to build it. Pass `--implementation-root`
explicitly when that source is outside the course workspace; it must contain
`src` (with optional `include`) or `learner/src`/`learner/include`.

Build first, then run a milestone, for example:

```sh
cmake --build build --target blocksmith_server
python3 tests/progressive.py --server build/blocksmith_server \
  --implementation-root . \
  --through multiplayer \
  --snapshot-dir .blocksmith/snapshots/multiplayer-$(date +%s)
```

The gates are:

| Gate | Cumulative contracts |
|---|---|
| `status` | VarInts, strings, framing, TCP listener, handshake, status/ping |
| `login` | Status plus offline login and chunk stream (compression remains optional until stage 59) |
| `multiplayer` | Login plus the offline movement-state probe, visibility/replication, placement/breaking, chat/commands, and persistence restart |
| `workers` | Previous wire contracts plus bounded worker and persistence queues, completion, saturation, and shutdown |
| `compression` | Previous contracts plus offline zlib/threshold validation and live compressed login/chunk traffic |
| `resilience` | Previous contracts plus malformed frames, connection churn, and slow-reader responsiveness |

Each runner gets its own temporary world and a 100-second timeout. A gate is
`passed` only when every registered case passes and its subprocess exits zero.
`unsupported`, `missing`, and `failed` remain separate outcomes. A JSON receipt is a record of this run. `--snapshot-dir` copies the binary
and source tree from `--implementation-root` only when every gate passes; it
refuses to overwrite an existing snapshot. Keep one directory per milestone so later changes can
be compared to the actual previously validated configuration. The script
does not replace real-client evidence or the stage review ledger.
