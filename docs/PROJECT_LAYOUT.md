# How to lay out your server

The course gives you a working build and almost no structure on purpose: you decide how the
server is organized, and the layout should grow as the code does. This guide is the convention
to start from. Stage 02 (compilation and linking) and stage 05 (headers and shared
definitions) teach the mechanics behind it.

## What the build already does

| Path | Role |
|------|------|
| `learner/src/*.cpp` | Every `.cpp` here is compiled into the `blocksmith_server` executable. Exactly one file defines `main`. |
| `learner/include/blocksmith/*.hpp` | Headers, included as `#include "blocksmith/NAME.hpp"`. |
| `learner/labs/NN.cpp` | One companion lab per stage; each builds into its own tiny test program. |
| `learner/investigations/NN/` | Compiler experiments for stage NN (accept/reject probes). |

## Recommended shape as the server grows

```text
learner/
  include/blocksmith/
    config.hpp        // Config, Config::parse(args, env)  -- stage 01
    varint.hpp        // VarInt encode/decode               -- stage 07
    frame.hpp         // FrameParser                        -- stage 09
    packets.hpp       // packet structs and ids
    world.hpp         // chunks, blocks
    server.hpp        // Server::start(Config)
  src/
    main.cpp          // parse argv, build Config, call Server::start. Nothing else.
    config.cpp
    varint.cpp
    frame.cpp
    world.cpp
    server.cpp
```

## Rules that keep it understandable

1. **One concept per header/source pair.** `frame.hpp` declares, `frame.cpp` defines. Callers
   include only the header.
2. **`main.cpp` stays tiny.** It wires things together; logic lives in testable units.
3. **Headers declare, sources define** (stage 05): put definitions in a header only if they are
   `inline`, `constexpr`, or templates. Add include guards or `#pragma once`.
4. **Wrap everything in the `blocksmith` namespace** (stage 03). Do not use `using namespace` in
   headers.
5. **Depend downward.** `server` may use `frame`, `varint`, `world`; `varint` must not know about
   `server`. If two units need each other, extract the shared piece into a third.
6. **Pure logic separate from I/O.** Parsing and validation take bytes/strings and return values
   or errors (see the `Config::parse` interface in stage 01). Sockets, files and threads sit in a
   thin layer around them. This is what makes the lab functions and the unit tests possible.
7. **Reuse lab code deliberately.** A lab file is a standalone target. Move shared logic into a
   header under `include/blocksmith/` and include it from both the lab and `src/`, instead of
   copying it.

## When you add a file

`learner/src/*.cpp` is globbed with `CONFIGURE_DEPENDS`, so rebuild and CMake picks up new
sources. New headers need no build change. If you add a second executable or a library, edit
the root `CMakeLists.txt`; stage 02 shows how targets and linking work.
