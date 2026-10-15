#!/usr/bin/env python3
"""Create required compile-investigation task files without learner solutions."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blocksmith.modernization import FEATURES  # noqa: E402
# stage, file, expected acceptance, task, runtime stdout (optional), rejection diagnostic
TASKS = [
    ("06a", "initialization.cpp", "accept", "Write a Config aggregate with a default port of 25565. Demonstrate default, value, direct, copy, list, aggregate and default-member initialization using initialized objects. Include static_asserts for aggregate and type properties. Print: initialized\\n. Review why reading an uninitialized int is excluded.", "initialized\n", None),
    ("07a", "narrowing.cpp", "reject", "Declare a non-constant double initialized to 3.5 and try to list-initialize an int from it. This must be rejected for narrowing, not for a syntax or link error.", None, "narrow"),
    ("07a", "checked_conversion.cpp", "accept", "Implement a checked length conversion from int64_t to uint32_t. Test -1, 0, UINT32_MAX and UINT32_MAX+1 without overflow. Print: boundaries\\n.", "boundaries\n", None),
    ("14a", "const_view.cpp", "reject", "Create std::span<const std::byte> over a live std::array<std::byte,2>, then attempt to assign to its first element. Rejection must be due to constness.", None, "read.only|const|qualifier"),
    ("14a", "view_lifetime.cpp", "accept", "Build an owning packet buffer and borrowed std::span<const std::byte>. Consume the view while the owner lives. Demonstrate string_view::substr on a live string. Do not return a view of a local owner. Print: live views\\n.", "live views\n", None),
    ("15a", "relocation.cpp", "accept", "Instrument copy/move constructors for a copyable type with a potentially throwing move and for a type with noexcept move. Check std::move_if_noexcept selection with type traits and controlled vector growth. Inject a copy-construction failure and assert unchanged vector contents. Print: strong guarantee\\n. Do not assert a capacity growth factor.", "strong guarantee\n", None),
    ("20a", "container_types.cpp", "accept", "Use static_assert to show raw arrays decay when passed by value, std::array retains extent, and vector<bool>::reference is not bool&. Exercise a 2x3 array and reference_wrapper without accessing invalidated references. Print: container types\\n.", "container types\n", None),
    ("32a", "ranking.cpp", "accept", "Implement both selection sort and std::sort of player records by descending score then ascending name. Verify empty input, equal scores, duplicate records, and comparator irreflexivity/transitivity. Compare results without relying on unstable order for equivalent keys. Print: ranking verified\\n.", "ranking verified\n", None),
    ("32b", "relationships.cpp", "accept", "Model composition with a uniquely owned Session, aggregation with a non-owning World reference, association with a stable player ID, dependency with a log callback argument. Count object lifetimes across disconnect; assert no observer owns the server. Print: ownership verified\\n.", "ownership verified\n", None),
    ("36a", "operators.cpp", "accept", "Implement a coordinate value type with nonmember addition, prefix/postfix increment, const/nonconst subscript, explicit conversion and equality. Check prefix returns a reference and postfix returns the old value. Print: operators verified\\n.", "operators verified\n", None),
    ("36a", "explicit_conversion.cpp", "reject", "Define a coordinate wrapper with an explicit conversion operator to int. Try copy-initialization of int from the wrapper. Rejection must report unavailable implicit conversion.", None, "convert|conversion"),
    ("39", "constant_context.cpp", "accept", "Define constexpr chunk_index(x,z) and consteval configured_limit(). Require both in static_asserts and array bounds. Call the constexpr function with runtime values read from a volatile initialized int to force a runtime path. Assert runtime and compile-time results agree. Print: constexpr and runtime\\n.", "constexpr and runtime\n", None),
    ("39", "immediate_runtime.cpp", "reject", "Define a consteval function, read argc at runtime, and pass argc to that function. This must fail because the invocation is not a constant expression.", None, "constant expression|constant.evaluate|consteval"),
    ("39", "constant_initialization.cpp", "reject", "Declare a non-constexpr function reading runtime state. Use its result to initialize a constinit global. Rejection must describe a non-constant initializer.", None, "constant|constinit"),
    ("40a", "deduction.cpp", "accept", "Build a class template PacketBox<T>, a deduction guide accepting a pair of iterator arguments, and an alias template for immutable byte views. Check CTAD deduces the intended types. Instantiate a specialized encoder and explain where specialization definitions belong. Print: deduction verified\\n.", "deduction verified\n", None),
    ("40a", "deleted_overload.cpp", "reject", "Define encode(int), delete encode(double), then pass a double. Rejection must identify use of the deleted function.", None, "deleted"),
    ("41", "adl.cpp", "accept", "Define a packet type and encode in its namespace. Call encode unqualified from a function template with a dependent argument; verify ADL resolves it. Include a hidden-friend equality operation. Print: adl verified\\n.", "adl verified\n", None),
    ("42", "constraints.cpp", "reject", "Constrain a codec template to unsigned integral types with a C++20 requires clause. Attempt instantiation with std::string. Rejection must identify unsatisfied constraints.", None, "constraint|satisf"),
    ("43", "empty_pack.cpp", "accept", "Implement byte-size aggregation with a fold expression whose identity handles an empty pack. Use index_sequence to expand a tuple into a callback. Test zero, one and three elements. Print: packs verified\\n.", "packs verified\n", None),
    ("43a", "variadic_calls.cpp", "accept", "Use std::apply with a tuple and a typed logging function template. Demonstrate default promotions in a safe C-style variadic function reading an int and a double with va_arg, balanced va_start/va_end. Never execute a mismatched argument read. Print: variadic verified\\n.", "variadic verified\n", None),
    ("44", "forwarding.cpp", "accept", "Use a factory with forwarding references and std::forward, and overload constructors for lvalue and rvalue arguments. Assert the selected overload for each. Explain why named rvalue-reference parameters are lvalues. Print: forwarding verified\\n.", "forwarding verified\n", None),
    ("45", "crtp.cpp", "accept", "Implement a CRTP helper requiring Derived::tick and count calls without virtual functions. Use static_assert to distinguish it from runtime polymorphism. Do not static_cast a base object that is not a Derived. Print: crtp verified\\n.", "crtp verified\n", None),
    ("47", "joining.cpp", "accept", "Create a std::jthread consuming a stop token. Request stop and join deterministically with a synchronization signal; assert one job completes. Avoid sleep-based correctness. Print: joined\\n.", "joined\n", None),
    ("48", "bounded_queue.cpp", "accept", "Implement a capacity-one queue with condition_variable. Inject deterministic producer/consumer gates; assert blocked producer resumes after pop and close wakes every waiter. Join all threads. Print: queue closed\\n.", "queue closed\n", None),
    ("49", "future_exception.cpp", "accept", "Return a worker exception through a promise/future and verify get rethrows it. Also test a successful result and join the worker. Print: future verified\\n.", "future verified\n", None),
    ("50", "atomic_counter.cpp", "accept", "Increment an atomic counter from two joined threads using relaxed fetch_add. Assert the total after joins. Explain why relaxed ordering suffices for this counter but not publication of unrelated data. Print: atomic verified\\n.", "atomic verified\n", None),
    ("51", "publication.cpp", "accept", "Publish an initialized payload using a release store and acquire load, with deterministic gates. Assert the payload only after observing publication. Draw the happens-before chain in the review. Do not run a data-race variant. Print: published\\n.", "published\n", None),
    ("52", "semaphore.cpp", "accept", "Use counting_semaphore<2> to cap two worker leases with RAII release. Test exception unwinding releases a lease and shutdown joins all workers. Print: permits returned\\n.", "permits returned\n", None),
    ("57", "expression_lifetime.cpp", "accept", "Build a tiny expression object over live arrays and compare lazy evaluation with eager evaluation. Exercise aliases with a separate destination, count operations, and explain dangling operands. Print: expressions verified\\n.", "expressions verified\n", None),
    ("62", "union_lifetime.cpp", "accept", "Build a tagged union with int and std::string alternatives. Use placement construction, explicit destruction, and an active-member tag. Exercise repeated transitions and cleanup. Never read an inactive member. Print: union verified\\n.", "union verified\n", None),
    ("65", "literal.cpp", "accept", "Define a constexpr unsigned integer user-defined literal for tick counts, test its return type and bounds using static_assert. Compare raw and cooked literal forms in the review. Print: literal verified\\n.", "literal verified\n", None),
    ("59a", "random_access.cpp", "accept", "Create a temporary binary file containing fixed-size chunk records, seek directly to a selected record, and read exactly one complete record. Check first and last valid records, an out-of-range index, checked offset multiplication, and a truncated file. Remove the temporary file with RAII cleanup. Print: random access verified\\n.", "random access verified\n", None),
    ("63", "cpp98_iterators.cpp", "accept", "Compile in C++98 mode. Traverse a vector of packet lengths with an explicit const_iterator loop, accumulate a total, and verify empty and non-empty input. Use only C++98 syntax and library facilities; do not require a modern compiler's default language mode. Print: c++98 verified\\n.", "c++98 verified\n", None),
    ("63", "cpp11_move_ownership.cpp", "accept", "Compile in C++11 mode. Compare an owning raw-pointer wrapper with a unique_ptr-based owner: disable copying where ownership is unique, implement or default a noexcept move, transfer ownership, and prove the moved-from object can be safely destroyed. Count resource acquisition and release exactly once. Print: move ownership verified\\n.", "move ownership verified\n", None),
    ("63", "cpp14_generic_lambda.cpp", "accept", "Compile in C++14 mode. Use a generic lambda with an auto&& parameter, remove_reference for an integral-type assertion, and std::forward when passing to lvalue/rvalue overloads. Test signed negative, zero, positive, unsigned input, and lvalue versus rvalue dispatch. Explain which syntax was not available in C++11. Print: generic lambda verified\\n.", "generic lambda verified\n", None),
    ("63", "cpp17_structured_bindings.cpp", "accept", "Compile in C++17 mode. Return a pair representing a protocol result and consumed-byte count, decompose it with a structured binding, and assert both values. Also decompose a small aggregate by reference and show that changing the binding changes the original. Print: structured bindings verified\\n.", "structured bindings verified\n", None),
    ("63", "dynamic_exception_spec.cpp", "reject", "Compile under C++17. Declare a function using a dynamic exception specification such as throw(int); the declaration must be rejected as ill-formed in this standard mode. Do not reject auto_ptr, whose library availability can vary. Diagnostic must refer to the exception specification.", None, "exception|throw|dynamic"),
]

# Standard modes are part of these investigations' evidence: they must not
# silently inherit the compiler's default mode.
STANDARD_OVERRIDES = {
    "63.cpp98_iterators": "c++98",
    "63.cpp11_move_ownership": "c++11",
    "63.cpp14_generic_lambda": "c++14",
    "63.cpp17_structured_bindings": "c++17",
    "63.dynamic_exception_spec": "c++17",
}


def main():
    checks = {}
    for stage, filename, expect, task, output, diagnostic in TASKS:
        target = ROOT / "learner/investigations" / stage / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text("// BLOCKSMITH_TODO: implement this required investigation.\n"
                              "// " + task.replace("\n", "\n// ") + "\n"
                              "// Remove the marker after implementing the task.\n"
                              "int main() { return 0; }\n")
        case = {"name": f"{stage}.{target.stem}", "file": filename,
                "expect": expect, "standard": "c++20", "task": task}
        case["standard"] = STANDARD_OVERRIDES.get(case["name"], case["standard"])
        if output is not None:
            case["stdout"] = output
        if diagnostic:
            case["diagnostic_regex"] = diagnostic
        checks.setdefault(stage, []).append(case)
    # The source list order is intentional: the runner treats the primary
    # translation unit as the executable driver and archives/links the rest.
    def add_case(stage, name, source, extra, mode, standard, task, stdout=None,
                 c_standard=None):
        case = {"name": name, "file": source, "expect": "accept", "standard": standard,
                "task": task, "additional_sources": extra, "link_mode": mode}
        if c_standard:
            case["c_standard"] = c_standard
        if stdout is not None:
            case["stdout"] = stdout
        checks.setdefault(stage, []).append(case)
        directory = ROOT / "learner/investigations" / stage
        directory.mkdir(parents=True, exist_ok=True)
        for filename in [source, *extra]:
            target = directory / filename
            if not target.exists():
                stub = ("// BLOCKSMITH_TODO: implement this required investigation.\n// " + task + "\n")
                if filename == source:
                    stub += "int main() { return 0; }\n"
                target.write_text(stub)

    lib_header = ROOT / "learner/investigations/59a/codec.h"
    if not lib_header.exists():
        lib_header.write_text("#ifndef BLOCKSMITH_STAGE59A_CODEC_H\n#define BLOCKSMITH_STAGE59A_CODEC_H\n"
                              "#include <cstdint>\n#include <string>\n"
                              "bool read_record_at(const std::string& path, std::uint64_t count, "
                              "std::uint64_t index, std::uint64_t record_size, std::string& out);\n"
                              "#endif\n")
    library_task = ("Provide a codec header and implementation, then link the C++ driver to a "
                    "static/shared library as specified by this case. The driver must exercise "
                    "first/last indexed reads, out-of-range access, overflow, exact reads, and "
                    "truncation. Print: library link verified\\n.")
    for mode in ("static", "shared"):
        add_case("59a", "59a." + mode + "_library", "library_main.cpp", ["codec.cpp"], mode,
                 "c++20", library_task, "library link verified\n")

    abi_dir = ROOT / "learner/investigations/64"
    abi_dir.mkdir(parents=True, exist_ok=True)
    abi_header = abi_dir / "codec.h"
    if not abi_header.exists():
        abi_header.write_text("#ifndef BLOCKSMITH_INVESTIGATION_CODEC_H\n"
                              "#define BLOCKSMITH_INVESTIGATION_CODEC_H\n"
                              "#include <stdint.h>\n#ifdef __cplusplus\nextern \"C\" {\n#endif\n"
                              "typedef struct PacketSlice { const uint8_t *data; uint32_t size; } PacketSlice;\n"
                              "int validate_slice(const PacketSlice *slice);\n"
                              "#ifdef __cplusplus\n}\n#endif\n#endif\n")
    abi_task = ("Compile a C11 driver and C++ implementation plus C++ caller against the supplied "
                "C-compatible POD header, then link the implementation as a static/shared library. "
                "Exercise valid, empty, null, and oversized inputs from both languages. Return "
                "integer status and never throw across the C ABI.")
    for mode in ("static", "shared"):
        add_case("64", "64.c_abi_" + mode, "c_driver.c", ["codec.cpp", "cpp_caller.cpp"], mode,
                 "c++20", abi_task, "C ABI linked and verified\n", c_standard="c11")
    for identifier, title, _, flags in FEATURES:
        filename = identifier + ".cpp"
        target = ROOT / "learner/investigations/65a" / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        task = (f"Use C++23 {title} in an isolated server-related micro-experiment. "
                "Include a type, value or behavior assertion exercising the feature. "
                "Explain the C++20 fallback and measured compiler/library support. "
                f"After the assertion succeeds, print: modernized {identifier}\\n. "
                "If the capability probe is unsupported, provide analysis evidence instead.")
        if not target.exists():
            target.write_text("// BLOCKSMITH_TODO: implement this required modernization exercise.\n"
                              "// " + task + "\nint main() { return 0; }\n")
        checks.setdefault("65a", []).append({"name": "65a." + identifier, "file": filename,
            "expect": "accept", "standard": "c++23", "capability_id": "c++23-" + identifier,
            "task": task, "stdout": f"modernized {identifier}\n", "compiler_flags": flags})
    # Authored source-specific cases live separately so regenerating the base
    # curriculum cannot discard investigations added during body review.
    for extra_name in ("additional_compile_checks.json", "design_compile_checks.json"):
        extra_path = ROOT / "course_data" / extra_name
        if extra_path.exists():
            for stage, extra_cases in json.loads(extra_path.read_text()).items():
                for case in extra_cases:
                    if any(old["name"] == case["name"] for old in checks.get(stage, [])):
                        raise ValueError(f"Duplicate compile investigation: {case['name']}")
                    target = ROOT / "learner/investigations" / stage / case["file"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if not target.exists():
                        target.write_text("// BLOCKSMITH_TODO: implement this required investigation.\n"
                                          "// " + case["task"].replace("\n", "\n// ") + "\n"
                                          "int main() { return 0; }\n")
                    checks.setdefault(stage, []).append(case)
    (ROOT / "course_data/compile_checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    print(f"{sum(map(len, checks.values()))} required compile investigations across {len(checks)} stages.")


if __name__ == "__main__":
    main()
