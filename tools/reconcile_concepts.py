#!/usr/bin/env python3
"""Expand the authored semantic crosswalk into exact source-objective refs.

Selectors are reviewed chapter/subsection identities, not a text-similarity
matcher. Each expanded family records exact stable source IDs and its rationale.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "course_data/concept_reconciliation.json"

# Each family is a curated semantic equivalence. Chapter/subsection selectors
# are convenient authoring notation; the generated ledger stores exact IDs.
FAMILIES = [
    {
        "id": "shared.reference-binding-lifetime",
        "label": "Reference binding, aliasing, and referent lifetime",
        "rationale": "A reference aliases an existing object and cannot be reseated; its scope does not extend the referent lifetime. This family is distinct from pointer ownership and value-category rules.",
        "lc": {"12": ["12.3 —", "12.4 —", "12.5 —", "12.6 —", "12.12 —", "12.13 —"],
               "14": ["14.7 —", "14.13 —"], "17": ["17.5 —"]},
        "rip": {"91": [1, 2, 3], "136": [17]},
    },
    {
        "id": "shared.value-categories",
        "label": "Expression value categories and binding selection",
        "rationale": "The shared taxonomy distinguishes expression type, identity, and category; this explains binding and overload selection. Move operations are tracked separately.",
        "lc": {"12": ["12.2 —"]},
        "rip": {"145": [1, 2, 3, 4, 5, 6, 7], "41": [3]},
    },
    {
        "id": "shared.pointer-borrowing-validity",
        "label": "Pointer values, nullability, arithmetic, and bounded borrowing",
        "rationale": "Pointer rules separate address values from ownership, constrain dereference to live objects, and limit arithmetic to one array object and its one-past position.",
        "lc": {"12": ["12.7 —", "12.8 —", "12.9 —", "12.10 —", "12.11 —"],
               "19": ["19.4 —", "19.5 —"]},
        "rip": {"81": list(range(1, 15)), "136": [4, 25]},
    },
    {
        "id": "shared.copy-move-special-members",
        "label": "Copy/move construction, assignment, and special-member policy",
        "rationale": "These rules distinguish initialization from assignment, safe copy from transfer, self-assignment, moved-from validity, and Rule-of-Zero design.",
        "lc": {"14": ["14.14 —", "14.15 —"], "16": ["16.5 —"],
               "22": ["22.1 — Introduction", "22.2 — R-value", "22.3 — Move", "22.4 — std::move"]},
        "rip": {"31": [1, 2, 3, 4, 5, 6, 7],
                "67": [1, 2, 3, 4, 5, 6, 7], "104": [1, 3, 4],
                "125": [1, 2, 3, 4, 5], "144": [1, 2, 3]},
    },
    {
        "id": "shared.raii-resource-ownership",
        "label": "RAII, scoped cleanup, and explicit resource ownership",
        "rationale": "Resource release is tied to object lifetime; cleanup occurs across normal exits and unwinding, with explicit ownership policy. The examples (files, locks, pointers) stay application-specific.",
        "lc": {"15": ["15.4 —"],
               "22": ["22.5 — std::unique_ptr", "22.6 — std::shared_ptr", "22.7 — Circular dependency"],
               },
        "rip": {"64": [4, 5, 6], "86": [1, 2, 3, 4, 5, 6], "93": [1, 2, 3, 4], "104": [2, 6], "136": [12, 28],
                "102": list(range(1, 12))},
    },
    {
        "id": "shared.string-owning-sequence",
        "label": "std::string ownership, bounded operations, and invalidation",
        "rationale": "The overlap is an owning mutable character sequence with length-aware operations and possible storage invalidation; encoding interpretation remains a separate policy.",
        "lc": {"5": ["5.7 —"], "22": ["22.1 — std::string", "22.2 — std::string", "22.3 — std::string", "22.4 — std::string", "22.5 — std::string", "22.6 — std::string", "22.7 — std::string"]},
        "rip": {"118": [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 22, 23, 25, 26]},
    },
    {
        "id": "shared.string-view-borrow",
        "label": "std::string_view as a non-owning bounded character view",
        "rationale": "Both treatments use a pointer-plus-length range that owns no storage and need not be null-terminated; the backing string must outlive the view.",
        "lc": {"5": ["5.8 —", "5.9 —"]}, "rip": {"118": [21]},
    },
    {
        "id": "shared.class-types-invariants-access",
        "label": "Class/struct types, member state, encapsulation, and access control",
        "rationale": "Both bodies define class types, member operations, public/private/protected access, and invariant-preserving interfaces. The PDF's inheritance examples are not treated as covering every LearnCpp constructor rule.",
        "lc": {"13": ["13.1 —", "13.7 —", "13.11 —", "13.12 —"],
               "14": ["14.1 —", "14.2 —", "14.3 —", "14.5 —", "14.6 —", "14.8 —"],
               "15": ["15.3 —", "15.6 —", "15.7 —"]},
        "rip": {"22": [1, 2, 3, 4, 5, 9, 10, 13, 14, 15, 16], "71": [1, 2, 3, 4, 5, 6, 8], "133": [2, 3]},
    },
    {
        "id": "shared.member-base-initialization-order",
        "label": "Default/member/base initialization order and constructor invariants",
        "rationale": "The common rule is that construction establishes invariants in language-defined order; member declaration order is not changed by initializer-list spelling, and virtual bases are initialized by the most-derived constructor.",
        "lc": {"13": ["13.8 —", "13.9 —"], "14": ["14.9 —", "14.10 —", "14.11 —", "14.12 —"],
               "24": ["24.3 —", "24.4 —", {"prefix": "24.9 —", "objectives": [2]}], "25": ["25.8 —"]},
        "rip": {"22": [7], "104": [5], "66": [3]},
    },
    {
        "id": "shared.container-c-array",
        "label": "Built-in array extent, decay, indexing, and multidimensional layout",
        "rationale": "Both sources explain built-in array extent and nested layout; array-to-pointer conversion loses extent, while pointer arithmetic remains within the original array object.",
        "lc": {"17": ["17.7 —", "17.8 —", "17.9 —", "17.12 —"]},
        "rip": {"5": list(range(1, 9)), "136": [7]},
    },
    {
        "id": "shared.container-std-array",
        "label": "std::array fixed extent, initialization, access, and iteration",
        "rationale": "The matching abstraction is a fixed-size array object retaining its extent, with aggregate initialization, checked/access APIs, and iteration over its elements.",
        "lc": {"17": ["17.1 —", "17.2 —", "17.3 —", "17.4 —", "17.6 —", "17.13 —"]},
        "rip": {"108": list(range(1, 9))},
    },
    {
        "id": "shared.container-vector",
        "label": "std::vector size/capacity, growth, access, and invalidation",
        "rationale": "Both treatments cover contiguous dynamic extent, size versus capacity, insertion/removal, iterator/reference invalidation, and vector<bool>'s proxy caveat.",
        "lc": {"16": ["16.2 —", "16.3 —", "16.4 —", "16.10 —", "16.11 —", "16.12 —"]},
        "rip": {"120": list(range(1, 36)), "76": [7]},
    },
    {
        "id": "shared.container-generic-invariants",
        "label": "Container interfaces, invariants, and initializer-list construction",
        "rationale": "Both sources treat containers as abstractions with operation and invalidation guarantees; initializer-list construction is separately recognized as an overload-selection case.",
        "lc": {"16": ["16.1 —", "16.6 —", "16.7 —", "16.9 —"], "23": ["23.6 —", "23.7 —"]},
        "rip": {"16": [1, 2, 3], "34": [1, 2]},
    },
    {
        "id": "shared.iterators",
        "label": "Iterator positions, categories, validity, and invalidation",
        "rationale": "The matching iterator contract covers half-open ranges, category-limited operations, valid positions, and invalidation; individual container guarantees remain distinct.",
        "lc": {"18": ["18.2 —"]},
        "rip": {"57": list(range(1, 16))},
    },
    {
        "id": "shared.standard-algorithms",
        "label": "Standard algorithms over iterator ranges",
        "rationale": "Both sources use standard algorithms over iterator ranges and require callers to provide valid ranges and predicates with the algorithm's stated semantics.",
        "lc": {"18": ["18.3 —"]},
        "rip": {"105": list(range(1, 11))},
    },
    {
        "id": "shared.sorting-ordering",
        "label": "Sorting and strict weak ordering",
        "rationale": "Both treatments require the comparator to provide a valid ordering relation; ordering and tie behavior must be specified for ranking data.",
        "lc": {"18": ["18.1 —"]},
        "rip": {"103": list(range(1, 10)), "114": [15], "117": [6, 7, 8, 9]},
    },
    {
        "id": "shared.function-overload-resolution",
        "label": "Function overload sets, candidate selection, and conversion ranking",
        "rationale": "The shared function rule forms viable candidates and ranks conversions; return types alone do not select overloads. Operator overloading is cross-referenced separately.",
        "lc": {"11": ["11.1 —", "11.2 —", "11.3 —", "11.4 —"]},
        "rip": {"1": [15], "48": [1, 2, 3, 4, 5, 6], "49": [1, 2, 3], "77": list(range(1, 11))},
    },
    {
        "id": "shared.operator-overloading",
        "label": "Operator overload interfaces and member/non-member placement",
        "rationale": "Both sources explain that overloaded operators are functions subject to operator-specific constraints; placement and symmetry affect conversions, lookup, and usability.",
        "lc": {"13": ["13.5 —"], "21": ["21.1 —", "21.2 —", "21.4 —", "21.5 —", "21.6 —", "21.7 —", "21.8 —", "21.9 —", "21.10 —", "21.11 —", "21.12 —", "21.14 —"]},
        "rip": {"1": [17], "73": list(range(1, 15))},
    },
    {
        "id": "shared.templates-parameterization",
        "label": "Function/class template parameters, definitions, and instantiation",
        "rationale": "Both sources cover compile-time parameterized declarations, function and class template instantiation, visibility of definitions, and explicit instantiation; this excludes runtime polymorphism.",
        "lc": {"11": ["11.6 —", "11.7 —", "11.8 —", "11.10 —"], "13": ["13.13 —"], "15": ["15.5 —"], "26": ["26.1 —"]},
        "rip": {"123": [1, 2, 4, 5, 7, 17]},
    },
    {
        "id": "shared.templates-deduction",
        "label": "Template argument deduction, auto, decltype, and CTAD",
        "rationale": "The source lessons compare deduction rules for function parameters, object declarations, and class constructors; C++17 brace deduction changes are version-qualified.",
        "lc": {"10": ["10.8 —", "10.9 —"], "13": ["13.14 —"]},
        "rip": {"8": list(range(1, 9)), "36": [1, 2, 3, 4], "129": [1, 2, 3, 4, 5], "130": [1, 2, 3, 4, 5], "132": [1, 2, 3, 4, 5, 6], "146": [3]},
    },
    {
        "id": "shared.templates-nontype-parameters",
        "label": "Non-type template parameters and structural values",
        "rationale": "Both curricula cover template parameters that are values rather than types, including the language-version boundary for structural class-type arguments.",
        "lc": {"11": ["11.9 —"], "26": ["26.2 —"], "B": [{"prefix": "B.4 —", "objectives": [18]}]},
        "rip": {"123": [13, 15]},
    },
    {
        "id": "shared.templates-specialization",
        "label": "Explicit and partial template specialization",
        "rationale": "Both sources distinguish full specialization from partial class-template specialization and explain why function-template customization generally uses overloads.",
        "lc": {"26": ["26.3 —", "26.4 —", "26.5 —", "26.6 —"]},
        "rip": {"123": [3, 8, 9]},
    },
    {
        "id": "shared.templates-aliases",
        "label": "Alias templates and dependent type names",
        "rationale": "Both sources use alias templates to name parameterized types while preserving the underlying type and its dependent-name rules.",
        "lc": {"13": ["13.15 —"]}, "rip": {"123": [11], "135": [7]},
    },
    {
        "id": "shared.templates-constraints-detection",
        "label": "Template constraints and expression detection",
        "rationale": "C++20 constraints and earlier SFINAE/void_t techniques both conditionally admit templates based on valid operations; they are related selection tools, not interchangeable syntax.",
        "lc": {"B": [{"prefix": "B.4 —", "objectives": [1, 3]}]},
        "rip": {"99": list(range(1, 10)), "65": [8]},
    },
    {
        "id": "shared.templates-packs-metaprogramming",
        "label": "Parameter packs, folds, and compile-time sequence expansion",
        "rationale": "Both sources cover pack formation/expansion and compile-time iteration; fold expressions are distinct from recursive or index-sequence techniques but solve related pack-processing problems.",
        "lc": {"B": [{"prefix": "B.1 —", "objectives": [23]}]},
        "rip": {"46": [1, 2, 3, 4, 5], "65": [5, 6, 12], "78": [1, 2, 3], "112": [1, 2, 3, 4, 5], "123": [16]},
    },
    {
        "id": "shared.inheritance-substitutability-access",
        "label": "Public inheritance, substitutability, and inherited access",
        "rationale": "The shared topic is the base/derived relationship and access transformation; public inheritance is appropriate only when the derived object preserves the base contract.",
        "lc": {"24": ["24.1 —", "24.2 —", "24.5 —", "24.6 —", "24.8 —"]},
        "rip": {"22": [6, 11, 12]},
    },
    {
        "id": "shared.multiple-virtual-inheritance",
        "label": "Multiple inheritance, diamond ambiguity, and virtual bases",
        "rationale": "Both bodies cover multiple base subobjects, ambiguity in a diamond, virtual-base identity, and responsibility of the most-derived constructor.",
        "lc": {"24": [{"prefix": "24.9 —", "objectives": [1, 3]}]},
        "rip": {"22": [8]},
    },
    {
        "id": "shared.virtual-dispatch-override",
        "label": "Virtual dispatch, overriding, abstract interfaces, and destruction",
        "rationale": "Both sources distinguish virtual overriding from name hiding and static binding, and explain abstract interfaces and safe destruction through polymorphic bases. Vtable layout remains implementation-specific.",
        "lc": {"24": ["24.7 —"], "25": ["25.1 —", "25.2 —", "25.4 —", "25.5 —", "25.6 —", "25.7 —", "25.9 —", "25.11 —"]},
        "rip": {"71": [7], "83": [1, 2, 3, 4], "147": [1, 2, 3, 4, 5, 6, 7, 8], "136": [15, 16]},
    },
    {
        "id": "shared.covariant-returns",
        "label": "Covariant virtual pointer/reference returns",
        "rationale": "A derived override may narrow a virtual pointer/reference return under specific class-type conditions; this does not apply to value returns or arbitrary smart-pointer templates.",
        "lc": {"25": [{"prefix": "25.3 —", "objectives": [2]}]},
        "rip": {"94": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.rtti-dynamic-cast",
        "label": "RTTI, dynamic_cast, and runtime type queries",
        "rationale": "Both sources cover runtime type queries and checked down/cross casts; RTTI names and object layout are not portable identity or serialization formats.",
        "lc": {"25": ["25.10 —"]}, "rip": {"96": [1, 2, 3, 4, 5], "41": [5]},
    },
    {
        "id": "shared.exception-propagation",
        "label": "Exception transport, stack unwinding, and catch/rethrow policy",
        "rationale": "Both bodies distinguish expected value states from failure, trace cleanup during propagation, and define catch/rethrow boundaries that preserve dynamic exception types.",
        "lc": {"27": ["27.1 —", "27.2 —", "27.3 —", "27.4 —", "27.5 —", "27.6 —", "27.7 —", "27.8 —", "27.9 —", "27.10 —"]},
        "rip": {"40": list(range(1, 11)), "45": [5, 11, 12], "58": [7]},
    },
    {
        "id": "shared.streams-formatting-validation",
        "label": "Formatted streams, stream state, and input validation",
        "rationale": "Both sources cover formatted extraction/insertion, stream flags, manipulators, and validation of failed/partial input; binary packet serialization is explicitly outside this equivalence.",
        "lc": {"1": ["1.5 —"], "28": ["28.1 —", "28.2 —", "28.4 —", "28.5 —"]},
        "rip": {"9": [1, 2, 3], "19": list(range(1, 20)), "122": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.file-streams",
        "label": "File streams, binary mode, and checked random access",
        "rationale": "The overlap is file opening, state/error handling, persistence, and seeking; the course requires binary mode and checked offsets for saved records.",
        "lc": {"28": ["28.6 —", "28.7 —"]}, "rip": {"43": list(range(1, 15))},
    },
    {
        "id": "shared.debugging-workflow",
        "label": "Debugging workflow, breakpoints, state inspection, and diagnosis",
        "rationale": "Both bodies teach locating and isolating defects through controlled execution and inspecting program state; tool-specific debugger commands remain separate.",
        "lc": {"3": ["3.1 —", "3.2 —", "3.3 —", "3.4 —", "3.5 —", "3.6 —", "3.7 —", "3.8 —", "3.9 —", "3.10 —"]},
        "rip": {"17": list(range(1, 21))},
    },
    {
        "id": "shared.test-assertions-frameworks",
        "label": "Test cases, assertions, coverage, and test framework structure",
        "rationale": "Both curricula require executable behavioral evidence and distinguish assertion coverage from adequate test design; Google Test and Catch APIs are framework-specific.",
        "lc": {"9": ["9.1 —", "9.2 —", "9.6 —"]}, "rip": {"138": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.callable-function-pointer",
        "label": "Callable function values and callback interfaces",
        "rationale": "Both sources cover storing/passing callable behavior through a function-pointer or type-erased interface; signature compatibility and lifetime of captured state remain explicit.",
        "lc": {"20": ["20.1 —"]}, "rip": {"21": [1, 2, 3, 4, 5], "111": [1, 2, 3, 4, 5, 6, 7], "136": [21]},
    },
    {
        "id": "shared.lambda-closure-capture",
        "label": "Lambda closures, capture modes, and lifetime",
        "rationale": "Both bodies cover lambda expressions as callable objects and distinguish value/reference captures; a deferred callback must not outlive objects it borrows.",
        "lc": {"20": ["20.6 —", "20.7 —"]}, "rip": {"59": list(range(1, 20)), "68": [3]},
    },
    {
        "id": "shared.random-generation",
        "label": "Pseudo-random engines, distributions, and reproducibility",
        "rationale": "The shared topic is deterministic pseudo-random generation from engines and distributions; cryptographic randomness and platform entropy examples are not equated.",
        "lc": {"8": ["8.13 —", "8.14 —", "8.15 —"]}, "rip": {"87": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.translation-unit-headers-and-odr",
        "label": "Declarations, definitions, translation units, and ODR constraints",
        "rationale": "These source slices trace a declaration from a header into multiple translation units and identify which definitions may appear once or under ODR exceptions. Build-tool dependency graphs and library deployment are separately covered.",
        "lc": {"2": ["2.8 —", "2.11 —", "2.12 —"], "15": ["15.2 —"]},
        "rip": {"51": [1, 2, 3, 4, 5, 6], "72": [1, 2, 4], "136": [11]},
    },
    {
        "id": "shared.inline-definition-odr",
        "label": "Inline definitions across translation units",
        "rationale": "Both slices explain why eligible inline function/variable definitions can appear in multiple translation units under ODR identity requirements. The keyword is not a guarantee of call-site inlining.",
        "lc": {"7": ["7.9 —", "7.10 —"]}, "rip": {"53": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], "54": [1, 2, 3], "72": [3]},
    },
    {
        "id": "shared.internal-external-linkage",
        "label": "Internal and external linkage across source files",
        "rationale": "Both slices distinguish translation-unit-local names from names declared/defined for use across translation units, including the linkage effect of unnamed namespaces and extern declarations. C language linkage has a separate ABI boundary.",
        "lc": {"7": ["7.6 —", "7.7 —"]}, "rip": {"70": [12], "121": [8]},
    },
    {
        "id": "shared.block-scope-and-shadowing",
        "label": "Block scope, nested visibility, and shadowing",
        "rationale": "These slices identify where a local declaration is visible and how nested declarations can hide names from outer scopes. Namespace lookup and storage duration are treated as distinct rules.",
        "lc": {"2": ["2.5 —"], "7": ["7.1 —", "7.3 —", "7.5 —"]}, "rip": {"97": [1, 2]},
    },
    {
        "id": "shared.namespace-organization-and-qualification",
        "label": "Namespace organization, qualification, and using declarations",
        "rationale": "Both sources teach namespace ownership, qualified name lookup, aliases, and controlled using-declarations/directives. ADL is excluded here and mapped separately because its candidate-set rule is distinct.",
        "lc": {"2": ["2.9 —"], "7": ["7.2 —", "7.13 —", "7.14 —"]},
        "rip": {"70": [1, 2, 3, 4, 5, 6, 7, 8, 11, 13, 14, 15, 16], "142": [1, 2, 3, 4, 5, 6, 7]},
    },
    {
        "id": "shared.global-state-and-namespace-scope",
        "label": "Namespace-scope variables and shared mutable state",
        "rationale": "These objectives examine the visibility and maintenance cost of namespace-scope state and the need to define shared objects once. They are not equated with local scope or static-local initialization.",
        "lc": {"7": ["7.4 —", "7.8 —"]}, "rip": {"97": [3]},
    },
    {
        "id": "shared.integer-conversion-range",
        "label": "Integer promotions, signedness, and checked range conversion",
        "rationale": "Both sources explicitly address integer width/range and risks when converting values to narrower or signed destinations. Plain-char signedness and integer widths are implementation-defined; external protocol fields still need explicit octets and validation.",
        "lc": {"4": ["4.4 —", "4.5 —", "4.6 —", "4.12 —"], "10": ["10.1 —", "10.2 —", "10.3 —", "10.4 —", "10.5 —"]},
        "rip": {"10": [9, 10], "52": [2, 3, 5, 12, 14], "136": [19], "146": [4, 5]},
    },
    {
        "id": "shared.floating-representation-precision",
        "label": "Floating-point representation, precision, and comparison",
        "rationale": "Both sources show that floating values have finite range and precision and that decimal text does not imply exact binary representation. Integer protocol codecs should not use floating-point representation.",
        "lc": {"4": ["4.8 —"]}, "rip": {"44": [1, 2], "52": [13], "136": [14]},
    },
    {
        "id": "shared.enumeration-types-and-conversions",
        "label": "Enumeration types, enumerators, and explicit conversions",
        "rationale": "Both sources distinguish an enumeration's named values from its underlying integral representation and qualify conversions and scoped-enum behavior; out-of-range conversion behavior is standard-version specific.",
        "lc": {"13": ["13.2 —", "13.3 —", "13.4 —", "13.6 —"]},
        "rip": {"39": [1, 2, 3, 4, 5, 6], "41": [11], "52": [15], "133": [4, 5]},
    },
    {
        "id": "shared.conditional-branching",
        "label": "if conditions and mutually exclusive branches",
        "rationale": "Both source slices exercise condition evaluation and if/else control transfer. Switch dispatch and iteration have separate language rules and are not included in this group.",
        "lc": {"8": ["8.2 —", "8.3 —"]}, "rip": {"45": [7, 8, 13]},
    },
    {
        "id": "shared.switch-control-flow",
        "label": "switch labels, fallthrough, and default policy",
        "rationale": "Both slices teach discrete switch selection, case labels, fallthrough/break policy, and unknown-value handling. The PDF's unrelated exception/return control-flow sections are excluded.",
        "lc": {"8": ["8.5 —", "8.6 —"]}, "rip": {"45": [3, 4, 6]},
    },
    {
        "id": "shared.loop-control-flow",
        "label": "Loop forms, termination, break, and continue",
        "rationale": "Both slices treat repeated execution and its termination/transfer conditions. Branch selection is tracked separately, and examples do not imply a particular algorithm.",
        "lc": {"8": ["8.8 —", "8.9 —", "8.10 —", "8.11 —"]}, "rip": {"63": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "56": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.function-parameter-passing",
        "label": "Function parameters, arguments, and value/reference passing",
        "rationale": "Both sources compare what a callee receives under value and reference parameter forms, including when copying or aliasing caller state is appropriate. Pointer-output and multi-result API design remain separately qualified.",
        "lc": {"2": ["2.4 —"], "13": ["13.10 —"]},
        "rip": {"18": [1, 2, 3]},
    },
    {
        "id": "shared.pair-tuple-and-structured-results",
        "label": "Pair/tuple result values and structured bindings",
        "rationale": "Both sources use fixed heterogeneous value records and structured bindings to unpack results. Pair comparison uses component ordering; a named domain type remains preferable when field names express protocol meaning. Variable-length outputs and borrowed output parameters are separate API choices.",
        "lc": {"B": [{"prefix": "B.1 —", "objectives": [31]}, {"prefix": "B.3 —", "objectives": [17]}],
               "26": [{"prefix": "26.x —", "objectives": [1, 2]}]},
        "rip": {"95": [4, 5, 6, 8], "116": [2, 3]},
    },
    {
        "id": "shared.const-correctness-interfaces",
        "label": "Const-qualified objects, member functions, and API contracts",
        "rationale": "Both sources use const to express non-mutation through an interface and explain the cv-qualification rules for member access. Volatile, constinit, and global constant linkage have separate language-version concerns.",
        "lc": {"14": ["14.4 —"]},
        "rip": {"27": [1, 2, 3, 4, 5, 6, 7, 8, 9], "28": [1, 2, 3, 4, 5, 6, 7], "29": [1, 2, 3], "146": [2]},
    },
    {
        "id": "shared.optional-value-state",
        "label": "std::optional and explicit presence of a value",
        "rationale": "Both sources present optional as an object that either contains a value or is disengaged, avoiding sentinel values and requiring checked access or explicit fallback. Monadic operations and exact API availability are version-qualified.",
        "lc": {"12": ["12.15 —"]},
        "rip": {"115": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]},
    },
    {
        "id": "shared.compile-time-constant-evaluation",
        "label": "Constant expressions, constexpr, and compile-time evaluation",
        "rationale": "Both treatments distinguish evaluations required during translation from ordinary runtime evaluation and use compile-time conditions/assertions to establish invariants. C++20 consteval is not retroactively attributed to older PDF examples.",
        "lc": {"5": ["5.5 —", "5.6 —"], "8": ["8.4 —"], "14": ["14.17 —"], "F": ["F.1 —", "F.2 —", "F.3 —", "F.4 —"]},
        "rip": {"30": [1, 2, 3, 4, 5, 6], "65": [9, 11], "106": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.bitwise-operations-and-masks",
        "label": "Bitwise operations, masks, and fixed-width flags",
        "rationale": "Both sources use bitwise operations to inspect, set, clear, and combine flags in integer representations. Signed-shift and width rules are version-qualified; std::bitset remains a separate abstraction.",
        "lc": {"O": ["O.1 —", "O.2 —", "O.3 —", "O.4 —"]},
        "rip": {"12": [1, 2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 15, 16, 17, 18, 19, 21, 22, 23, 24], "13": [1, 2, 3, 4, 5, 6, 7, 8], "136": [26]},
    },
    {
        "id": "shared.literal-forms-and-user-defined-literals",
        "label": "Literal types, suffixes, and user-defined literal operators",
        "rationale": "Both sources connect literal spelling and suffixes to the type/value produced; the PDF's user-defined literal operators are an extension of this shared literal model and retain their own implementation exercise.",
        "lc": {"1": ["1.9 —"], "5": ["5.2 —"]},
        "rip": {"38": [1, 2], "62": [1, 2, 3, 4, 5, 6, 7]},
    },
    {
        "id": "shared.cpp-type-aliases",
        "label": "Typedefs, using aliases, and alias templates",
        "rationale": "Both sources distinguish a new alias name from a new distinct type and use aliases to simplify compound or parameterized types. Strong typedef patterns are a separate design choice.",
        "lc": {"10": ["10.7 —"]},
        "rip": {"135": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.stream-manipulator-formatting",
        "label": "Stream manipulators and formatting state",
        "rationale": "Both lessons format stream output using manipulators and expose that some formatting settings persist in the stream state; formatting choices are not wire-protocol encodings.",
        "lc": {"28": ["28.3 —"]},
        "rip": {"113": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.heap-automatic-storage-and-allocation",
        "label": "Automatic versus dynamic storage and allocation lifetime",
        "rationale": "Both sources compare automatic object lifetime with dynamically allocated storage and require a clear matching deallocation/owner policy. This family does not equate stack placement with a guaranteed physical machine stack layout.",
        "lc": {"20": ["20.2 —"], "19": ["19.1 —", "19.2 —"]},
        "rip": {"64": [1, 2, 3]},
    },
    {
        "id": "shared.preprocessor-directives-and-macros",
        "label": "Preprocessing, includes, macro expansion, and conditional compilation",
        "rationale": "Both bodies explain that preprocessing transforms source before C++ parsing, and cover include/guard and conditional-selection behavior. Macro substitution's lack of type and scope rules is distinct from ordinary C++ declarations.",
        "lc": {"2": ["2.10 —"]}, "rip": {"1": [20], "84": list(range(1, 12))},
    },
    {
        "id": "shared.recursion-and-progress-measure",
        "label": "Recursive calls, base cases, progress, and repeated work",
        "rationale": "Both lessons require a base case and a decreasing progress measure, trace recursive calls, and compare repeated-subproblem cost with memoization or iteration. Stack depth is a separate operational limit.",
        "lc": {"20": ["20.3 —"]}, "rip": {"88": [1, 2, 3]},
    },
    {
        "id": "shared.argument-dependent-lookup",
        "label": "Argument-dependent lookup for nonmember customization",
        "rationale": "RIP explains associated namespaces and ADL candidate rules; the selected LearnCpp operator lesson specifically places a nonmember overload where ordinary lookup and ADL can find it. This is a narrow operator-customization overlap, not a claim that LearnCpp has a general ADL chapter.",
        "lc": {"21": [{"prefix": "21.3 —", "objectives": [1]}]}, "rip": {"3": [1, 2], "70": [9, 10]},
    },
    {
        "id": "shared.explicit-conversion-boundaries",
        "label": "Explicit constructors and intentional type conversion",
        "rationale": "Both lessons prevent accidental implicit conversion at an API boundary and distinguish direct construction from implicit/copy initialization. The PDF's unrelated pointer/reinterpret casts are excluded.",
        "lc": {"14": ["14.16 —"]}, "rip": {"41": [9], "58": [6]},
    },
    {
        "id": "shared.named-casts-and-c-style-casts",
        "label": "Named casts, static conversions, and cast selection",
        "rationale": "Both slices require selecting the narrow conversion operation intended and prefer named casts or interface redesign over an opaque C-style cast. Dynamic casts, enum validation, and pointer-to-member conversion have separately scoped objectives.",
        "lc": {"10": ["10.6 —"]}, "rip": {"41": [1, 2, 4, 10, 14]},
    },
    {
        "id": "shared.copy-versus-assignment",
        "label": "Copy construction, copy assignment, and object state",
        "rationale": "Both source slices distinguish creating a new object from assigning to a live object and require a deliberate resource-copy policy. Move transfer and special-member generation are tracked separately.",
        "lc": {"21": ["21.13 —"]}, "rip": {"32": [1, 2, 3, 4, 5, 6, 7]},
    },
    {
        "id": "shared.optimization-as-if-semantics",
        "label": "As-if rule and behavior-preserving optimization",
        "rationale": "Both slices state that optimizations may change cost or generated code while preserving observable behavior, and that unobservable computations are not a reliable side-effect or timing mechanism. Profiling tools and specific optimization advice remain separate.",
        "lc": {"5": [{"prefix": "5.4 —", "objectives": [1, 3]}]}, "rip": {"75": [2, 3, 4], "76": [5]},
    },
    {
        "id": "shared.performance-measurement-method",
        "label": "Reproducible measurement and evidence-based optimization",
        "rationale": "Both source slices require representative workloads, a correct behavioral baseline, and comparable measurement conditions before accepting an optimization. GNU gprof commands and compiler-specific profiling artifacts are outside this equivalence.",
        "lc": {"18": ["18.4 —"]}, "rip": {"75": [1], "76": [1, 3, 10, 11]},
    },
    {
        "id": "shared.compiler-linker-diagnostic-phases",
        "label": "Compile-time versus link-time failure diagnosis",
        "rationale": "Both lessons distinguish translation diagnostics from unresolved or multiply-defined symbols reported while linking, and use that phase distinction to choose a useful investigation. They do not equate an IDE project configuration error with a C++ language error.",
        "lc": {"0": ["0.8 —"]}, "rip": {"1": [18], "24": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.static-storage-duration",
        "label": "Static local duration and initialization",
        "rationale": "Both slices teach that a block-scope static object persists across calls and is initialized once under the applicable language rules. This is distinct from external linkage and process-wide singleton design.",
        "lc": {"7": ["7.11 —", "7.12 —"]}, "rip": {"121": [1, 6]},
    },
    {
        "id": "shared.build-graph-and-compilation-phases",
        "label": "Build graph, compilation phases, and reproducible artifacts",
        "rationale": "Both source slices distinguish build configuration from execution and connect source/dependency changes to preprocessing, compilation, linking, and produced artifacts. Named build tools in the PDF remain platform-specific examples, not portable C++ language rules.",
        "lc": {"0": [{"prefix": "0.5 —", "objectives": [1, 3]}, {"prefix": "0.7 —", "objectives": [1, 3]}]},
        "rip": {"1": [1, 3, 19], "14": [1, 2, 3, 5, 7, 8], "25": [1, 3, 10]},
    },
    {
        "id": "shared.static-shared-library-linkage",
        "label": "Static archives, shared libraries, and link/runtime dependencies",
        "rationale": "Both slices compare static versus shared library artifacts and trace their compile, link, and runtime-loader dependencies. Platform extension names and loader behavior are explicitly implementation/platform-specific.",
        "lc": {"A": ["A.1 —"]}, "rip": {"25": [5]},
    },
    {
        "id": "shared.standard-version-and-support-evidence",
        "label": "Published standard versions, drafts, and implementation support",
        "rationale": "Both slices distinguish published standards from drafts and compiler/library support, and require checking actual language mode and implementation evidence. Historical feature inventories remain version-specific rather than implied by a standard label.",
        "lc": {"0": ["0.12 —", "0.13 —"]}, "rip": {"1": [2], "124": [1, 2, 4]},
    },
    {
        "id": "shared.fundamental-type-domains",
        "label": "Fundamental type categories and representable domains",
        "rationale": "Both slices classify arithmetic, boolean, character, and void types by the kinds and ranges of values they represent. Exact widths/ABI representation are not inferred from type names and are addressed separately.",
        "lc": {"4": ["4.1 —", "4.2 —", "4.7 —", "4.11 —"]},
        "rip": {"10": [1, 2, 3, 4, 7, 8, 11]},
    },
    {
        "id": "shared.operator-precedence-and-associativity",
        "label": "Operator precedence and associativity",
        "rationale": "Both slices teach how grammar precedence and associativity determine expression grouping independently of textual execution order. Overloaded operators retain the built-in precedence table.",
        "lc": {"6": ["6.1 —"]}, "rip": {"74": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.friend-access-boundaries",
        "label": "Friend declarations as narrowly granted access",
        "rationale": "Both slices show that friendship grants specific declarations access to private state without making the friend a member or making friendship reciprocal. Appropriate friend use remains an encapsulation design choice.",
        "lc": {"15": ["15.8 —", "15.9 —"]}, "rip": {"47": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.this-object-expression",
        "label": "The implicit object parameter and this expression",
        "rationale": "Both slices explain that a non-static member function operates on an implicit object and can use this to refer to that object. Static members have no this expression; ref-qualified overload rules are tracked separately.",
        "lc": {"15": ["15.1 —"]}, "rip": {"126": [1, 2, 3, 4, 5]},
    },
    {
        "id": "shared.member-function-ref-qualification",
        "label": "Ref-qualified member overloads and safe rvalue borrowing",
        "rationale": "Both lessons select member overloads from the value category of the implicit object. The interface can expose borrowing on lvalues while requiring an owning result or rejecting an rvalue call; this is distinct from ordinary reference binding and from the type of `this`.",
        "lc": {"15": ["15.10 —"]}, "rip": {"126": [6, 7]},
    },
    {
        "id": "shared.range-for-iteration-policy",
        "label": "Range-based iteration and element access policy",
        "rationale": "Both slices use range iteration while requiring an explicit choice among copies, read-only borrows, and mutable references. Loop-form syntax and iterator-category guarantees remain separate.",
        "lc": {"16": ["16.8 —"]}, "rip": {"56": [7]},
    },
    {
        "id": "shared.reserved-keywords-and-identifiers",
        "label": "Reserved keywords and identifier naming",
        "rationale": "Both slices identify reserved tokens and distinguish them from ordinary identifiers and context-sensitive tokens, preventing invalid declarations and misleading terminology.",
        "lc": {"1": ["1.7 —"]}, "rip": {"58": [1, 2, 3, 4]},
    },
    {
        "id": "shared.source-comments-and-maintained-notes",
        "label": "Comment forms, intent, and maintainability",
        "rationale": "Both lessons distinguish line and block comments and discuss comments as a place for intent or constraints rather than syntax narration. Temporarily commenting out code is not treated as source control.",
        "lc": {"1": ["1.2 —"]}, "rip": {"1": [6, 7, 8, 9, 10]},
    },
    {
        "id": "shared.function-declaration-call-and-return",
        "label": "Function declarations, definitions, calls, and return contracts",
        "rationale": "Both slices teach the caller/callee contract across declaration, definition, argument passing, call execution, and return behavior. Overload ranking and default-argument substitution are separate rules.",
        "lc": {"2": ["2.1 —", "2.2 —", "2.3 —", "2.7 —"]}, "rip": {"1": [11, 12, 13, 14], "136": [5]},
    },
    {
        "id": "shared.default-function-arguments",
        "label": "Default function arguments at call sites",
        "rationale": "Both slices treat default arguments as declaration-specified values supplied when a call omits trailing arguments. A default argument does not create a distinct overload and must not be repeated inconsistently across declarations.",
        "lc": {"11": ["11.5 —"]}, "rip": {"1": [16]},
    },
    {
        "id": "shared.hosted-main-and-program-statements",
        "label": "Hosted main entry point and statement sequence",
        "rationale": "Both slices describe the hosted entry point and the role of ordinary statements in a program body. Process exit status and platform console behavior are qualified separately.",
        "lc": {"1": ["1.1 —"]}, "rip": {"1": [4]},
    },
    {
        "id": "shared.user-defined-literal-operators",
        "label": "User-defined literal operators and checked suffix values",
        "rationale": "Both treatments define user-defined literal suffix operators and require validating the literal value/characters before constructing a domain type. Standard chrono literal namespaces and literal grammar forms are version-qualified.",
        "lc": {"B": [{"prefix": "B.1 —", "objectives": [22]}]}, "rip": {"141": [1, 2, 3, 4, 5, 6]},
    },
    {
        "id": "shared.undefined-behavior-and-valid-execution",
        "label": "Undefined behavior, uninitialized values, and diagnostic categories",
        "rationale": "Both slices distinguish undefined behavior from implementation-defined or unspecified choices and prohibit tests that assert a particular result after a UB trigger. They use compile-time diagnostics and controlled validation to teach the boundary without executing UB.",
        "lc": {"1": ["1.6 —"]}, "rip": {"136": [1, 2, 3, 10], "66": [1, 2]},
    },
    {
        "id": "shared.integer-remainder-domain",
        "label": "Integer division/remainder domain and exceptional inputs",
        "rationale": "Both slices derive remainder behavior from integer division and require guarding exceptional operand pairs such as the signed minimum divided by negative one. Modulo arithmetic and unsigned wrapping are distinct.",
        "lc": {"6": ["6.3 —"]}, "rip": {"136": [8]},
    },
    {
        "id": "shared.signed-arithmetic-overflow-preconditions",
        "label": "Preconditions for signed arithmetic without overflow",
        "rationale": "Both slices require proving operand bounds before evaluating a signed arithmetic result, because an unrepresentable signed result has undefined behavior. A post-operation check cannot repair an already undefined expression.",
        "lc": {"6": ["6.2 —"]}, "rip": {"136": [9]},
    },
    {
        "id": "shared.mutable-string-literal-boundary",
        "label": "String literal immutability and owned mutable text",
        "rationale": "Both slices separate immutable string-literal storage from mutable owned character arrays and prohibit writes through a cast or non-const pointer. C-string termination and encoding remain separate concerns.",
        "lc": {"17": ["17.10 —", "17.11 —"]}, "rip": {"136": [6]},
    },
]

# Exact source-local decisions for substantive topics with no lesson-level
# counterpart in the other frozen source. These remain individual concept
# identities; they are not merged merely because their applications resemble
# another topic. Keep this list selective and rationale-backed.
UNIQUE = [
    {"source": "learncpp", "chapter": "20", "title_prefix": "20.4 —", "id": "unique.learncpp.command-line-arguments", "label": "Hosted command-line argument interface", "rationale": "The LearnCpp lesson teaches the hosted `main` argument contract and parsing of program arguments. The frozen RIP inventory has no dedicated command-line arguments lesson; client/server examples are not an equivalent command-line interface."},
    {"source": "learncpp", "chapter": "20", "title_prefix": "20.5 —", "id": "unique.learncpp.c-varargs", "label": "C-style variadic function arguments", "rationale": "This lesson teaches the untyped ellipsis and `va_list` protocol, including default promotions and its mismatch hazards. RIP parameter-pack lessons cover statically typed templates, which are a comparison alternative rather than an equivalent C-varargs facility."},
    {"source": "learncpp", "chapter": "13", "title_prefix": "13.y —", "id": "unique.learncpp.language-reference-workflow", "label": "Using a language reference", "rationale": "This lesson teaches how to use normative references and interpret wording for a language question. RIP's standard-history overview does not provide a matching reference-navigation workflow."},
    {"source": "learncpp", "chapter": "A", "title_prefix": "A.2 —", "id": "unique.learncpp.visual-studio-library-workflow", "label": "Visual Studio library integration workflow", "rationale": "The lesson is specific to configuring and linking libraries through Visual Studio project settings. RIP's build-system material does not teach this IDE-specific workflow."},
    {"source": "learncpp", "chapter": "A", "title_prefix": "A.3 —", "id": "unique.learncpp.codeblocks-library-workflow", "label": "Code::Blocks library integration workflow", "rationale": "The lesson is specific to configuring and linking libraries through Code::Blocks project settings. RIP's build-system material does not teach this IDE-specific workflow."},
    {"source": "learncpp", "chapter": "0", "title_prefix": "0.6 —", "id": "unique.learncpp.ide-installation", "label": "IDE installation and initial toolchain setup", "rationale": "This lesson surveys installation/setup steps for named integrated development environments. The RIP getting-started examples do not provide the same IDE installation workflow, and general build-system concepts are tracked separately."},
    {"source": "learncpp", "chapter": "B", "title_prefix": "B.5 —", "id": "unique.learncpp.cpp23-feature", "label": "C++23 standard-library and language feature", "per_objective": True, "rationale": "This exact C++23 feature objective is absent from the 2019 RIP Tutorial snapshot, which predates C++23. It is preserved as its own source-specific concept; a related older facility is not treated as an equivalent standardized feature."},
    {"source": "riptutorial", "chapter": 2, "id": "unique.rip.alignment-and-padding", "label": "Object alignment, padding, and alignas requirements", "rationale": "These objectives teach alignment constraints, padding, alignof, and alignas as object-layout and storage requirements. LearnCpp discusses sizeof and warns against serializing object layout, but has no lesson establishing these alignment rules; the concepts are related without being equivalent."},
    {"source": "riptutorial", "chapter": 12, "include_objectives": [5, 11, 14, 20], "id": "unique.rip.std-bitset-operations", "label": "std::bitset indexing, mutation, and fixed width", "rationale": "These objectives depend on std::bitset's indexed operations and fixed logical width. LearnCpp's bitwise operator coverage addresses integer expressions and masks, not the bitset container interface or its bounds contract.", "related_concept_ids": ["shared.bitwise-operations-and-masks"]},
    {"source": "riptutorial", "chapter": 10, "include_objectives": [5, 6, 12], "id": "unique.rip.unicode-code-unit-types", "label": "Unicode code-unit types and wchar_t portability", "rationale": "These objectives distinguish char16_t/char32_t code units, Unicode scalar validity, and implementation-dependent wchar_t width. LearnCpp covers char and encoding-aware conversion but has no matching lesson for these distinct code-unit types; related character-type and string concepts are cross-referenced.", "related_concept_ids": ["shared.fundamental-type-domains", "shared.string-owning-sequence"]},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [6, 8], "id": "unique.rip.unicode-code-unit-types", "label": "Unicode code-unit types and wchar_t portability", "rationale": "These objectives distinguish encoded code units from user-perceived characters and explain that wchar_t is not a portable Unicode interchange type. LearnCpp has related char/string encoding cautions but no equivalent type-portability treatment.", "related_concept_ids": ["shared.fundamental-type-domains", "shared.string-owning-sequence"]},
    {"source": "riptutorial", "chapter": 35, "id": "unique.rip.chrono-clocks-and-calendar", "label": "Clock, duration, and calendar-time semantics", "rationale": "The source objectives distinguish monotonic elapsed-time measurement from wall-clock time and calendar/time-zone interpretation. LearnCpp's profiling and performance material does not specify the chrono clock or calendar interfaces.", "related_concept_ids": ["shared.performance-measurement-method"]},
    {"source": "riptutorial", "chapter": 63, "include_objectives": [11], "id": "unique.rip.borrowed-range-view", "label": "Borrowed subranges and view lifetime", "rationale": "This objective requires a view to limit iteration while borrowing the underlying range, so the view cannot outlive its source. LearnCpp covers range-for element access but not the distinct view/borrow lifetime contract.", "related_concept_ids": ["shared.range-for-iteration-policy"]},
    {"source": "riptutorial", "chapter": 65, "include_objectives": [1, 2, 3, 7, 10], "id": "unique.rip.metaprogramming-strategy-and-tag-dispatch", "label": "Metaprogramming strategy, traits, and tag dispatch", "rationale": "These objectives compare type/value computation strategies, tag dispatch, and compile-time trait selection as an integrated design space. LearnCpp covers individual templates and constraints but does not teach this taxonomy and tag-dispatch implementation technique as a dedicated lesson.", "related_concept_ids": ["shared.templates-parameterization", "shared.templates-constraints-detection", "shared.compile-time-constant-evaluation"]},
    {"source": "riptutorial", "chapter": 65, "include_objectives": [4], "id": "unique.rip.constexpr-fold-synthesis", "label": "Recursive constexpr and fold-expression comparison", "rationale": "This objective deliberately integrates recursive constexpr evaluation with a fold over an integer sequence and overflow analysis. The component compile-time and pack concepts are covered separately in LearnCpp, but the combined comparison objective is source-specific.", "related_concept_ids": ["shared.compile-time-constant-evaluation", "shared.templates-packs-metaprogramming"]},
    {"source": "riptutorial", "chapter": 79, "id": "unique.rip.perfect-forwarding", "label": "Perfect forwarding and forwarding factories", "rationale": "Forwarding-reference deduction and std::forward preserve cv/ref category through a wrapper; the frozen LearnCpp objectives do not teach this forwarding-reference contract or factory pattern. General deduction and copy/move are related prerequisites, not substitutes.", "related_concept_ids": ["shared.templates-deduction", "shared.copy-move-special-members"]},
    {"source": "riptutorial", "chapter": 80, "id": "unique.rip.pimpl", "label": "Pimpl ownership and compilation firewall", "rationale": "Pimpl's incomplete implementation type, out-of-line destruction, and indirection tradeoff form a specific compilation-firewall idiom absent from LearnCpp. Class encapsulation, RAII, and ODR are relevant prerequisites but do not teach the idiom.", "related_concept_ids": ["shared.class-types-invariants-access", "shared.raii-resource-ownership", "shared.translation-unit-headers-and-odr"]},
    {"source": "riptutorial", "chapter": 121, "include_objectives": [7], "id": "unique.rip.auto-storage-to-deduction-evolution", "label": "Evolution of auto from storage specifier to placeholder", "rationale": "This objective compares the historical storage-class use of auto with modern placeholder type deduction. The LearnCpp auto/type-deduction lessons teach the current placeholder feature, not the source-specific historical transition.", "related_concept_ids": ["shared.templates-deduction"]},
    {"source": "riptutorial", "chapter": 69, "id": "unique.rip.mutex-types-and-locking-api", "label": "Mutex types, lock ownership, and deadlock avoidance", "rationale": "The source objectives specify the standard mutex family, RAII lock wrappers, timed/deferred/adopted ownership, shared locks, and multi-lock deadlock avoidance. LearnCpp's frozen curriculum has no dedicated mutex API lesson; RAII and data-race concepts are prerequisites, not substitutes.", "related_concept_ids": ["shared.raii-resource-ownership", "unique.rip.memory-model"]},
    {"source": "riptutorial", "chapter": 109, "id": "unique.rip.atomic-types", "label": "Atomic types and atomic operations", "rationale": "Atomic object requirements and operations have no dedicated LearnCpp lesson; synchronization and ordinary data-race discussions do not define the atomic interface or progress properties."},
    {"source": "riptutorial", "chapter": 85, "include_objectives": [1, 2, 3, 4], "id": "unique.rip.profiling-tools", "label": "Profiler setup, artifacts, and call-graph interpretation", "rationale": "These objectives teach concrete gprof and Google CPU-profiler workflows, artifact conversion, sampling limits, and capability reporting. LearnCpp covers measurement principles but not these profiler-specific commands and formats.", "related_concept_ids": ["shared.performance-measurement-method"]},
    {"source": "riptutorial", "chapter": 90, "id": "unique.rip.refactoring-techniques", "label": "Behavior-preserving refactoring methods", "rationale": "The source chapter's staged cleanup and comparison techniques form a refactoring workflow; LearnCpp's optimization lessons address runtime cost and the as-if rule but do not teach this workflow as a lesson. Behavior preservation and measurement remain related concepts.", "related_concept_ids": ["shared.optimization-as-if-semantics", "shared.performance-measurement-method"]},
    {"source": "riptutorial", "chapter": 95, "include_objectives": [1, 2, 3], "id": "unique.rip.multi-result-api-choices", "label": "Value returns versus output-parameter APIs", "rationale": "These objectives compare one result value with pointer/reference output parameters and choose an API contract for server computations. LearnCpp discusses individual parameter and reference rules but has no equivalent multi-result API design lesson.", "related_concept_ids": ["shared.function-parameter-passing", "shared.reference-binding-lifetime"]},
    {"source": "riptutorial", "chapter": 95, "include_objectives": [7, 9, 10, 11], "id": "unique.rip.variable-length-result-transport", "label": "Callbacks and output iterators for variable-length results", "rationale": "These objectives choose a callback, dynamic container, or output iterator when result cardinality is not fixed. LearnCpp has no matching variable-length result-transport design lesson; container and callable mechanics are related prerequisites.", "related_concept_ids": ["shared.lambda-closure-capture", "shared.container-generic-invariants"]},
    {"source": "riptutorial", "chapter": 116, "include_objectives": [1], "id": "unique.rip.std-pair-orientation", "label": "std::pair chapter scope and source-era survey", "rationale": "This section is an orientation to the PDF chapter rather than a pair operation. It records source scope and historical qualification, which has no equivalent objective in LearnCpp's feature lessons."},
    {"source": "riptutorial", "chapter": 118, "include_objectives": [5, 15], "id": "unique.rip.command-tokenization", "label": "Bounded command splitting and quoted tokenization", "rationale": "These objectives specify splitting and tokenizing command text while preserving empty fields and quoted syntax. General std::string operations do not teach a bounded command grammar or parser state machine.", "related_concept_ids": ["shared.string-owning-sequence", "shared.string-view-borrow"]},
    {"source": "riptutorial", "chapter": 118, "include_objectives": [20, 24], "id": "unique.rip.character-encoding-conversion", "label": "Unicode validation and wide-character conversion boundaries", "rationale": "These objectives require explicit encoding conversion and reject malformed UTF-8 rather than assuming wchar_t width or locale behavior. LearnCpp offers encoding cautions but no complete conversion/validation procedure; code-unit semantics are cross-referenced separately.", "related_concept_ids": ["unique.rip.unicode-code-unit-types", "shared.string-owning-sequence"]},
    {"source": "riptutorial", "chapter": 123, "include_objectives": [6], "id": "unique.rip.perfect-forwarding", "label": "Perfect forwarding and forwarding factories", "rationale": "This objective uses a forwarding-reference parameter and std::forward to preserve cv/ref category through a wrapper; LearnCpp has no dedicated perfect-forwarding lesson. Type deduction and move semantics are related prerequisites, not equivalent forwarding behavior.", "related_concept_ids": ["shared.templates-deduction", "shared.copy-move-special-members"]},
    {"source": "riptutorial", "chapter": 123, "include_objectives": [10, 12, 14], "id": "unique.rip.template-interface-extensions", "label": "Default template arguments, template-template parameters, and custom deleters", "rationale": "These objectives cover advanced template interface shapes and a custom-deleter representation detail absent from the frozen LearnCpp lesson objectives. General template declarations and smart-pointer ownership are related concepts, not a match for these specific interfaces.", "related_concept_ids": ["shared.templates-parameterization", "shared.raii-resource-ownership"]},
    {"source": "riptutorial", "chapter": 76, "include_objectives": [2], "id": "unique.rip.empty-base-optimization", "label": "Empty-base optimization and object layout", "rationale": "Empty-base optimization is an implementation-sensitive object-layout technique not taught as a dedicated LearnCpp feature. The standard does not promise a particular ABI representation.", "related_concept_ids": ["unique.rip.object-layout"]},
    {"source": "riptutorial", "chapter": 76, "include_objectives": [4, 6], "id": "unique.rip.optimization-techniques", "label": "Redundant-work removal and loop-invariant hoisting", "rationale": "These objectives teach specific transformations such as removing redundant operations and hoisting invariant computation. LearnCpp covers measurement and as-if behavior but not these source-specific optimization transformations as a lesson.", "related_concept_ids": ["shared.performance-measurement-method", "shared.optimization-as-if-semantics"]},
    {"source": "riptutorial", "chapter": 76, "include_objectives": [8, 9], "id": "unique.rip.container-and-small-object-performance", "label": "Container tradeoffs and small-object optimization", "rationale": "The objectives compare container operation/locality tradeoffs and implementation-specific small-object storage thresholds. Generic vector rules do not promise the representation or lookup behavior of other containers or SBO.", "related_concept_ids": ["shared.container-vector", "shared.container-generic-invariants"]},
    {"source": "riptutorial", "chapter": 4, "id": "unique.rip.arithmetic-metaprogramming", "label": "Arithmetic metaprogramming and compile-time algorithms", "rationale": "The chapter's recursive arithmetic metaprogram and exponentiation algorithm are specific compile-time computation techniques absent from LearnCpp's introductory constexpr material. Compile-time evaluation and templates are related foundations, not an equivalent algorithm lesson.", "related_concept_ids": ["shared.compile-time-constant-evaluation", "shared.templates-parameterization"]},
    {"source": "riptutorial", "chapter": 33, "id": "unique.rip.crtp", "label": "Curiously recurring template pattern", "rationale": "CRTP's self-type relationship and static dispatch pattern have no dedicated LearnCpp lesson. Ordinary templates and runtime inheritance are related mechanisms but do not teach the pattern's interface constraints.", "related_concept_ids": ["shared.templates-parameterization", "shared.inheritance-substitutability-access"]},
    {"source": "riptutorial", "chapter": 37, "id": "unique.rip.design-pattern-implementations", "label": "Observer, adapter, factory, and builder implementation patterns", "rationale": "The chapter applies named object-design patterns and compares their ownership and coupling tradeoffs; LearnCpp's class relationship lessons do not provide this pattern catalog or the same implementation exercises.", "related_concept_ids": ["shared.class-types-invariants-access", "shared.inheritance-substitutability-access"]},
    {"source": "riptutorial", "chapter": 45, "include_objectives": [1, 2, 9], "id": "unique.rip.label-and-jump-control-flow", "label": "Labels, goto, and structured cleanup", "rationale": "These objectives address labels, jump restrictions, and cleanup alternatives. LearnCpp's structured loops/branches do not teach goto/label constraints; RAII is a related cleanup technique.", "related_concept_ids": ["shared.loop-control-flow", "shared.raii-resource-ownership"]},
    {"source": "riptutorial", "chapter": 58, "include_objectives": [5], "id": "unique.rip.asm-keyword", "label": "Implementation-specific asm keyword", "rationale": "The asm keyword and its compiler-defined behavior are implementation-specific and have no corresponding LearnCpp lesson; the server course treats it as a portability boundary."},
    {"source": "riptutorial", "chapter": 58, "include_objectives": [8], "id": "unique.rip.dependent-type-disambiguation", "label": "Dependent nested-type disambiguation", "rationale": "The `typename` disambiguator and dependent nested-type parsing have no dedicated LearnCpp objective. General template syntax and alias templates are related but do not state the parser rule.", "related_concept_ids": ["shared.templates-parameterization", "shared.templates-aliases"]},
    {"source": "riptutorial", "chapter": 58, "include_objectives": [10], "id": "unique.rip.keyword-contracts-survey", "label": "Cross-keyword language-contract survey", "rationale": "This objective integrates distinct contracts for void, volatile, virtual, this, exceptions, and friendship in a source-specific survey. The component concepts are taught in separate lessons, so one shared rule would collapse unrelated semantics.", "related_concept_ids": ["shared.this-object-expression", "shared.exception-propagation", "shared.class-types-invariants-access", "shared.const-correctness-interfaces"]},
    {"source": "riptutorial", "chapter": 121, "include_objectives": [2, 3, 5], "id": "unique.rip.legacy-storage-keyword-history", "label": "Historical storage-class keywords and modern status", "rationale": "These objectives audit source-era descriptions and the modern removal/status of register and other storage-class terminology. LearnCpp teaches current declarations but not this historical source reconciliation exercise.", "related_concept_ids": ["shared.static-storage-duration", "shared.internal-external-linkage"]},
    {"source": "riptutorial", "chapter": 14, "include_objectives": [4, 6], "id": "unique.rip.cmake-and-build-tool-roles", "label": "CMake and build-system role distinctions", "rationale": "These objectives identify CMake as a project description/generator and compare configuration systems with build executors. LearnCpp's introductory build lessons explain the general graph but do not teach these specific tool roles.", "related_concept_ids": ["shared.build-graph-and-compilation-phases"]},
    {"source": "riptutorial", "chapter": 14, "include_objectives": [9, 12, 16], "id": "unique.rip.build-tool-portability-and-selection", "label": "Build-tool documentation, portability, and selection", "rationale": "These objectives require checking declared tool versions, evaluating platform portability, and rejecting legacy tools when they do not meet current project requirements. The language-neutral build graph is related, but these tool-selection outcomes have no exact LearnCpp lesson match.", "related_concept_ids": ["shared.build-graph-and-compilation-phases"]},
    {"source": "riptutorial", "chapter": 14, "include_objectives": [10, 11, 13, 15], "id": "unique.rip.alternative-build-tools", "label": "SCons, Ninja, NMAKE, and Autotools", "rationale": "These objectives survey distinct alternative build-system interfaces and generated metadata. LearnCpp covers compiler/build configuration at a general level but not these tool-specific semantics.", "related_concept_ids": ["shared.build-graph-and-compilation-phases"]},
    {"source": "riptutorial", "chapter": 14, "include_objectives": [14], "id": "unique.rip.build-versus-application-configuration", "label": "Build configuration versus application configuration", "rationale": "This objective separates build-time target/option selection from runtime application settings. LearnCpp's build configuration material concerns compiler/build modes and has no matching runtime configuration boundary exercise.", "related_concept_ids": ["shared.build-graph-and-compilation-phases"]},
    {"source": "riptutorial", "chapter": 25, "include_objectives": [2, 4, 6, 7, 8, 9, 11], "id": "unique.rip.compiler-and-ide-workflows", "label": "Compiler-driver, IDE, and browser-build workflows", "rationale": "These objectives compare concrete GCC, MSVC, Clang, IDE, and browser compilation workflows and require translating GUI actions into reproducible commands/evidence. LearnCpp introduces compiler configuration but does not cover this multi-tool workflow comparison.", "related_concept_ids": ["shared.build-graph-and-compilation-phases", "shared.compiler-linker-diagnostic-phases"]},
    {"source": "riptutorial", "chapter": 1, "include_objectives": [5], "id": "unique.rip.first-program-concept-integration", "label": "First-program concept integration exercise", "rationale": "This section is a single integrated beginner task combining namespace qualification, stream insertion, string literals, statement syntax, and hosted main behavior. Those component rules are shared elsewhere, but LearnCpp has no equivalent combined exercise objective.", "related_concept_ids": ["shared.namespace-organization-and-qualification", "shared.streams-formatting-validation", "shared.literal-forms-and-user-defined-literals", "shared.hosted-main-and-program-statements"]},
    {"source": "riptutorial", "chapter": 22, "include_objectives": [17], "id": "unique.rip.member-operation-integration", "label": "Member cv/ref/virtual dispatch integration", "rationale": "This objective integrates implicit-object type, cv/ref-qualified operations, and virtual dispatch into one instance-operation review. Component concepts are taught separately; the source-specific combined task is not equivalent to any one component lesson.", "related_concept_ids": ["shared.this-object-expression", "shared.member-function-ref-qualification", "shared.virtual-dispatch-override"]},
    {"source": "riptutorial", "chapter": 22, "include_objectives": [18], "id": "unique.rip.unnamed-types", "label": "Unnamed classes, enums, and members", "rationale": "The declaration identity and scope rules for unnamed types and anonymous members have no dedicated LearnCpp lesson; unnamed namespaces are a separate entity and are not equated."},
    {"source": "riptutorial", "chapter": 12, "include_objectives": [25], "id": "unique.rip.ascii-case-bit-trick", "label": "ASCII-specific bit manipulation for letter case", "rationale": "This objective uses an ASCII-specific bit property for letter-case conversion and explicitly forbids generalizing it to Unicode. LearnCpp bitwise lessons cover masks but not this character-encoding-dependent trick.", "related_concept_ids": ["shared.bitwise-operations-and-masks"]},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [1], "id": "unique.rip.unspecified-behavior", "label": "Unspecified and implementation-defined behavior classification", "rationale": "These objectives distinguish implementation-defined choices from unspecified and undefined behavior, require consulting implementation documentation, and reject guesses as portable contracts. LearnCpp's UB introduction alone does not cover these categories or documentation duties."},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [4, 10], "id": "unique.rip.byte-versus-octet", "label": "C++ byte, bits, and protocol octets", "rationale": "These objectives distinguish the standard byte as a char-sized storage unit from an eight-bit protocol octet and require explicit byte-width assumptions at the wire boundary. LearnCpp fixed-width integer lessons do not teach this exact byte/octet distinction."},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [7], "id": "unique.rip.bool-object-representation", "label": "Boolean object size and representation", "rationale": "The objective concerns implementation-dependent bool storage size and representation, not the two-value logical domain covered by LearnCpp's bool lesson."},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [9], "id": "unique.rip.abi-data-model-widths", "label": "ABI data models and pointer/integer widths", "rationale": "This objective compares ABI models to show where long and pointer widths diverge across targets. LearnCpp's numeric-range lessons do not teach platform data-model families or ABI predictions.", "related_concept_ids": ["shared.integer-conversion-range", "unique.rip.object-layout"]},
    {"source": "riptutorial", "chapter": 52, "include_objectives": [11], "id": "unique.rip.pointer-integer-casts", "label": "Pointer and integer conversions", "rationale": "This objective treats pointer/integer conversions as implementation-defined address transport. LearnCpp has no dedicated lesson for these conversions; numeric protocol codecs are not portable object-address serialization."},
    {"source": "riptutorial", "chapter": 68, "include_objectives": [1, 2], "id": "unique.rip.mutable-data-members", "label": "Mutable data members and logical constness", "rationale": "These objectives concern the `mutable` data-member specifier and logical constness of object state. LearnCpp's mutable-lambda lesson concerns closure call operators, a related but different language rule.", "related_concept_ids": ["shared.const-correctness-interfaces", "shared.lambda-closure-capture"]},
    {"source": "riptutorial", "chapter": 121, "include_objectives": [4], "id": "unique.rip.mutable-data-members", "label": "Mutable data members and logical constness", "rationale": "This objective uses a mutable data member for logically invisible cache state and stresses that mutable does not provide thread safety. LearnCpp covers mutable closure state rather than mutable class members.", "related_concept_ids": ["shared.const-correctness-interfaces", "shared.lambda-closure-capture"]},
    {"source": "riptutorial", "chapter": 133, "include_objectives": [1], "id": "unique.rip.type-keyword-integration", "label": "Class, enum, and union keyword integration", "rationale": "This chapter-level example exercise integrates class-key defaults, elaborated type names, opaque/scoped enums, and incomplete unions. The source lessons cover those component rules separately, so this integrated survey remains source-specific.", "related_concept_ids": ["shared.class-types-invariants-access", "shared.enumeration-types-and-conversions", "unique.rip.unions"]},
    {"source": "riptutorial", "chapter": 146, "include_objectives": [1], "id": "unique.rip.variable-declaration-keyword-survey", "label": "Variable declaration keyword integration survey", "rationale": "This source-specific examples objective brings together const/volatile qualification, signedness, and expression-derived declarations. Each component has a separate shared or source-specific rule; no single LearnCpp objective represents this combined survey.", "related_concept_ids": ["shared.const-correctness-interfaces", "shared.integer-conversion-range", "shared.templates-deduction", "unique.rip.volatile-qualification"]},
    {"source": "riptutorial", "chapter": 146, "include_objectives": [6], "id": "unique.rip.volatile-qualification", "label": "Volatile-qualified access and implementation interactions", "rationale": "The volatile keyword imposes access constraints distinct from const and is not a synchronization primitive. LearnCpp has no dedicated volatile lesson; const-correctness provides related qualification context only.", "related_concept_ids": ["shared.const-correctness-interfaces", "unique.rip.memory-model"]},
    {"source": "riptutorial", "chapter": 41, "include_objectives": [7], "id": "unique.rip.type-punning-casts", "label": "Pointer type punning and aliasing restrictions", "rationale": "The selected objective concerns the exact object-access and aliasing limits for reinterpret_cast. LearnCpp has no dedicated type-punning lesson; pointer arithmetic and representation lessons do not establish permission to access an object through an unrelated type."},
    {"source": "riptutorial", "chapter": 41, "include_objectives": [8], "id": "unique.rip.pointer-integer-casts", "label": "Pointer and integer conversions", "rationale": "This objective treats pointer/integer conversions as implementation-defined address transport. The LearnCpp inventory has no dedicated lesson for these conversions; numeric protocol codecs are not portable object-address serialization."},
    {"source": "riptutorial", "chapter": 41, "include_objectives": [12], "id": "unique.rip.pointer-member-casts", "label": "Pointer-to-member conversions", "rationale": "This objective concerns conversions between pointer-to-member types and their class relationship constraints. Ordinary object pointers and member selection do not establish these conversion rules, and LearnCpp has no dedicated lesson."},
    {"source": "riptutorial", "chapter": 41, "include_objectives": [13], "id": "unique.rip.void-pointer-casts", "label": "void pointer conversion boundaries", "rationale": "This objective concerns conversion from void* back to an object pointer with type, alignment, and lifetime preconditions. The LearnCpp inventory has no dedicated void* lesson; the course's C ABI lab is a separate application context."},
    {"source": "riptutorial", "chapter": 41, "include_objectives": [6], "id": "unique.rip.const-cast", "label": "Casting away const qualification", "rationale": "This objective addresses the special precondition for modifying an object after const qualification is cast away. The LearnCpp const lessons do not teach const_cast's modification rule, and ordinary cv-qualified pointer use is not equivalent."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [13], "id": "unique.rip.object-type-accessibility", "label": "Type-accessible object representations", "rationale": "This objective concerns which glvalue types may access an object's stored value under aliasing and lifetime rules. LearnCpp has no dedicated object-representation accessibility lesson; cast syntax alone does not establish permission."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [18], "id": "unique.rip.library-customization-points", "label": "Permitted standard-library customization points", "rationale": "This objective concerns the precise library-defined extension points where user declarations may affect standard-library behavior. LearnCpp has no dedicated customization-point permission lesson, and general templates do not imply that arbitrary overloads may be added to std."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [20], "id": "unique.rip.static-downcast-precondition", "label": "Static downcast object precondition", "rationale": "This objective concerns the dynamic-type precondition on a static downcast and the resulting undefined behavior when the object is not actually of the derived type. A checked dynamic_cast is a different operation, not a direct equivalent."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [22], "id": "unique.rip.const-object-modification", "label": "Modification through a cast of an originally const object", "rationale": "This objective distinguishes removing a view qualifier from permission to modify the original object. The frozen LearnCpp source has no dedicated const_cast/object-origin rule, so it remains a source-specific UB objective."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [23, 24], "id": "unique.rip.member-pointer-object-preconditions", "label": "Pointer-to-member application and conversion preconditions", "rationale": "These objectives require that a member pointer be applied only to a compatible object and converted only along permitted class relationships. The LearnCpp inventory has no dedicated pointer-to-member type lesson."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [27], "id": "unique.rip.noreturn-contract", "label": "The noreturn declaration contract", "rationale": "This objective concerns the implementation obligation that a function declared noreturn never return normally. The LearnCpp inventory has no dedicated noreturn contract lesson; early process termination is a different topic."},
    {"source": "riptutorial", "chapter": 136, "include_objectives": [29], "id": "unique.rip.template-instantiation-limits", "label": "Template instantiation depth and translation limits", "rationale": "This objective classifies unbounded template instantiation as translation failure or implementation resource limits rather than runtime undefined behavior. LearnCpp has no dedicated diagnostic-category lesson for template instantiation depth."},
    {"source": "riptutorial", "chapter": 6, "id": "unique.rip.atomic-types", "label": "Atomic types and atomic operations", "rationale": "The RIP chapter teaches std::atomic object operations and their type constraints as a dedicated topic; the frozen LearnCpp inventory has no atomic-types lesson. General concurrency concepts are not treated as equivalent to atomic object semantics."},
    {"source": "riptutorial", "chapter": 7, "id": "unique.rip.attributes", "label": "Standard and implementation attributes", "rationale": "This chapter surveys attribute syntax and implementation/toolchain annotations. The frozen LearnCpp inventory has no dedicated attribute lesson, and compiler warning configuration is not semantically equivalent to attributes."},
    {"source": "riptutorial", "chapter": 11, "id": "unique.rip.bitfields", "label": "Bit-field members", "rationale": "Bit-fields are class data members with implementation-defined allocation and addressability rules. Neither LearnCpp bit masks nor ordinary packed protocol bytes teach this object-layout feature."},
    {"source": "riptutorial", "chapter": 15, "id": "unique.rip.c-incompatibilities", "label": "C and C++ incompatibilities", "rationale": "This chapter catalogs source-compatibility differences between C and C++ standards. The LearnCpp introductory history does not provide a corresponding language migration/reference inventory."},
    {"source": "riptutorial", "chapter": 20, "id": "unique.rip.memory-model", "label": "C++ memory model and data races", "rationale": "The dedicated memory-model chapter addresses inter-thread happens-before and data races, which have no dedicated counterpart lesson in the frozen LearnCpp TOC. Atomic operations are separately tracked."},
    {"source": "riptutorial", "chapter": 23, "id": "unique.rip.client-server-examples", "label": "Client/server example architectures", "rationale": "These examples study a particular client/server architecture and are application patterns, not general C++ networking-language instruction in the LearnCpp inventory."},
    {"source": "riptutorial", "chapter": 26, "id": "unique.rip.openmp", "label": "OpenMP parallel programming", "rationale": "The OpenMP chapter teaches a compiler/runtime parallel-programming model and directives absent from the frozen LearnCpp lessons. Standard threads and OpenMP are not interchangeable interfaces."},
    {"source": "riptutorial", "chapter": 42, "id": "unique.rip.expression-templates", "label": "Expression-template technique", "rationale": "Expression templates are a library implementation technique for deferred expression construction and are not taught as a dedicated mechanism in the LearnCpp template chapters."},
    {"source": "riptutorial", "chapter": 50, "id": "unique.rip.futures-promises", "label": "Futures, promises, and asynchronous results", "rationale": "The dedicated future/promise result channel is absent from LearnCpp's frozen TOC. Worker threads and queues do not provide the same shared-state result and exception transport contract."},
    {"source": "riptutorial", "chapter": 55, "id": "unique.rip.internationalization", "label": "Locale and internationalization facets", "rationale": "This chapter's locale and facet facilities have no dedicated LearnCpp lesson. Character encoding and string ownership are distinct from locale-sensitive formatting and classification."},
    {"source": "riptutorial", "chapter": 60, "id": "unique.rip.object-layout", "label": "Object layout and ABI representation", "rationale": "The chapter examines object representation, padding, and layout constraints as ABI questions. LearnCpp's class lessons do not define portable member offsets or ABI layout."},
    {"source": "riptutorial", "chapter": 61, "id": "unique.rip.c-linkage", "label": "Language linkage and C ABI boundaries", "rationale": "The chapter's C language-linkage and ABI boundary rules are distinct from ordinary C++ linkage and ODR, which are covered separately. The LearnCpp inventory has no dedicated C ABI lesson."},
    {"source": "riptutorial", "chapter": 82, "id": "unique.rip.pointer-to-member", "label": "Pointer-to-member values", "rationale": "A pointer-to-member is a distinct type and application operation, not an ordinary object pointer. LearnCpp member selection through pointers/references does not teach the pointer-to-member type model."},
    {"source": "riptutorial", "chapter": 89, "id": "unique.rip.recursive-mutex", "label": "Recursive mutex acquisition", "rationale": "Recursive locking depth and matching unlock obligations are a specific synchronization primitive absent from LearnCpp's inventory; ordinary mutex ownership does not cover recursive acquisition semantics."},
    {"source": "riptutorial", "chapter": 92, "id": "unique.rip.regular-expressions", "label": "Regular-expression matching", "rationale": "The regex grammar, matching modes, captures, and error handling are a library facility with no dedicated LearnCpp counterpart. Command parsing examples are not treated as teaching the regex API."},
    {"source": "riptutorial", "chapter": 98, "id": "unique.rip.semaphores", "label": "Semaphore permits and bounded access", "rationale": "Semaphore permit accounting and acquire/release semantics are a distinct synchronization abstraction absent from LearnCpp's frozen TOC; a bounded queue is not itself a semaphore lesson."},
    {"source": "riptutorial", "chapter": 100, "id": "unique.rip.standard-era-comparisons", "label": "Cross-standard C++ code comparisons", "rationale": "This chapter explicitly compares versions and migration behavior across historical standards. LearnCpp's C++11/14/17/20/23 overviews are feature surveys, not the same side-by-side source-era comparison objective."},
    {"source": "riptutorial", "chapter": 101, "id": "unique.rip.singleton-pattern", "label": "Singleton design pattern tradeoffs", "rationale": "The singleton pattern's process-wide access and construction tradeoffs are a design-pattern topic not covered as a lesson in LearnCpp. Static storage duration alone is not equivalent to singleton design."},
    {"source": "riptutorial", "chapter": 107, "id": "unique.rip.std-any", "label": "std::any type-erased value storage", "rationale": "The std::any API and copyable open-ended value semantics have no dedicated LearnCpp lesson. General type erasure and std::optional do not represent the same value contract."},
    {"source": "riptutorial", "chapter": 110, "id": "unique.rip.forward-list", "label": "std::forward_list singly linked container", "rationale": "The forward_list interface, before-begin operations, and singly-linked invalidation rules have no dedicated LearnCpp counterpart. Generic container principles do not replace this container-specific contract."},
    {"source": "riptutorial", "chapter": 114, "exclude_objectives": [15], "id": "unique.rip.ordered-map", "label": "std::map and std::multimap", "rationale": "Ordered associative map lookup, comparator equivalence, and node invalidation have no dedicated LearnCpp lesson. Generic container/algorithm coverage does not imply map-specific guarantees; source objective 15 on comparator ordering remains in the shared sorting concept."},
    {"source": "riptutorial", "chapter": 117, "exclude_objectives": [6, 7, 8, 9], "id": "unique.rip.ordered-set", "label": "std::set and std::multiset", "rationale": "Ordered unique and duplicate-key set semantics have no dedicated LearnCpp lesson; source objectives 6–9 on ordering predicates remain in the shared sorting concept, while generic sorting algorithms do not establish associative-container lookup or iterator guarantees."},
    {"source": "riptutorial", "chapter": 119, "id": "unique.rip.std-variant", "label": "std::variant and active alternatives", "rationale": "The closed set of type-safe alternatives, valueless state, visitation, and index/type access are not taught by LearnCpp's optional lesson; the two vocabularies model different state spaces."},
    {"source": "riptutorial", "chapter": 127, "id": "unique.rip.synchronization-structures", "label": "Condition variables and synchronization structures", "rationale": "The condition-variable wait predicate, notification, and lock protocol have no dedicated LearnCpp counterpart. Atomic or mutex primitives do not establish the condition-variable protocol."},
    {"source": "riptutorial", "chapter": 128, "id": "unique.rip.threading", "label": "Standard thread creation and joining", "rationale": "Thread lifecycle, argument passing, joining, and detaching have no dedicated LearnCpp lesson. Course use of worker jobs does not replace the standard thread API's lifetime rules."},
    {"source": "riptutorial", "chapter": 131, "id": "unique.rip.type-erasure", "label": "Type-erasure implementation patterns", "rationale": "This chapter's owning erased interface and dispatch implementation have no dedicated LearnCpp lesson; std::function is one library consumer, not the general implementation technique."},
    {"source": "riptutorial", "chapter": 134, "id": "unique.rip.type-traits", "label": "Type traits and compile-time type properties", "rationale": "Type-trait queries and transformations are not covered as a dedicated LearnCpp lesson; SFINAE/constraints are related mechanisms but do not provide the same catalog of type properties."},
    {"source": "riptutorial", "chapter": 137, "id": "unique.rip.unions", "label": "Union storage and active-member lifetime", "rationale": "The union chapter's overlapping storage and active-member lifetime rules have no direct LearnCpp lesson. std::variant is a safer related abstraction, not an equivalent language feature."},
    {"source": "riptutorial", "chapter": 139, "id": "unique.rip.unnamed-types", "label": "Unnamed classes, enums, and members", "rationale": "The declaration identity and scope rules for unnamed types and anonymous members have no dedicated LearnCpp lesson; unnamed namespaces are a separate entity and are not equated."},
    {"source": "riptutorial", "chapter": 140, "id": "unique.rip.unspecified-behavior", "label": "Unspecified behavior classification", "rationale": "The distinctions among unspecified, implementation-defined, and undefined behavior are not a dedicated LearnCpp lesson. LearnCpp's UB introduction does not cover every standards category or its documentation obligations."},
    {"source": "riptutorial", "chapter": 143, "id": "unique.rip.unordered-map", "label": "std::unordered_map hashing and rehashing", "rationale": "Hash/equality requirements, bucket behavior, and rehash invalidation have no dedicated LearnCpp lesson. Ordered map semantics and generic containers are not substitutes for hash-table guarantees."},
]


def expand() -> dict:
    lc = json.loads((ROOT / "course_data/coverage-learncpp.json").read_text())
    rip = json.loads((ROOT / "course_data/coverage-riptutorial.json").read_text())
    lc_entries = lc["entries"]
    rip_by_number = {str(e["chapter"]): e for e in rip["entries"]}
    output = []
    unique_output = []
    assigned: dict[tuple[str, str], str] = {}
    for family in FAMILIES:
        lc_ids = []
        for chapter, selectors in family["lc"].items():
            selectors = selectors if isinstance(selectors, list) else [selectors]
            for entry in lc_entries:
                if str(entry.get("chapter")) != chapter:
                    continue
                for selector in selectors:
                    prefix = selector if isinstance(selector, str) else selector["prefix"]
                    if not entry["title"].startswith(prefix):
                        continue
                    if isinstance(selector, str):
                        lc_ids.extend(obj["id"] for obj in entry["objectives"])
                    else:
                        wanted = set(selector["objectives"])
                        lc_ids.extend(obj["id"] for obj in entry["objectives"]
                                      if int(obj["id"].rsplit("-", 1)[1]) in wanted)
        rip_ids = []
        for chapter, sections in family["rip"].items():
            entry = rip_by_number[chapter]
            rip_ids.extend(f"{entry['id']}/section-{n:03d}" for n in sections)
        if not lc_ids or not rip_ids:
            raise ValueError(f"Empty source side in {family['id']}: LearnCpp={len(lc_ids)}, RIP={len(rip_ids)}")
        for source, ids in (("learncpp", lc_ids), ("riptutorial", rip_ids)):
            for obj_id in ids:
                key = (source, obj_id)
                if key in assigned:
                    raise ValueError(f"Objective assigned twice: {key}, {assigned[key]} and {family['id']}")
                assigned[key] = family["id"]
        output.append({"concept_id": family["id"], "label": family["label"],
                       "rationale": family["rationale"], "learncpp_objectives": lc_ids,
                       "riptutorial_objectives": rip_ids, "review_state": "authored-reviewed"})
    for item in UNIQUE:
        source = item["source"]
        if source == "riptutorial":
            entry = rip_by_number[str(item["chapter"])]
            selected = item.get("include_objectives")
            ids = [obj["id"] for obj in entry.get("objectives", [])
                   if (selected is None or int(obj["id"].rsplit("-", 1)[1]) in set(selected))
                   and int(obj["id"].rsplit("-", 1)[1]) not in set(item.get("exclude_objectives", []))]
        else:
            ids = [obj["id"] for entry in lc_entries if str(entry.get("chapter")) == str(item["chapter"])
                   and entry.get("title", "").startswith(item.get("title_prefix", ""))
                   for obj in entry.get("objectives", [])]
        if not ids:
            raise ValueError(f"Empty unique source selection: {item['id']}")
        for obj_id in ids:
            key = (source, obj_id)
            if key in assigned:
                raise ValueError(f"Objective assigned twice: {key}, {assigned[key]} and {item['id']}")
            assigned[key] = item["id"]
        if item.get("per_objective"):
            source_index = indexes = {obj["id"]: obj for entry in (lc_entries if source == "learncpp" else rip_by_number.values())
                                      for obj in entry.get("objectives", [])}
            for objective_id in ids:
                objective = source_index[objective_id]
                ordinal = objective_id.rsplit("-", 1)[-1]
                unique_output.append({"concept_id": f"{item['id']}.objective-{ordinal}",
                                      "decision_group_id": item["id"],
                                      "label": f"{item['label']}: {objective.get('description', '')[:100]}",
                                      "rationale": item["rationale"], "source": source,
                                      "source_objectives": [objective_id], "review_state": "authored-reviewed"})
        else:
            decision = {"concept_id": item["id"], "label": item["label"],
                        "rationale": item["rationale"], "source": source,
                        "source_objectives": ids, "review_state": "authored-reviewed"}
            if item.get("related_concept_ids"):
                decision["related_concept_ids"] = item["related_concept_ids"]
            unique_output.append(decision)
    # Several source chapter slices may contribute objectives to one unique
    # concept (for example, Unicode code-unit portability). Coalesce those
    # authored rows before importing overlays.
    coalesced_unique: dict[str, dict] = {}
    for decision in unique_output:
        current = coalesced_unique.get(decision["concept_id"])
        if current is None:
            coalesced_unique[decision["concept_id"]] = decision
            continue
        if current["source"] != decision["source"]:
            raise ValueError(f"Unique concept changes source: {decision['concept_id']}")
        current["source_objectives"].extend(decision["source_objectives"])
        current.setdefault("related_concept_ids", []).extend(decision.get("related_concept_ids", []))
    unique_output = list(coalesced_unique.values())
    # Additional decisions are authored as separate, reviewable overlays so
    # source specialists can work without editing this generated master.  The
    # rows name exact source-objective IDs and (for shared rows) exact
    # counterpart sections; merge those identities without inferring matches.
    existing_families = {row["concept_id"]: row for row in output}
    existing_unique = {row["concept_id"]: row for row in unique_output}
    objective_index = {
        obj["id"]: (source, obj)
        for source, entries in (("learncpp", lc_entries),
                                ("riptutorial", list(rip_by_number.values())))
        for entry in entries for obj in entry.get("objectives", [])
    }
    overlay_paths = sorted((ROOT / "course_data/authored").glob("reconciliation-*.json"))
    overlay_rows = []
    overlay_provenance = []
    for path in overlay_paths:
        overlay = json.loads(path.read_text(encoding="utf-8"))
        overlay_provenance.append({
            "path": str(path.relative_to(ROOT)),
            "source": overlay.get("source"),
            "scope": overlay.get("scope"),
            "source_snapshot_sha256": overlay.get("source_snapshot_sha256"),
            "master_crosswalk_snapshot_sha256": overlay.get("master_crosswalk_snapshot_sha256"),
            "rows": len(overlay.get("rows", [])),
            "overlay_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
        for row in overlay.get("rows", []):
            overlay_rows.append((path.name, row))
    new_families: dict[str, dict] = {}
    new_unique: dict[str, dict] = {}
    for path, row in overlay_rows:
        objective_id = row["source_objective_id"]
        if objective_id not in objective_index:
            raise ValueError(f"Unknown objective in {path}: {objective_id}")
        source, _ = objective_index[objective_id]
        if row["decision"] == "shared":
            counterpart_key = "counterpart_riptutorial_objectives" if source == "learncpp" else "counterpart_learncpp_objectives"
            other_source = "riptutorial" if source == "learncpp" else "learncpp"
            counterpart_ids = row.get(counterpart_key, [])
            if not counterpart_ids:
                raise ValueError(f"Shared overlay row has no {other_source} counterpart: {objective_id}")
            if any(objective_index.get(cid, (None,))[0] != other_source for cid in counterpart_ids):
                raise ValueError(f"Invalid {other_source} counterpart in {path}: {objective_id}")
            fid = row["concept_id"]
            family = existing_families.get(fid) or new_families.get(fid)
            if family is None:
                family = {"concept_id": fid, "label": row["label"],
                          "rationale": row["rationale"], "learncpp_objectives": [],
                          "riptutorial_objectives": [], "review_state": "authored-reviewed"}
                new_families[fid] = family
            target = "learncpp_objectives" if source == "learncpp" else "riptutorial_objectives"
            other = "riptutorial_objectives" if source == "learncpp" else "learncpp_objectives"
            family[target].append(objective_id)
            family[other].extend(counterpart_ids)
        elif row["decision"] == "unique":
            cid = row["concept_id"]
            decision = existing_unique.get(cid) or new_unique.get(cid)
            if decision is None:
                decision = {"concept_id": cid, "label": row["label"],
                            "rationale": row["rationale"], "source": source,
                            "source_objectives": [], "review_state": "authored-reviewed"}
                new_unique[cid] = decision
            if decision["source"] != source:
                raise ValueError(f"Unique overlay changes source for {cid}")
            decision["source_objectives"].append(objective_id)
            decision.setdefault("related_concept_ids", []).extend(row.get("related_concept_ids", []))
        else:
            raise ValueError(f"Unknown reconciliation decision in {path}: {row['decision']}")
    for family in new_families.values():
        family["learncpp_objectives"] = sorted(set(family["learncpp_objectives"]))
        family["riptutorial_objectives"] = sorted(set(family["riptutorial_objectives"]))
        output.append(family)
    for decision in new_unique.values():
        decision["source_objectives"] = sorted(set(decision["source_objectives"]))
        decision["related_concept_ids"] = sorted(set(decision.get("related_concept_ids", [])))
        unique_output.append(decision)

    for family in output:
        family["learncpp_objectives"] = sorted(set(family["learncpp_objectives"]))
        family["riptutorial_objectives"] = sorted(set(family["riptutorial_objectives"]))
    for decision in unique_output:
        decision["source_objectives"] = sorted(set(decision["source_objectives"]))
        if "related_concept_ids" in decision:
            decision["related_concept_ids"] = sorted(set(decision["related_concept_ids"]))

    # Validate that no overlay assigns an objective already handled by a
    # curated selector or another overlay. Exact IDs are the authority.
    seen: dict[tuple[str, str], str] = {}
    for family in output:
        for source, key in (("learncpp", "learncpp_objectives"),
                            ("riptutorial", "riptutorial_objectives")):
            for obj_id in family[key]:
                identity = (source, obj_id)
                if identity in seen and seen[identity] != family["concept_id"]:
                    raise ValueError(f"Objective assigned twice: {identity}, {seen[identity]} and {family['concept_id']}")
                seen[identity] = family["concept_id"]
    for decision in unique_output:
        unknown_related = set(decision.get("related_concept_ids", [])) - (
            {f["concept_id"] for f in output} | {u["concept_id"] for u in unique_output})
        if unknown_related:
            raise ValueError(f"Unknown related concepts for {decision['concept_id']}: {sorted(unknown_related)}")
        for obj_id in decision["source_objectives"]:
            identity = (decision["source"], obj_id)
            if identity in seen and seen[identity] != decision["concept_id"]:
                raise ValueError(f"Objective assigned twice: {identity}, {seen[identity]} and {decision['concept_id']}")
            seen[identity] = decision["concept_id"]

    return {
        "schema_version": 1,
        "source": "curated-cross-source-concept-reconciliation",
        "retrieved_at": "2026-10-07",
        "method": "Curated semantic mappings from body-reviewed authored objective descriptions and frozen source-body context. Exact stable source objective IDs and rationale are stored per shared concept; unselected objectives remain pending until reviewed.",
        "authored_overlays": overlay_provenance,
        "families": output,
        "unique_decisions": unique_output,
    }


if __name__ == "__main__":
    data = expand()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(data['families'])} curated families; "
          f"{sum(len(x['learncpp_objectives']) + len(x['riptutorial_objectives']) for x in data['families'])} source-objective assignments")
