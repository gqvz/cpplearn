# Source inventory audit

This audit describes source discovery, freezing, and current objective evidence. It does not claim the course or server is complete. An objective is covered only when an original explanation, a specific learner exercise, and a valid review or automated check are linked in the generated ledger.

In **Build the server**, every reviewed source objective is scoped to its
teaching lab. The lab brief specifies a server component and a change or
experiment, and the lab checklist presents the rules to demonstrate with
that code. The project coverage test compares the full set of source IDs,
concept IDs, and teaching assignments against the frozen inventories.

## RIP Tutorial PDF

The supplied `cplusplus.pdf` has 897 pages and PDF metadata dated 2019-01-18. Its extracted text is `sources/riptutorial.txt`. The inventory includes all 147 numbered chapter headings and 1,178 table-of-contents topics. Each topic records its printed page and the corresponding 1-based PDF page, recovered from page footers; for example, printed page 27 is PDF page 70. The PDF and text extraction are fingerprinted in `course_data/coverage-riptutorial.json`.

The TOC clips Chapter 100's long title. The inventory reconstructs it from the wrapped chapter heading in the PDF body as “Side by Side Comparisons of classic C++ examples solved via C++ vs C++11 vs C++14 vs C++17”.

Authored overlays provide body-reviewed teaching and valid exercise/review mappings for all 1,178 topic objectives across all 147 chapters. The inventory is coverage-complete by its evidence rules. Historical technical claims in the source remain qualified against the applicable C++ standard and compiler documentation in the authored labs.

## LearnCpp

On 2026-10-07, the live LearnCpp table of contents was captured and all 356 displayed curriculum links were followed. This includes the optional chapter, appendices, summary and quiz pages, project, and listed deprecated articles. The inventory uses the table of contents as its primary source and stores each captured title, exact URL, and retrieval date.

Full numbered text extractions were captured for all 356 entries. “24.2 — Basic inheritance in C++” required opening its HTTP URL, which redirected to the canonical HTTPS page; the ledger records that transport detail while keeping the canonical lesson URL as its stable identity. For each entry, SHA-256 covers the extracted numbered article body from the H1 through the line before the next/back navigation, joined with LF and encoded as UTF-8. It fingerprints extracted text, not raw HTML. Cached numbered lines used for authoring are under the ignored `sources/cache/learncpp-lines/` directory and are excluded from the learner package.

The authored LearnCpp overlays cover 949 distinct source objectives with valid exercise/evidence mappings. They include source-grounded objectives for chapters 0–28, the optional chapter, appendices, quiz and project objectives, and the C++14, C++17, C++23, and `constexpr`/`consteval` feature labs. The 356-entry inventory is coverage-complete by its evidence rules. A source objective counts only when an author has read the complete captured lesson body and linked original teaching, a specific exercise, and a valid review or executable check.

## Current counts and regeneration

- `course_data/coverage-riptutorial.json`: 147 chapters, 1,178 topic objectives, all reviewed with valid exercise/evidence mappings; source freeze and evidence coverage complete.
- `course_data/coverage-learncpp.json`: 356 links, 949 distinct objectives, all reviewed with valid exercise/evidence mappings; 356 full extracted-body hashes; source freeze and evidence coverage complete.
- `course_data/coverage-concepts.json`: all 2,127 objective-level records have source references, stages, evidence, version qualifications, corrections, and declared duplicate links. The semantic reconciliation ledger contains 91 body-grounded shared concept groups and 286 explicit source-specific decisions, covering all 2,127 records (1,578 shared assignments and 549 unique assignments). Every unique objective receives a stable source-local concept ID, and its decision group and related shared concepts remain traceable. Both source-level teaching evidence and cross-source reconciliation are complete by the ledger's evidence rules.
- `course_data/concept_reconciliation.json` stores exact objective IDs, source-specific rationales, authored review state, and provenance for every reconciliation overlay (path, overlay SHA-256, source snapshot hash, authoring-baseline master hash, and row count). Shared groups require references from both sources. Unique decisions retain a source-local identity and rationale; their related concept IDs preserve the shared rules that an integrated source-specific task exercises. `tools/reconcile_concepts.py` expands curated selectors and overlays, verifies objective identities/counterparts/related concepts, and rejects duplicate or empty mappings.
- `sources/learncpp_toc_snapshot.json` preserves the title/URL table-of-contents capture without article bodies.
- `sources/learncpp_body_hashes.json` records per-page hash state, extraction basis, and full-line coverage counts.
- `course_data/authored/` contains source-grounded lesson overlays. The generated ledgers merge these overlays and rebuild their stage crosswalks.
- `tools/freeze_sources.py` regenerates the inventories from the frozen source metadata, PDF/text inventory, and authored overlays. If `sources/riptutorial.txt` is absent, it attempts extraction with `pdftotext` when `cplusplus.pdf` is present.

These inventory counts describe source discovery and concept evidence, not completion of the playable server or all final acceptance criteria. LearnCpp hashes cover extracted numbered lesson text rather than raw HTML; the transport redirect for the affected 24.2 page is retained in the capture metadata.
