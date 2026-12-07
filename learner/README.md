# Your implementation

`src/main.cpp` and `labs/*.cpp` are intentionally unfinished. Nothing in this
directory implements the Minecraft server. Build and run one stage at a time:

```sh
cmake -S .. -B ../build && cmake --build ../build -j
ctest --test-dir ../build -R lab_01 --output-on-failure
```

Or open the workspace (`python3 -m blocksmith` from the repository root) and run the stage there. Each
lab implements `blocksmith::solve(std::string_view)` and is built separately.
The runner compares exact returned text, without adding a newline. It launches a
fresh process per case; do not depend on state across cases. Lab output tests
cannot determine whether you used the required language feature. Explain and
demonstrate those choices in the stage review.

Main project code belongs in `src/` and public headers in `include/blocksmith/`.
See [docs/PROJECT_LAYOUT.md](../docs/PROJECT_LAYOUT.md) for how to organize files and folders as the server grows.
CMake builds every `src/*.cpp` into `blocksmith_server`; avoid extra `main`
functions there. Helpers shared with labs should go in headers or be added to
the appropriate lab target explicitly. You may change the scaffold structure as
your design evolves. Keep the published executable and wire interfaces stable.

The final server accepts `--host 127.0.0.1 --port PORT --world DIRECTORY`.
It must report readiness and exit cleanly on SIGINT/SIGTERM. Use loopback and
offline login by default. Do not add authentication or encryption to this course.
Minecraft Java 1.12.2 clients use protocol 340; newer client versions are outside
the contract. See `docs/PROTOCOL.md` for verified packet facts and current test
scope.

Store investigations under `investigations/STAGE/`. Expected-rejection cases
must fail for the requested reason, not an unrelated syntax or link error.
Do not execute a dangling reference, data race, uninitialized read, or inactive
union-member read to obtain a particular result. Repair unsafe cases before
execution, and explain the original failure with the standard's rules.

Write review notes under a location you choose, then use:

```sh
# in the workspace: stage 14a -> Review evidence, stage 66 -> Real-client evidence
```

These record **self-reported** evidence, never an automated or instructor review.
The CLI hashes the report and relevant implementation; changes make the current
record stale while preserving history. No prerequisite locks prevent direct
stage access.
