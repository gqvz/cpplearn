# Build a Minecraft server

Build a small Minecraft 1.12.2 server in working increments. Run the workspace with `python3 -m blocksmith` and open **Build the server**.

The automated checks exercise the server executable and its shared code. In the workspace, each milestone includes its C++ project labs under **Build and verify**. Each lab applies source objectives to the server and asks you to record the results.

## Milestones

### Start the server

- [Normalize startup configuration](01.md) — stage 01, offline check
- [Reject invalid configuration](04.md) — stage 04, offline check

### Open the connection and answer status

- [Accept and stop cleanly](10.md) — stage 10, loopback lifecycle check
- [Encode protocol integers](07.md) — stage 07, shared-core unit check
- [Encode protocol strings](08.md) — stage 08, shared-core unit check
- [Frame arbitrary TCP reads](09.md) — stage 09, shared-core unit check
- [Track the handshake state](11.md) — stage 11, wire check
- [Respond to status and ping](12.md) — stage 12, wire check

### Log in and see the world

- [Encode structured metadata](23.md) — stage 23, offline check
- [Serialize chunk data](24.md) — stage 24, offline check
- [Complete offline login](25.md) — stage 25, wire check
- [Stream the nearby chunks](26.md) — stage 26, offline and wire checks

### Make the world interactive

- [Apply player movement](27.md) — stage 27, offline and wire checks
- [Show players to one another](28.md) — stage 28, offline and wire checks
- [Place and break blocks](29.md) — stage 29, offline and wire checks
- [Chat, commands, and server limits](30.md) — stage 30, wire check
- [Keep edits after restart](31.md) — stage 31, offline and wire checks
- [Expose live server statistics](32.md) — stage 32, offline check

### Keep the server responsive

- [Build chunks on workers safely](49.md) — stage 49, offline check
- [Drain save and runtime queues](54.md) — stage 54, offline check
- [Compress large packets](59.md) — stage 59, offline and wire checks
- [Survive malformed traffic and slow readers](60.md) — stage 60, wire check

## How to work through a milestone

1. Open the next behavior and edit the server under `learner/` in your editor.
2. Work through the project labs to exercise the C++ rules for that feature. Use **Test this milestone only** while iterating and save a report for each lab.
3. Use **Test through milestone** to check the behavior and every earlier milestone on the same build. Wire checks use loopback sockets and isolated world directories.
4. After the last automated milestone, [playtest with two vanilla clients](../../docs/CLIENT_ACCEPTANCE.md).

The [server check reference](../../docs/SERVER_CHECKS.md) defines the diagnostic interfaces.

Use the production target for changes the server needs. For comparisons,
compile a small executable against the same headers or feed it the same
packet, chunk, or save fixture. Record the language mode and result for
compile-only investigations. Keep intentionally rejected or unsupported
variants out of the normal server build.
