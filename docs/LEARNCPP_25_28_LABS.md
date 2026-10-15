# LearnCpp 25–28 source labs

These original labs use the complete frozen article-body captures identified by URL and SHA-256 in the source ledger. They translate the source objectives into server-side interface, template, error-boundary, and persistence work.

## Chapter 25: dynamic behavior

A `BlockBehavior&` can refer to either a stone or glass implementation. Its static type determines which nonvirtual declarations are visible; a virtual call selects the final overrider based on the dynamic object. Use `override` to make signature intent compile-time checked. A polymorphic base that owns objects must have a virtual destructor so deletion through the base owner reaches derived cleanup.

Covariant virtual returns apply only to pointers and references to related class types, not value returns. Prefer a nonvirtual owning wrapper around a raw covariant implementation hook when the public API should return `unique_ptr`. A base-by-value parameter slices the derived portion; references or pointers preserve dynamic type. Use `dynamic_cast` for a justified runtime query, handle failure explicitly, and keep RTTI names out of persistent IDs and protocol bytes.

The vtable lesson describes a common implementation model. The C++ language does not require a vtable, a particular object-size increase, or a fixed dispatch cost, so the course tests behavior and records ABI observations as implementation-specific. Virtual-base diamonds share one base subobject initialized by the most-derived constructor; compare that machinery with composition before using it.

## Chapter 26: template specialization

A class template can generalize a bounded codec/container over element type. Definitions must be visible where implicit instantiation needs them unless an explicit-instantiation strategy is deliberately used. A non-type template parameter makes a compile-time value part of the type; the lab records the C++20 accepted domain and does not treat a runtime setting as a type parameter.

For one type-specific operation, compare a normal overload with explicit function-template specialization: overload resolution and specialization are different mechanisms, and function templates do not support partial specialization. Class templates do support full and partial specialization, including a pointer-shaped specialization. Specialization is justified only when it changes a real invariant or representation; otherwise keep the generic implementation.

The quiz is reworked as a typed pair/result type with independent server data types and compile probes for the primary/specialized cases. The examples are not copied from the source.

## Chapter 27: exception boundaries and relocation

The server distinguishes ordinary absence from exceptional failure. A malformed frame becomes a typed parse error with an offset; the connection boundary converts that category to a controlled disconnect. Unexpected failures retain context and reach the top-level worker boundary. `throw;` preserves the active exception; `throw e;` may slice a derived exception.

Stack unwinding destroys automatic owners. Destructors and cleanup paths must not throw. Constructor function-try-blocks are reserved for a boundary that needs to observe member/base initialization failure. `noexcept` is a contract, not a promise inferred from a function name. During container relocation, `move_if_noexcept` helps select a nonthrowing move when available or a copy when necessary to preserve the relevant exception guarantee.

The source's performance discussion is treated as a tradeoff investigation, not a blanket claim that exceptions have a fixed runtime cost. Students document the chosen server policy and measure only with a stated toolchain/workload.

## Chapter 28: streams and files

Formatted iostreams serve human-readable configuration, command text, and diagnostics. Their state flags and manipulators can persist between operations. Binary saves and Minecraft packets use bounded byte APIs with explicit lengths; formatted insertion/extraction is not a serialization format.

Input parsing checks success, EOF, malformed state, trailing tokens, and size limits before mutating world state. File reads validate exact record lengths and version headers before replacing the live world. Random access computes an indexed offset with overflow checks and verifies the exact read; a successful seek alone is not proof that the full record exists.

The Chapter 25 quiz is translated into three server tasks rather than copied: `36a.lc25_shape_stream` exercises abstract virtual output through a base reference; `16.smart_unique` and the abstract-interface exercise support an owning heterogeneous collection; and `35.lc25_slicing` inspects the value-semantics defect. The Chapter 26 quiz uses same-type and mixed-type pair templates plus a two-translation-unit template visibility investigation.
