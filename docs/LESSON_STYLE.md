# Lesson style guide

Lessons live in `course_data/lessons/NN.md`. The generated source crosswalk is separate
(`NN.sources.md`) and is never edited by hand. A lesson teaches; it is not an audit record.

## Principles

- **Teach the concept first.** A learner who has not read the LearnCpp/RIP article should be able
  to follow the lesson, then use the reading list for depth.
- **Tie everything to the server.** Say where the concept appears in the Minecraft 1.12.2
  (protocol 340) server and what breaks without it.
- **Show real, compilable C++20.** Every code block is either a complete program or a clearly
  marked fragment. Complete programs must compile with `g++ -std=c++20 -Wall -Wextra -pedantic`
  and the stated output must be what they print.
- **Be concrete.** Prefer one precise example with real numbers (bytes, packet ids, ports) over
  three paragraphs of abstraction. Name the standard's rule when behavior is defined by it.
- **Stay short.** Target 4-9 KB. No filler, no restating the contract three times.
- **Never reveal the solution** to the companion lab or server milestone. Teach the idea with a
  *different* example.

## Required structure (headings are matched by tooling; keep them exactly)

```markdown
# NN — Title

**State:** original lesson body reviewed; source evidence is tracked in the frozen coverage ledgers.

## Objective and prerequisites
## Reading
<!-- BLOCKSMITH_SOURCE_SYNC_START -->
<!-- BLOCKSMITH_SOURCE_SYNC_END -->

## Explanation and server application
(concept teaching; use ### subsections; include "### Worked example" and "### Common mistakes")

## Required work and behavior
(server milestone, companion lab contract + one example, investigations, review questions)

## Boundary cases to handle
## Hints
```

- `## Reading` must contain only the two sync markers (generated content goes there).
- `## Hints` holds exactly the stage's three hints from `course_data/stages.json`, verbatim, as
  `1. **Conceptual:** ...`, `2. **Structural:** ...`, `3. **Pseudocode:** ...`.
- Preserve every `<!-- ...:start -->` ... `<!-- ...:end -->` block (design probes and similar)
  byte-for-byte, with its heading and links, inside "Required work and behavior".
- Preserve links to `../../docs/*.md` and `../../learner/investigations/NN/*` that already exist.
- Do not mention a command-line `./course` tool; it no longer exists. Say "run the stage in the
  workspace" (`python3 -m blocksmith`).

## Companion lab contract

Copy the lab description from the stage's `NN.lab` exercise in `course_data/stages.json`
faithfully, then add one worked input/output example whose output you verified.
