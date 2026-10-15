# LearnCpp appendices and historical overview labs

This companion translates the captured appendices and standards overviews into original server exercises. See the frozen URL/title/body-hash metadata in `coverage-learncpp.json`; C++ feature support is recorded per compiler/library and never inferred solely from a standard-mode flag.

## Appendix A: libraries and FAQ investigations

Static linking places selected library object code into the executable; shared linking retains a runtime-loaded object. The `59a.static-link` and `59a.shared-link` tasks inspect commands, symbols, and runtime dependencies. The old Visual Studio and Code::Blocks guides teach the same conceptual steps—headers, compile include paths, link inputs, and runtime search—but their UI instructions are historic. `59a.lcA2_ide_to_cmake` and `59a.lcA3_ide_to_cmake` translate those steps into the course's CMake/Linux build.

The FAQ objectives each become a small independent investigation. They cover namespace qualification, direct includes, undefined behavior and misleading outputs, compiler diagnostics, header self-containment, translation-unit boundaries, the special `main` return rule, CTAD, top-level const on values, required versus optional constant evaluation, side-effect sequencing, and a reference-guided practice plan. The relevant tasks are named `*.lcA4_*` or attached to the source-specific behavior task in their stage.

## Appendix F: constexpr and consteval

A constexpr function is permitted to participate in constant evaluation, but a call is guaranteed to run at compile time only when the context requires a constant expression. A consteval function requires immediate evaluation. The F.1/F.2/F.4 and summary tasks use accepted/rejected probes, runtime comparisons, and local mutation in a constant-evaluated function. The tests state the required context and do not confuse implementation optimization with a language guarantee.

## Appendix B.1: C++11 feature survey

The B.1 objectives map the article's distinct feature list into existing focused stages: type deduction, Unicode code-unit types, constexpr/decltype, defaulted/deleted and delegating members, scoped enums, explicit template instantiation, lambdas, integer width, move operations, `noexcept`, `nullptr`, `override`/`final`, range-for, rvalue references, `static_assert`, initializer lists, trailing return types, aliases, uniform initialization, user-defined literals, parameter packs, nested template closers, thread-local state, unordered lookup, seeded random generation, reference wrappers, regex, removed `auto_ptr`, tuples, and unique ownership. Historical language comparisons use C++03/11 compile modes where supported; the main server remains C++20.

## Appendix B.4: C++20 feature survey

Each feature in the C++20 overview has an independent task in stage 65b or a directly relevant existing stage: abbreviated templates, chrono time zones, concepts, constexpr RTTI/virtual/try behavior, `constinit`, coroutines, designated initializers, immediate functions, modules, ranges/views, `std::erase`, `make_shared` arrays, `map::contains`, `span`, formatting, structural string template arguments, three-way comparison, and scoped enums. Each task records a compiler/library mode and either a test or an explicit unsupported result. A missing capability remains analysis evidence, never a passing executable test.

## Appendix C: course completion

The concluding page is used as a reflection exercise: consult the ledger, choose one next topic, cite a current primary reference, and design a small original server experiment. It does not imply that source coverage or server completion is already achieved.
