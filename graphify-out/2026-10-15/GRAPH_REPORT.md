# Graph Report - cpplearn  (2026-10-15)

## Corpus Check
- Large corpus: 369 files · ~1,972,526 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 1715 nodes · 2586 edges · 237 communities (59 shown, 178 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 182 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Web UI Frontend
- Server Stdlib Plumbing
- Offline Course Runner
- Strings and Protocol Text
- Dependency Lock Metadata
- Classes and Const Correctness
- CMake Build Targets
- Move Semantics and RAII
- Course CLI Tooling
- Testing and Debugging
- Algorithms and Statistics
- Variadic Templates
- Undefined Behavior Lab
- Offline Entry and Authoring
- Numeric Codecs and Bits
- Scope and Namespaces
- Headers and Shared Definitions
- Compilation and Linking
- Lifetime Bug Diagnosis
- Standards and Acceptance Audit
- Web API Tests
- Instructor and Packaging Scripts
- Containers and Arrays
- Source Freeze and Reconciliation
- World and Chunk Streaming
- Generic Codecs and Templates
- Numeric Conversions
- Constexpr and Constants
- Lab Solve Stubs
- Progress Validation Tests
- Community 30
- Community 31
- Community 32
- Community 33
- Community 34
- Community 35
- Community 36
- Community 37
- Community 38
- Community 39
- Community 40
- Community 42
- Community 43
- Community 44
- Community 45
- Community 46
- Community 47
- Community 48
- Community 49
- Community 50
- Community 51
- Community 52
- Community 54
- Community 55
- Community 56
- Community 57
- Community 58
- Community 59
- Community 60
- Community 61
- Community 62
- Community 63
- Community 64
- Community 65
- Community 66
- Community 67
- Community 68
- Community 69
- Community 70
- Community 71
- Community 72
- Community 73
- Community 74
- Community 75
- Community 76
- Community 77
- Community 78
- Community 79
- Community 80
- Community 81
- Community 82
- Community 83
- Community 84
- Community 85
- Community 86
- Community 87
- Community 88
- Community 89
- Community 90
- Community 91
- Community 92
- Community 93
- Community 94
- Community 95
- Community 96
- Community 97
- Community 98
- Community 99
- Community 100
- Community 101
- Community 102
- Community 103
- Community 104
- Community 105
- Community 106
- Community 107
- Community 108
- Community 109
- Community 110
- Community 111
- Community 112
- Community 113
- Community 114
- Community 115
- Community 116
- Community 117
- Community 118
- Community 119
- Community 120
- Community 121
- Community 122
- Community 123
- Community 124
- Community 125
- Community 126
- Community 127
- Community 128
- Community 129
- Community 130
- Community 131
- Community 132
- Community 133
- Community 134
- Community 135
- Community 136
- Community 137
- Community 138
- Community 139
- Community 140
- Community 230

## God Nodes (most connected - your core abstractions)
1. `run_wire_case()` - 26 edges
2. `escapeHtml()` - 23 edges
3. `WebApiTests` - 22 edges
4. `Lesson 02 - Compilation and linking` - 20 edges
5. `Lesson 05 - Headers and shared definitions` - 20 edges
6. `renderContext()` - 19 edges
7. `main()` - 18 edges
8. `Lesson 07 - Numeric codecs and VarInts` - 18 edges
9. `main()` - 17 edges
10. `ProgressTests` - 17 edges

## Surprising Connections (you probably didn't know these)
- `LearnCpp 0.9 Build configurations` --conceptually_related_to--> `Blocksmith CMake project`  [INFERRED]
  course_data/lessons/01.md → CMakeLists.txt
- `LearnCpp 0.11 Warning and error levels` --conceptually_related_to--> `Blocksmith CMake project`  [INFERRED]
  course_data/lessons/01.md → CMakeLists.txt
- `LearnCpp 0.10 Compiler extensions` --conceptually_related_to--> `Blocksmith CMake project`  [INFERRED]
  course_data/lessons/01.md → CMakeLists.txt
- `LearnCpp 0.12 Choosing a language standard` --conceptually_related_to--> `Blocksmith CMake project`  [INFERRED]
  course_data/lessons/01.md → CMakeLists.txt
- `Stage 01 Startup and configuration` --conceptually_related_to--> `Final project: 9x9 flat creative Overworld server`  [INFERRED]
  course_data/lessons/01.md → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Compiler configuration lessons in stage 01** — course_data_lessons_01_build_configurations, course_data_lessons_01_language_standard, course_data_lessons_01_compiler_extensions, course_data_lessons_01_warning_levels [INFERRED 0.85]
- **Executables linking blocksmith_core** — cmakelists_blocksmith_server, cmakelists_protocol_unit, cmakelists_codec_benchmark, cmakelists_blocksmith_core [EXTRACTED 1.00]
- **Header, guard, and ODR interplay** — course_data_lessons_02_header_files, course_data_lessons_02_header_guards, course_data_lessons_02_odr, course_data_lessons_02_translation_unit [EXTRACTED 0.95]
- **Toolchain configuration settings** — course_data_lessons_02_build_configurations, course_data_lessons_02_language_standard, course_data_lessons_02_compiler_extensions, course_data_lessons_02_warnings [INFERRED 0.85]
- **Mechanisms governing multi-translation-unit definitions** — course_data_lessons_03_header_guards, course_data_lessons_03_inline, course_data_lessons_03_linkage, course_data_lessons_03_odr, course_data_lessons_03_declaration_vs_definition [INFERRED 0.85]
- **Tools that control name visibility and collisions** — course_data_lessons_03_namespaces, course_data_lessons_03_block_scope, course_data_lessons_03_unnamed_namespace, course_data_lessons_03_shadowing [INFERRED 0.85]
- **Chapter 1 foundational concepts reinforced in lesson 04** — course_data_lessons_04_statements_program_structure, course_data_lessons_04_objects_variables, course_data_lessons_04_initialization_vs_assignment, course_data_lessons_04_expressions_operators, course_data_lessons_04_iostream_extraction, course_data_lessons_04_comments_whitespace_naming [EXTRACTED 1.00]
- **Argument validation flow** — course_data_lessons_04_argv_contract, course_data_lessons_04_parse_args, course_data_lessons_04_checked_numeric_conversion, course_data_lessons_04_untrusted_input_validation [INFERRED 0.85]
- **Mechanisms for sharing definitions across translation units** — course_data_lessons_05_header_files, course_data_lessons_05_header_guards, course_data_lessons_05_inline_functions_variables, course_data_lessons_05_external_linkage, course_data_lessons_05_odr [INFERRED 0.85]
- **Scope, linkage, and duration classification of names** — course_data_lessons_05_scope_duration_linkage, course_data_lessons_05_internal_linkage, course_data_lessons_05_external_linkage, course_data_lessons_05_block_scope_shadowing, course_data_lessons_05_global_variables [INFERRED 0.75]
- **Integrated debugger investigation toolkit** — course_data_lessons_06b_breakpoints, course_data_lessons_06b_stepping, course_data_lessons_06b_call_stack, course_data_lessons_06b_watch_variables [EXTRACTED 0.95]
- **Build configuration policy for consistent diagnostics** — course_data_lessons_06_build_configurations, course_data_lessons_06_language_standard_and_extensions, course_data_lessons_06_warning_levels [INFERRED 0.85]
- **Unspecified behavior investigations** — course_data_lessons_06a_unspecified_behavior, course_data_lessons_06a_static_init_order, course_data_lessons_06a_argument_evaluation_order, course_data_lessons_06a_moved_from_state, course_data_lessons_06a_casts_and_pointer_order [EXTRACTED 0.90]
- **LearnCpp chapter 6 operator topics** — course_data_lessons_07_arithmeticoperators, course_data_lessons_07_remainderexponentiation, course_data_lessons_07_incrementdecrement, course_data_lessons_07_commaoperator, course_data_lessons_07_conditionaloperator, course_data_lessons_07_relationaloperators, course_data_lessons_07_logicaloperators, course_data_lessons_07_operatorprecedence [EXTRACTED 1.00]
- **Bit manipulation toolkit** — course_data_lessons_07_bitwiseoperators, course_data_lessons_07_bitmasks, course_data_lessons_07_bitset, course_data_lessons_07_binarydecimalconversion [EXTRACTED 1.00]
- **VarInt codec implementation flow** — course_data_lessons_07_varint, course_data_lessons_07_twoscomplement, course_data_lessons_07_bytespanreader, course_data_lessons_07_varintacceptancecases [INFERRED 0.85]
- **Numeric boundary concepts of stage 07a** — course_data_lessons_07a_integral_promotions, course_data_lessons_07a_usual_arithmetic_conversions, course_data_lessons_07a_signedness, course_data_lessons_07a_narrowing, course_data_lessons_07a_remainder, course_data_lessons_07a_overflow [EXTRACTED 1.00]
- **Protocol string to framing to socket to handshake pipeline** — course_data_lessons_08_stage, course_data_lessons_09_stage, course_data_lessons_10_stage, course_data_lessons_11_stage [INFERRED 0.85]
- **Branching control-flow source topics** — course_data_lessons_12_lc8_if_problems, course_data_lessons_12_lc8_if_blocks, course_data_lessons_12_lc8_constexpr_if, course_data_lessons_12_lc8_switch_basics, course_data_lessons_12_lc8_switch_fallthrough [INFERRED 0.85]
- **String ownership and view source topics** — course_data_lessons_12_lc5_string, course_data_lessons_12_lc5_string_view, course_data_lessons_12_lc5_string_view_2 [INFERRED 0.85]
- **Constructor design concepts** — course_data_lessons_13_constructors, course_data_lessons_13_default_constructors, course_data_lessons_13_member_initializer_order, course_data_lessons_13_delegating_constructors, course_data_lessons_13_default_member_init [EXTRACTED 0.90]
- **Const-correct API design** — course_data_lessons_13_const_member_functions, course_data_lessons_13_accessors, course_data_lessons_13_const_value_params, course_data_lessons_13_const_configuration_probe, course_data_lessons_13_const_mutation_probe [INFERRED 0.85]
- **Borrowed-view lifetime hazards** — course_data_lessons_14_return_alias_lifetime, course_data_lessons_14_temporary_lifetime_extension, course_data_lessons_14a_dangling_view, course_data_lessons_14a_string_view, course_data_lessons_14a_span [INFERRED 0.85]
- **Ownership special-member semantics** — course_data_lessons_15_special_member_functions, course_data_lessons_15_copy_and_swap, course_data_lessons_15_move_assignment, course_data_lessons_15_moved_from_state, course_data_lessons_15_rule_of_zero [INFERRED 0.85]
- **Pointer and reference parameter contracts** — course_data_lessons_14_pointers, course_data_lessons_14_pointer_constness, course_data_lessons_14_pass_by_address, course_data_lessons_14_pass_by_const_reference, course_data_lessons_14_in_out_parameters [INFERRED 0.75]
- **Standard smart pointer ownership types** — course_data_lessons_16_unique_ptr, course_data_lessons_16_shared_ptr, course_data_lessons_16_weak_ptr [EXTRACTED 1.00]
- **Special members and relocation guarantees** — course_data_lessons_15a_rule_of_five, course_data_lessons_15a_noexcept_move, course_data_lessons_15a_move_if_noexcept [INFERRED 0.85]
- **Exception boundary translation flow** — course_data_lessons_17_exception_hierarchy, course_data_lessons_17_rethrow_nested, course_data_lessons_17_catch_all_boundary, course_data_lessons_17_exception_handling [INFERRED 0.85]
- **Lifetime-bug diagnosis concepts** — course_data_lessons_18_dangling_reference, course_data_lessons_18_stack_lifetime, course_data_lessons_18_dangling_ownership, course_data_lessons_18_callback_lifetime [INFERRED 0.85]
- **Multi-value result interface techniques** — course_data_lessons_19_multiple_return_values, course_data_lessons_19_structured_bindings, course_data_lessons_19_variable_length_results [EXTRACTED 1.00]
- **Unordered registry design: hash, equality, rehash, sorted snapshot** — course_data_lessons_21_hash_equality, course_data_lessons_21_rehash_invalidation, course_data_lessons_21_sorted_snapshot, course_data_lessons_21_chunk_registry [INFERRED 0.85]
- **Array extent: decay, std::array, reference_wrapper** — course_data_lessons_20a_array_decay, course_data_lessons_20a_std_array, course_data_lessons_20a_reference_wrapper [INFERRED 0.75]
- **Five design patterns in lesson 34** — course_data_lessons_34_observer, course_data_lessons_34_factory, course_data_lessons_34_adapter, course_data_lessons_34_builder, course_data_lessons_34_pimpl [EXTRACTED 1.00]
- **Object relationship kinds** — course_data_lessons_32b_composition, course_data_lessons_32b_aggregation, course_data_lessons_32b_association, course_data_lessons_32b_dependency [EXTRACTED 1.00]
- **Lessons 35-38 prerequisite chain** — course_data_lessons_35, course_data_lessons_36, course_data_lessons_36a, course_data_lessons_37, course_data_lessons_38 [EXTRACTED 1.00]
- **constexpr / consteval / constinit contrast** — course_data_lessons_39_constexpr, course_data_lessons_39_consteval, course_data_lessons_39_constinit [EXTRACTED 1.00]
- **Mechanisms for constraining templates** — course_data_lessons_42_type_traits, course_data_lessons_42_sfinae, course_data_lessons_42_concepts, course_data_lessons_42_detection_idiom [INFERRED 0.85]
- **Concurrency lesson sequence** — course_data_lessons_47, course_data_lessons_48, course_data_lessons_49, course_data_lessons_50 [INFERRED 0.85]
- **Performance engineering lessons** — course_data_lessons_53_openmp_benchmark, course_data_lessons_55_profiling, course_data_lessons_56_allocation_work_reduction [INFERRED 0.75]
- **Standards, behavior, and ABI lab sequence** — course_data_lessons_61, course_data_lessons_62, course_data_lessons_63, course_data_lessons_64, course_data_lessons_65, course_data_lessons_65a [EXTRACTED 0.95]
- **Server ownership pipeline** — docs_architecture_network_owner, docs_architecture_simulation_owner, docs_architecture_chunk_workers, docs_architecture_persistence_worker [EXTRACTED 0.95]
- **Codec contract components** — docs_codec_contract_varint, docs_codec_contract_string_codec, docs_codec_contract_frame_parser [EXTRACTED 0.95]
- **LearnCpp companion lab documents** — docs_learncpp_12_17_labs, docs_learncpp_25_28_labs, docs_learncpp_advanced_labs, docs_learncpp_appendices_labs, docs_learncpp_source_labs [INFERRED 0.85]
- **Benchmark and profiling investigation flow** — docs_performance_lab, docs_profiling_lab, docs_performance_lab_codec_benchmark, docs_profiling_lab_gprof [INFERRED 0.85]
- **C++ compile/run investigation lab documents** — docs_type_and_behavior_labs, docs_type_design_labs, docs_union_lab, docs_unnamed_types_lab [INFERRED 0.85]
- **Local web workspace UI, API and page** — docs_web_ui, docs_web_api, web_index [INFERRED 0.85]

## Communities (237 total, 178 thin omitted)

### Community 0 - "Web UI Frontend"
Cohesion: 0.08
Nodes (80): addMarkdownHeadingIds(), api(), automatedStageStatus(), bindCopyPaths(), bindEvidenceForms(), bindExerciseFilter(), bindGlobalEvents(), bindHints() (+72 more)

### Community 1 - "Server Stdlib Plumbing"
Cohesion: 0.06
Nodes (44): _all_source_objectives(), allowed_content_path(), _as_list(), _build_choices(), _ChangingProjectSnapshot, _course_payload(), CourseServer, create_server() (+36 more)

### Community 2 - "Offline Course Runner"
Cohesion: 0.12
Nodes (41): chunk_block_state(), chunk_view_snapshots(), main(), movement_snapshots(), nbt_all_types_vector(), nbt_name(), nbt_tag(), packed_value() (+33 more)

### Community 3 - "Strings and Protocol Text"
Cohesion: 0.05
Nodes (47): Byte length vs scalar count, Companion lab blocksmith::solve stage 08, Protocol string byte/char limits, read_protocol_string function, 17.10 C-style strings, 17.11 C-style string symbolic constants, 22.1 std::string and std::wstring, 22.3 std::string length and capacity (+39 more)

### Community 4 - "Dependency Lock Metadata"
Cohesion: 0.05
Nodes (41): cmake_exact, license, purpose, release_url, required, retrieved_at, source_sha256, source_url (+33 more)

### Community 5 - "Classes and Const Correctness"
Cohesion: 0.09
Nodes (34): Access control (class/struct, private/public), Accessors/getters preserving constness, BlockPos and Packet server value types, Class invariants, Companion lab: threshold filter of ID/value pairs, Probe 13.const_configuration (accept), Const member functions and const objects, Probe 13.const_mutation (reject) (+26 more)

### Community 6 - "CMake Build Targets"
Cohesion: 0.07
Nodes (32): blocksmith_core library, Blocksmith CMake project, blocksmith_server executable, codec_benchmark executable, course_infrastructure CTest, Optional GTest/Catch2 framework labs, lab_STAGE executables, protocol_unit test executable (+24 more)

### Community 7 - "Move Semantics and RAII"
Cohesion: 0.10
Nodes (33): Lesson 15a - Exception-safe relocation, Copy elision and NRVO (C++17 guaranteed prvalue elision), Shallow vs deep copy and copy assignment, Destructors, RAII and stack unwinding, Concept lab 15a.lab (move vs copy selection), std::move_if_noexcept relocation choice, Move constructors, move assignment and std::move, noexcept move operations as truthful contract (+25 more)

### Community 8 - "Course CLI Tooling"
Cohesion: 0.16
Nodes (24): audit(), build(), catalog(), check_runner_result(), compile_cases(), compiler_diagnostic_messages(), compiler_identity(), coverage() (+16 more)

### Community 9 - "Testing and Debugging"
Cohesion: 0.07
Nodes (31): Lesson 06 - Testing and debugging, assert and static_assert, Debug and Release build configurations, Code coverage limits, Error detection vs handling at boundaries, Classifying failures by build phase, IDE versus compiler toolchain, Language standard selection and compiler extensions (+23 more)

### Community 10 - "Algorithms and Statistics"
Cohesion: 0.08
Nodes (28): Lesson 32: Statistics and collection algorithms, nth_element median selection, Statistics snapshot and /stats counters, Standard library algorithm contracts (find, count_if, accumulate, binary search, permutation), Lesson 32a: Algorithm investigation, Ranking comparator (score desc, name asc), Selection sort, stable_sort and tie-breaking (+20 more)

### Community 11 - "Variadic Templates"
Cohesion: 0.08
Nodes (29): Lesson 43: Packs, folds, and index sequences, Fold expression, Parameter pack, std::index_sequence, Lesson 43a: Variadic interfaces, C-style ellipsis, Typed variadic logging, Lesson 44: Forwarding factories (+21 more)

### Community 12 - "Undefined Behavior Lab"
Cohesion: 0.10
Nodes (26): Lesson 61 Behavior classification, Defined/implementation-defined/unspecified/undefined behavior, Ill-formed code vs runtime UB, Valid test oracle asserts required property, Lesson 62 Union lifetime lab, std::variant checked access, Abstract tag-state union model, Union active member lifetime (+18 more)

### Community 13 - "Offline Entry and Authoring"
Cohesion: 0.13
Nodes (6): main(), main(), print_test(), main(), expand(), main()

### Community 14 - "Numeric Codecs and Bits"
Cohesion: 0.14
Nodes (24): Lesson 07 - Numeric codecs and VarInts, Arithmetic operators and integer overflow (learncpp 6.2), Fixed-width big-endian primitives (read_u16/read_u32), Binary/decimal integer conversion (learncpp O.4), Bit masks and clear-and-set updates (learncpp O.3), std::bitset bit flags (learncpp O.1), Bitwise operators and shifts (learncpp O.2), Bounded byte reader returning value plus consumed bytes (+16 more)

### Community 15 - "Scope and Namespaces"
Cohesion: 0.10
Nodes (22): Block scope and compound statements, blocksmith::protocol / world / server namespaces, Companion lab blocksmith::solve scope resolution, course_data/checks.json, Declaration vs definition and forward declarations, Function parameters, arguments and return values, Header files and include policy, Header guards and pragma once (+14 more)

### Community 16 - "Headers and Shared Definitions"
Cohesion: 0.15
Nodes (22): Lesson 05 - Headers and shared definitions, Blocks, local scope, and variable shadowing (LearnCpp 7.1, 7.3, 7.5, 2.5), Companion lab: blocksmith::solve dedupe header names in first-seen order, External linkage and extern variable declarations (LearnCpp 7.7), Forward declarations and definitions (LearnCpp 2.7), Functions, return values, parameters (LearnCpp 2.1-2.6), Global variables and why non-const globals are risky (LearnCpp 7.4, 7.8), Header files (LearnCpp 2.11) (+14 more)

### Community 17 - "Compilation and Linking"
Cohesion: 0.15
Nodes (21): Lesson 02 - Compilation and linking, Build configurations (Debug/Release), Build systems (CMake, make, Ninja), course_data/checks.json, Common C++ build problems, Companion lab: linker report grouping (blocksmith::solve), Compile/link pipeline, Compiler extensions and strict mode (+13 more)

### Community 18 - "Lifetime Bug Diagnosis"
Cohesion: 0.13
Nodes (22): Lesson 18 - Lifetime-bug diagnosis, Callback lifetime and double-close paths, Ownership loss, double delete, leaks with raw pointers, Dangling reference / pointer to local object, Destruction order, ASan and leak detection, Automatic storage lifetime and stack exhaustion, Lesson 19 - Coordinate types and layout (+14 more)

### Community 19 - "Standards and Acceptance Audit"
Cohesion: 0.12
Nodes (21): Lesson 65b: Standards and source reconciliation, C++14/17/20 introduction objectives (learncpp B.2-B.4), Storage class specifiers (mutable, register), Lesson 66: Acceptance and coverage audit, ABI and semaphore labs (stages 64, 52), C++20 counting semaphore permits, Language linkage / extern C, Signal-safe shutdown handler (+13 more)

### Community 21 - "Instructor and Packaging Scripts"
Cohesion: 0.17
Nodes (5): main(), main(), run_cases(), main(), main()

### Community 22 - "Containers and Arrays"
Cohesion: 0.16
Nodes (21): Lesson 20a: Container mechanics, C-style array decay, Chunk-indexed container invariant (lc23), Dynamic arrays new[]/delete[], Enum-indexed array / inventory, Reallocation count companion lab, initializer_list vs size constructor, Range-for iteration forms (+13 more)

### Community 23 - "Source Freeze and Reconciliation"
Cohesion: 0.18
Nodes (13): application_stages_for_learncpp(), apply_authored_overlays(), apply_concept_reconciliation(), concept_inventory(), crosswalk(), main(), mark_coverage_status(), parse_learncpp() (+5 more)

### Community 24 - "World and Chunk Streaming"
Cohesion: 0.13
Nodes (19): LearnCpp Chapter 21 project, Control flow: if, switch, loops, halts (LearnCpp ch.8), Lesson 22 — Deterministic generation, Lesson 23 — NBT subset, Lesson 24 — Chunk serialization, Lesson 25 — Login, spawn, and keepalives, Lesson 26 — Chunk streaming and world boundaries, Lesson 27 — Movement events (+11 more)

### Community 25 - "Generic Codecs and Templates"
Cohesion: 0.13
Nodes (18): Lesson 40 Generic codecs, Explicit instantiation vs header-defined template, Generic codec type constraints, Lesson 40a Deduction and template interfaces, Alias template, Class template argument deduction and guides, Deleted overload blocking dangerous match, Template specialization (full/partial) (+10 more)

### Community 26 - "Numeric Conversions"
Cohesion: 0.17
Nodes (17): 07a Numeric boundaries lesson, Companion lab: signed 64-bit pair comparison, Integral promotions, LearnCpp 10.5 Arithmetic conversions, LearnCpp 10.6 Explicit type conversion and static_cast, LearnCpp 4.6 Fixed-width integers and size_t, LearnCpp 4.5 Unsigned integers, and why to avoid them, Narrowing conversion (+9 more)

### Community 27 - "Constexpr and Constants"
Cohesion: 0.13
Nodes (17): Lesson 39: Compile-time constants and evaluation, Companion lab: blocksmith::solve product with overflow, const object is not automatically a constant expression, 39.constant_context probe (accept), 39.constant_initialization probe (reject), consteval immediate functions, constexpr functions and variables, RipTutorial source topics: constexpr, templates, auto, expression templates, parameter packs (+9 more)

### Community 28 - "Lab Solve Stubs"
Cohesion: 0.11
Nodes (4): blocksmith::solve(), blocksmith::solve(), blocksmith::solve(), blocksmith::solve()

### Community 31 - "Community 31"
Cohesion: 0.23
Nodes (11): stage_id(), clean_stale(), evidence_indexes(), main(), md(), objective_maps(), read_json(), rel_link() (+3 more)

### Community 32 - "Community 32"
Cohesion: 0.17
Nodes (12): Lesson 12: Server-list status and ping, Companion lab blocksmith::solve ping canonicalization, LearnCpp 5.7 Introduction to std::string, LearnCpp 5.8 Introduction to std::string_view, LearnCpp 5.9 std::string_view part 2, LearnCpp 8.4 Constexpr if statements, LearnCpp 8.2 If statements and blocks, LearnCpp 8.3 Common if statement problems (+4 more)

### Community 33 - "Community 33"
Cohesion: 0.12
Nodes (16): Type and behavior investigations, Typedef and type aliases investigations (stage 40a), Type Erasure investigations (stage 38), Type Inference investigations (stage 04), Type Traits investigations (stage 42), Undefined Behavior investigations (stage 61), Required type-design investigations, 33.block_dispatch_lifetime probe (+8 more)

### Community 34 - "Community 34"
Cohesion: 0.14
Nodes (15): Lesson 51 Memory ordering, Release/acquire publication, Counting semaphore, Lesson 52 Semaphore and deadlock labs, Lesson 53 OpenMP benchmark, Lesson 54 Integrated shutdown, Network/simulation/worker ownership boundaries, Lesson 55 Profiling (+7 more)

### Community 35 - "Community 35"
Cohesion: 0.15
Nodes (12): DecodeState, complete, incomplete, invalid, StringResult, consumed, state, value (+4 more)

### Community 36 - "Community 36"
Cohesion: 0.14
Nodes (3): blocksmith::solve(), blocksmith::solve(), blocksmith::solve()

### Community 37 - "Community 37"
Cohesion: 0.25
Nodes (7): blocksmith::decode_string(), blocksmith::decode_varint(), blocksmith::encode_string(), blocksmith::encode_varint(), blocksmith::FrameParser::buffered(), blocksmith::FrameParser::feed(), blocksmith::FrameParser::FrameParser()

### Community 38 - "Community 38"
Cohesion: 0.19
Nodes (13): Lesson 35: RTTI and cloning, Covariant return and owning clone, dynamic_cast and typeid RTTI, Lesson 36: Operators and overloads, Operator overloading preserving invariants, Lesson 36a: Operator design, Explicit conversion operator, Prefix vs postfix increment return contract (+5 more)

### Community 39 - "Community 39"
Cohesion: 0.23
Nodes (11): Lesson 03 (recommended prerequisite), Lesson 04 - Command-line parsing, 04.argv_contract exercise (argc/argv into validated config), Checked numeric conversion consuming whole token, course_data/checks.json, blocksmith::solve companion lab, iostream insertion, extraction, endl vs newline, docs/LEARNCPP_SOURCE_LABS.md (+3 more)

### Community 40 - "Community 40"
Cohesion: 0.33
Nodes (7): gate_steps(), harness_hashes(), implementation_files(), implementation_tree_hash(), invoke(), main(), sha256()

### Community 42 - "Community 42"
Cohesion: 0.22
Nodes (11): Move semantics and moved-from state, Value categories (lvalue, prvalue, xvalue), Lesson 15 - Copy and move behavior, Companion lab: make/copy/move/drop names, Value vs reference semantics and deep copying, Cross-TU global initialization order, Move assignment and self-assignment, Moved-from valid-but-unspecified state (+3 more)

### Community 43 - "Community 43"
Cohesion: 0.22
Nodes (10): LearnCpp appendices labs, constexpr and consteval, Repeatable performance investigations, codec_benchmark seeded workload, OpenMP parallel comparison, Stage 55 profiling lab, gprof workflow, gprof2dot callgraph conversion (+2 more)

### Community 46 - "Community 46"
Cohesion: 0.42
Nodes (6): bytes(), framing(), main(), require(), strings(), varints()

### Community 47 - "Community 47"
Cohesion: 0.28
Nodes (9): Progressive server regression gates, Cumulative gates (status..resilience), Protocol 340 reference, Protocol zlib compression (threshold 256), Handshake, status and login states, VarInt and packet framing, Server check interfaces, blocksmith_server executable (+1 more)

### Community 48 - "Community 48"
Cohesion: 0.29
Nodes (8): Lesson 14 - Owning buffers and borrowed views, Lvalue references (aliasing, non-reseating), Pass by const lvalue reference, Check 14.reference_binding, Temporary lifetime and its extension limits, auto/const/reference deduction, Const reference binding and converted temporaries, auto, auto*, const auto* deduction

### Community 49 - "Community 49"
Cohesion: 0.32
Nodes (7): Lesson 14a - Borrowed views, Companion lab: borrow/invalidate/use, Probe 14a.const_view, Dangling view hazard, std::span bounded borrowed view, std::string_view (non-owning, not null-terminated), Probe 14a.view_lifetime

### Community 50 - "Community 50"
Cohesion: 0.25
Nodes (4): assert, { chromium }, fs, path

### Community 51 - "Community 51"
Cohesion: 0.29
Nodes (7): In/out parameters vs result types, nullptr and null checks, Pass by address and pointer out-parameters, Pointer arithmetic within one array, Pointer constness (pointer-to-const vs const pointer), Pointers (address, null, dangling), Pointers to members

### Community 52 - "Community 52"
Cohesion: 0.29
Nodes (6): Memory management (automatic, free store, placement new), Polymorphic deletion needs virtual destructor, Copy-and-swap idiom, Implicit/defaulted/deleted special member generation, Special member functions, Virtual public vs protected nonvirtual destructor

### Community 54 - "Community 54"
Cohesion: 0.29
Nodes (3): FrameParser, maximum_, pending_

### Community 55 - "Community 55"
Cohesion: 0.33
Nodes (5): Lambda captures (value, reference, init-capture), OwnedBuffer vs ByteView (owner and non-owning slice), Returning references/pointers and lifetime, Member functions returning references, Checked parser cursor take(n)

### Community 56 - "Community 56"
Cohesion: 0.33
Nodes (6): LearnCpp source companion labs, Iterators and invalidation, Selection sort lab (32a.selection_sort), Source inventory audit, LearnCpp TOC capture, RIP Tutorial PDF inventory

### Community 57 - "Community 57"
Cohesion: 0.50
Nodes (5): Codec contract (stages 07-09), FrameParser, UTF-8 string codec, VarInt codec, Test-framework comparison lab (GTest vs Catch2)

### Community 58 - "Community 58"
Cohesion: 0.40
Nodes (5): LearnCpp chapters 12-17 server labs, References, pointers and optional (safe borrowing), Value categories (lvalue/xvalue/prvalue), Resource, command and result investigations, Reference binding vs assignment (14.reference_alias)

### Community 59 - "Community 59"
Cohesion: 0.50
Nodes (4): _contract(), _read_json(), _stage_payload(), _strip_markdown_sections()

### Community 60 - "Community 60"
Cohesion: 0.50
Nodes (4): Comments, whitespace, formatting and identifier naming, Expressions, literals, operators and precedence, Incremental develop-compile-test workflow, Statements and program structure (main, includes)

### Community 61 - "Community 61"
Cohesion: 0.50
Nodes (4): Embedded NUL and c_str truncation, from_chars full-consumption parsing, std::string as byte code units, UTF-8 validation of chat text

### Community 62 - "Community 62"
Cohesion: 0.50
Nodes (4): Stage 62: union storage, lifetime, active alternative, Union active member and object lifetime, Stage 63: unnamed types and language extensions, Anonymous struct member extension

### Community 136 - "Community 136"
Cohesion: 0.67
Nodes (3): Initialization vs assignment, Objects, variables, scope and declarations, Undefined, unspecified, implementation-defined behavior

### Community 137 - "Community 137"
Cohesion: 0.67
Nodes (3): LearnCpp 25-28 source labs, Template specialization, Virtual dispatch and override

### Community 138 - "Community 138"
Cohesion: 1.00
Nodes (3): Local course web API, Local course web UI, Blocksmith web UI page

## Knowledge Gaps
- **239 isolated node(s):** `complete`, `incomplete`, `invalid`, `state`, `value` (+234 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 740 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **178 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_ChangingProjectSnapshot` connect `Server Stdlib Plumbing` to `Community 53`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **What connects `complete`, `incomplete`, `invalid` to the rest of the system?**
  _239 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Web UI Frontend` be split into smaller, more focused modules?**
  _Cohesion score 0.07889190003011141 - nodes in this community are weakly interconnected._
- **Why does `WebApiTests` connect `Web API Tests` to `Community 44`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `Server Stdlib Plumbing` be split into smaller, more focused modules?**
  _Cohesion score 0.05502392344497608 - nodes in this community are weakly interconnected._
- **Should `Offline Course Runner` be split into smaller, more focused modules?**
  _Cohesion score 0.11689291101055807 - nodes in this community are weakly interconnected._
- **Should `Strings and Protocol Text` be split into smaller, more focused modules?**
  _Cohesion score 0.045328399629972246 - nodes in this community are weakly interconnected._