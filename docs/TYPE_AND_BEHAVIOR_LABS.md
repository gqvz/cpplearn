# Type and behavior investigations

These companion exercises are required. Submit code, assertions, compiler receipts and reasoning under each named review ID. Never require a particular result from undefined behavior. LearnCpp remains the primary explanatory reading for overlapping concepts.


## Chapter 131: Type Erasure — stage 38

RIP Tutorial printed pages 764–776; PDF pages 807–819.

### `38.erased_model` — Bridge statically checked target operations to an owning runtime interface.

Type erasure hides the concrete target behind a chosen set of operations; it need not require the target itself to inherit from a public interface. A templated model adapter can implement a virtual internal interface, while callers see an ordinary nontemplate handle. Decide copy/move, const invocation, empty behavior and ownership explicitly. Allocation and indirect dispatch costs depend on that choice; templates and a closed variant remain useful alternatives.

**Required evidence.** Build an owning erased diagnostic formatter accepting two unrelated types with a valid formatting operation. Reject an unsupported type at construction, test virtual cleanup and move/empty behavior, and compare with a templated formatter and a variant visitor. Explain which operation set survived erasure and which type-specific methods became inaccessible.

### `38.erased_regular` — Implement a manual operation table with safe empty, equality, copy and exception states.

A manual vtable holds type-specific function pointers alongside erased storage. The pointer and operation table must always agree. Equality needs a defined cross-type and empty policy; two empty values cannot call a null table. Regular value behavior includes default construction, copying, assignment and equality; ordering and hashing are separate requirements, not universal additions to the regular concept. Small-buffer optimization also needs alignment, object lifetime and distinct destroy-versus-deallocate actions.

**Required evidence.** Build a tiny erased regular value with empty state, deep copy, move, equality and optional matching hash/order functions. Test empty==empty, empty/nonempty, same/different types, self-copy/move and injected clone failure. Repair the source null-vtable equality/assignment paths and missing default constructor. Add an aligned-buffer design sketch with correct move/destroy actions; measure allocations before attempting an optimization.

### `38.erased_move_task` — Erase move-only jobs while matching actual invocation and target-access contracts.

A C++20 worker queue can own move-only callables through an erased job handle. std::function requires a copyable target; C++23 std::move_only_function offers a standard alternative in the modernization lab. A mutable lambda cannot be invoked through a const target unless the interface deliberately supports that contract. An empty call needs a specified policy. result_of was removed in C++20; invoke_result/invocability facilities describe current calls. Returning a model pointer is not returning a pointer to its stored callable.

**Required evidence.** Implement a move-only erased job holding a unique_ptr capture and a packaged_task; test success, exception propagation through future, target_type and valid/invalid target<T> queries. Support the stated mutable-call policy, reject incompatible signatures, and never dereference an empty implementation. Repair the source target_impl return type and result_of use. Compare heap storage with an alignment-qualified optional small-buffer design.

### `38.erased_view` — Erase contiguous container identity without erasing lifetime obligations.

A span-like view can keep only element pointer and count, forgetting the originating vector/array type. It borrows; copying the view does not preserve the source allocation. Accepting a temporary owner or initializer_list can leave a dangling view immediately after the full expression. Empty views should not invent invalid pointer arithmetic, and front/back require nonempty storage. const on the view object does not automatically make its elements const.

**Required evidence.** Use std::span in packet consumers for live array/vector owners, test empty and sliced views, and assert mutable versus const-element types. Reject an API construction from a temporary owning vector when the result would escape. Analyze the PDF initializer_list dangling case and replace it with an owned buffer or scoped immediate consumption. Document invalidation after vector reallocation.

### `38.erased_any_methods` — Keep erased data and its method table consistent through type changes and failure.

An any-backed object can pair stored copyable data with a table of operation adapters. Changing the payload type must also change its table, and a throwing replacement must leave a coherent state. Exposing the underlying any for independent mutation can break that invariant. Empty, moved-from and const operation states need explicit handling. A returned bound closure borrowing self must not outlive self.

**Required evidence.** Implement two named erased diagnostic operations over an any payload, with const-read and mutable-update rules. Exercise changing payload type, copying/moving, empty access, rejected unsupported operations and replacement failure. Prevent arbitrary payload mutation from leaving an old vtable, and test closure lifetime only while the owner lives. Compare this open operation set with an ordinary virtual interface.

**Source qualification.** Regularity does not inherently require hash/order. Manual table example dereferences a null table for two empty values and lacks required default construction. Move-only task target_impl returns a model pointer instead of target; result_of removed C++20. Borrowed view accepting initializer_list/temporary owners can dangle. Any and method table must change coherently.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 132: Type Inference — stage 04

RIP Tutorial printed pages 777–778; PDF pages 820–821.

### `04.auto_deduction` — Deduce top-level values, references and pointer constness accurately.

auto deduction follows its declaration pattern and initializer. Plain auto normally drops top-level const/reference and copies; auto& preserves a reference pattern. const auto applied to an int* makes an int* const, not a const int*. int plus unsigned int ordinarily uses unsigned arithmetic under the usual conversions. Explicit const/reference syntax states an interface property; auto is not limited by the standard to long declarations.

**Required evidence.** Assert types for int/unsigned literals, pointer values, const auto pointer, const auto& scalar and a copied const reference. Verify int+unsigned result type and an intentional negative-value comparison boundary. Repair the source missing semicolon and vector type used without a constructed value; explain a naming/readability policy without turning a style preference into a language rule.

### `04.auto_lambda_loops` — Retain closure types and avoid accidental loop-element copies.

A lambda expression creates a closure object of its own class type. Only suitable captureless lambdas convert to a function pointer; auto does not make the variable a pointer. map elements are pair<const Key,T>, so auto range declarations preserve key constness even when they copy the pair. An index initialized with zero deduces int; auto does not deduce from a later comparison with size().

**Required evidence.** Compare auto closure type with an explicit converted function pointer using traits; test a captured closure and a generic lambda. Traverse a map by value, const value and const reference with type assertions and counted copies. Use a suitable size/index type for a bounded loop; reject accidental signed/unsigned assumptions. Explain return deduction differences when a lambda has incompatible return paths.

**Source qualification.** const auto from int* is int* const. int+unsigned int normally yields unsigned int. auto lambda is a closure class, not a function pointer. map elements have const keys; the PDF drops that qualifier in its type comments.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 133: Type Keywords — stage 13

RIP Tutorial printed pages 779–782; PDF pages 822–825.

### `13.type_class_struct` — Distinguish class-key defaults, elaborated names and template syntax.

class and struct both declare class types; their default member and base access differ. An elaborated type specifier can identify a class hidden by another name or introduce an incomplete declaration. A type template parameter may use class or typename, not struct. C++17 also permits typename in the template-template parameter position that the source says must use class. An incomplete class can appear in references/pointers, but by-value storage needs its complete layout.

**Required evidence.** Create equivalent class/struct packet records with explicit access, then compare default inheritance access. Use forward declarations to break a header dependency and a separate rejected incomplete by-value member. Demonstrate an elaborated class name hidden by a function. Compile class/typename template parameters and a C++17 typename template-template parameter, correcting the source spelling and erroneous min body.

### `13.type_enum_union` — Declare scoped/opaque enums and incomplete unions under their distinct rules.

enum class and enum struct declare scoped enumerations with no implicit integer conversion. An opaque unscoped enum declaration needs an explicit underlying type; scoped declarations can default to int. Redeclarations must agree on scopedness and underlying type. union is a class-key for overlapping alternatives; a forward-declared union permits pointers, not access to an unknown layout. Storage overlap does not license reading an inactive member.

**Required evidence.** Declare a protocol-state scoped enum and an opaque fixed-underlying enum across two files; reject inconsistent redeclarations. Compare unscoped qualified/unqualified enumerator access and scoped integer conversion. Declare an incomplete union dependency and implement a valid tagged active-member transition in the stage62 lab. Repair the PDF Format/F::TEXT name mismatch.

**Source qualification.** C++17 permits typename in a template-template parameter declaration. class and typename both declare type template parameters. PDF min references wrong names; Format/F naming mismatch. Unions retain active-member lifetime rules.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 134: Type Traits — stage 42

RIP Tutorial printed pages 783–787; PDF pages 826–830.

### `42.trait_interface` — Use trait values, conversions and transformed types in their correct standard modes.

A boolean trait commonly derives from integral_constant, exposing value, value_type and type, plus a conversion and C++14 call operator. Transformation traits expose a type rather than a boolean answer. _t aliases and _v helpers arrived at different standard times. is_same compares actual type identity through aliases, not spelling or equal size. int32_t is a conditional alias whose underlying type need not be int.

**Required evidence.** Assert integral_constant value/type/conversion and call-operator forms in C++11/14/17 modes as applicable. Use add_pointer, remove_cvref and underlying_type with valid inputs. Compare aliases, distinct structs and equal-size types using is_same; record int32_t relationship as toolchain evidence only. Use static_assert for a body requirement and requires/enable_if for candidate selection.

### `42.trait_categories` — Classify fundamental and qualified types without mistaking storage specifiers for types.

is_integral, is_floating_point, is_enum, is_pointer and is_class answer different type questions. A scoped enum is still an enum; a union is not is_class even though it is a class type in broader language terminology. Top-level const/volatile differs from pointee qualification. signedness traits include floating types in is_signed, and char signedness is implementation-defined. static is a storage specifier and cannot appear as a type argument.

**Required evidence.** Build a type matrix including bool, plain/signed/unsigned char, integral/floating, scoped enum, struct, union, pointers and cv-qualified forms. Assert the portable trait results and record plain-char signedness separately. Repair `is_volatile<static volatile int>` and the contradictory signed/unsigned examples. Compare unsigned right-shift division with checked arithmetic without claiming speed before measurement.

**Source qualification.** static is not a type qualifier usable in a trait argument. The unsigned examples invoke is_signed and contradict earlier results; float is_signed is true. Fixed-width aliases need not equal int. Traits do not justify unmeasured optimization.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 135: Typedef and type aliases — stage 40a

RIP Tutorial printed pages 788–790; PDF pages 831–833.

### `40a.aliases_identity` — Name existing types without creating domain separation.

typedef and using introduce aliases, so overloads cannot distinguish an alias from its underlying type. Each declarator in a typedef declaration has its own pointer/array/function shape. An alias of a complete array retains extent when used as that type; a reference-to-array function result must refer to a live array. Domain-specific distinction such as player ID versus chunk ID needs a wrapper type, not merely an alias.

**Required evidence.** Write aliases for numeric IDs, a packet byte array, function pointer, member-function pointer and reference to a fixed array. Assert type identities and distinguish every declarator in a multi-alias declaration. Invoke the pointer/member-pointer safely and return a reference to a live owned array. Repair the source missing star in its member-pointer typedef; compare wrappers for incompatible ID domains.

### `40a.aliases_templates` — Express reusable alias templates with dependent types and translation-unit visibility.

A using alias puts the name before the type expression, which can simplify complex declarators. Alias templates parameterize that expression; typedef itself cannot be templated. An alias template is not a new independently specialized class. Its dependent expression must be well-formed at use and definitions must be visible where required.

**Required evidence.** Implement an immutable ByteView<T> alias and a generic ownership-container alias, use both across two translation units through a header, and assert the deduced underlying types. Add a rejected dependent alias with an unavailable member type, then replace a would-be alias specialization with a class-template helper. Explain how this relates to CTAD and stage40a interfaces.

**Source qualification.** Alias names do not create new types. PDF simplified pointer-to-member typedef omits *. Alias templates cannot be directly specialized like class templates.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.


## Chapter 136: Undefined Behavior — stage 61

RIP Tutorial printed pages 791–805; PDF pages 834–848.

### `61.ub_taxonomy` — Separate undefined behavior, ill-formed programs and documented extensions.

Undefined behavior supplies no required result. A diagnostic-required ill-formed program, an ill-formed no-diagnostic-required program and an unspecified choice are different categories. A passing sanitizer run only covers what its checks observed on that workload; it does not prove a program has no UB. A compiler extension must be documented with its mode and implementation, and cannot silently become a portable language rule.

**Required evidence.** Classify six original packet-parser examples with standard clause, triggering precondition and repair. Run sanitizers only on repaired valid workloads. Compare warning, compile rejection, IFNDR and runtime sanitizer evidence, and state exactly what each observation establishes.

### `61.ub_null` — Reject null dereference while preserving valid empty representations.

A null pointer represents no object. Testing it before access is valid, but dereferencing it for ordinary object access is not. An empty span or optional can express absence without inventing an object. Pointer provenance and lifetime still matter after a non-null check.

**Required evidence.** Design a nullable lookup and test null/non-null branches without dereferencing null. Compare optional result and a required reference API; identify the boundary where a valid object must be established.

### `61.ub_return` — Prevent falling off an ordinary non-void function.

Flowing off the end of an ordinary value-returning function is UB even if the caller ignores its result. main has its specified zero-result exception. A function that always throws or loops has no end-reaching execution; return-statement presence alone is not the rule.

**Required evidence.** Repair a decoder with a missing failure return; test every path and compile with return warnings as errors. Classify main, an always-throwing function and an ordinary missing-return function separately.

### `61.ub_literal` — Preserve string-literal constness and use owned mutable storage.

A string literal is an array whose elements cannot be modified. Modern C++ rejects conversion directly to mutable char*. Casting away const can form a pointer but does not permit modifying the literal. A string or mutable character array provides a distinct writable object.

**Required evidence.** Submit a rejected modern literal-to-char* conversion, then modify an owned string and a properly sized array. Analyze a const_cast write without running it; include embedded-zero and termination boundaries.

### `61.ub_bounds` — Maintain range preconditions and one-past-end access rules.

One-past-end can delimit a range; it is not an element to read or write. Standard containers are not all raw arrays: checked access and associative lookup have their own contracts. An index equal to size violates unchecked array/subscript preconditions.

**Required evidence.** Test a checked chunk-cell accessor at first/last index, size and negative input. Draw valid begin/end and one-past pointer positions; compare at exception with rejected/unchecked access analysis.

### `61.ub_division` — Check integer division and remainder exceptional inputs.

Integer division by zero is undefined, as is signed division whose quotient cannot be represented, such as minimum divided by -1. The remainder form shares that representability condition. Floating division and overflow depend on the implementation floating model and flags; do not transplant an integer rule or assume portable infinity output.

**Required evidence.** Implement checked signed divide/remainder; test zero divisor, minimum/-1, ordinary negatives and exact divisibility. Record numeric_limits and compiler floating flags for a separate finite-value lab, and state the documented IEC behavior if used.

### `61.ub_signed_overflow` — Prove arithmetic bounds before evaluating a signed result.

Signed addition/multiplication overflow is UB. Unsigned arithmetic is modulo its value width, but promotions can turn apparently unsigned small operands into signed int operations. Wrapping packet lengths is usually a validation bug even where the arithmetic is defined.

**Required evidence.** Implement checked length addition/multiplication using pre-operation bounds. Test minimum, maximum, zero and overflow rejection; compare a deliberately bounded unsigned modulo example and its promoted types.

### `61.ub_indeterminate` — Initialize values rather than treating uninitialized reads as random inputs.

For this C++20 course, reading an indeterminate ordinary int through lvalue-to-rvalue conversion is UB. Limited unsigned-char/std::byte propagation exceptions are not permission to compute or print arbitrary uninitialized data. Static zero initialization and local default initialization differ. Later C++ changes require separate version qualification.

**Required evidence.** Repair uninitialized configuration fields and test default/value/list/member initialization. Analyze the byte-propagation exceptions with clauses and no assumed garbage value. Compare initialized automatic and static variables.

### `61.ub_odr` — Treat inconsistent definitions as an ODR violation with the correct diagnostic category.

Multiple permitted definitions across translation units require more than matching apparent layout: token and name-lookup rules apply. Non-identical class definitions across translation units can be ill-formed with no diagnostic required. A successful linker or sanitizer does not establish ODR correctness.

**Required evidence.** Compare two deliberately inconsistent class definitions on paper and repair them with one guarded header. Compile/link the repaired two-file case and document an IFNDR classification for the inconsistent case without requiring its compiler to reject it.

### `61.ub_allocators` — Match acquisition and release families and preserve allocator provenance.

new/delete, new[]/delete[] and C allocation/release APIs have distinct matching rules. free also accepts null and pointers from supported related allocation functions such as calloc/realloc, so the PDF malloc-only description is incomplete. A shared raw pointer must not be independently adopted into two owning control blocks.

**Required evidence.** Trace scalar, array and C allocation owners with matching counted cleanup, including null releases. Use unique owners with custom deleters and compare a shared copy with independent adoption in analysis. Never execute mismatched release or double deletion.

### `61.ub_type_access` — Separate cast formation from type-accessible object access.

A reinterpret_cast does not itself guarantee that a dereference names a live object of an accessible type. C++20 permits object representation access through char, unsigned char or std::byte, with qualifications for other corresponding/base cases. Alignment and lifetime must also hold. Signed char is not a substitute for every permitted representation type in C++.

**Required evidence.** Decode an integer from explicit bytes and compare with a valid bit_cast between equal-size trivially copyable value types. Inspect object representation through bytes, then analyze an invalid float/int reference pun and invalid member call without executing them.

### `61.ub_float_overflow` — Qualify floating arithmetic with the implementation model.

Floating range behavior cannot be inferred from integer overflow rules or a single observed run. The C++ expression rules and implementation IEC 60559 contract, evaluation format and fast-math flags matter. The server rejects nonfinite movement inputs before arithmetic and conversion.

**Required evidence.** Record compiler flags and numeric_limits properties, test finite boundary classification without forcing a prescribed overflow result, and cite the documented implementation behavior for infinities/traps if investigated. Exercise production finite-coordinate rejection with malformed movement checks.

### `61.ub_pure_dispatch` — Avoid pure virtual dispatch during incomplete construction/destruction.

Virtual calls during construction/destruction use the active constructor/destructor class final overrider rather than a not-yet-created or already-destroyed derived part. A virtual call to a pure function in that phase is UB; a qualified call to an available base definition is a different operation.

**Required evidence.** Run a valid nonpure lifecycle trace, then analyze a pure-call variant without executing it. Move the overridable initialization hook to an explicit operation after full construction and test that derived members are available.

### `61.ub_base_delete` — Delete polymorphic objects through a valid destruction interface.

Ordinary delete through a base pointer to a derived object requires the applicable virtual-destruction contract; equal layout or an empty derived class does not cure the violation. C++20 destroying-delete rules are a separate advanced exception and should not be assumed for an ordinary hierarchy.

**Required evidence.** Count cleanup through unique_ptr<Base> with a virtual destructor, compare a protected nonvirtual mixin interface, and classify the empty-derived invalid delete in analysis. State whether any destroying-delete overload is present.

### `61.ub_dangling` — Return owned values or scoped borrows instead of references to ended locals.

A local object ends when its lifetime ends; returning its reference does not extend that lifetime. Lifetime extension has specific expression/context rules and does not propagate automatically through arbitrary reference returns. A non-null address can still dangle.

**Required evidence.** Repair a local-buffer result with return-by-value, an explicit owner object and an immediate-consumption view. Draw each lifetime and test the valid designs; keep the dangling version in analysis.

### `61.ub_reserved_namespace` — Use only explicitly permitted standard-library customization points.

Adding arbitrary names to std or reserved namespaces is forbidden unless specifically permitted. Some class-template specializations involving program-defined types are allowed under stated requirements, while restrictions differ for functions and other templates. A legal hash specialization must be consistent with equality.

**Required evidence.** Implement a conforming hash for a program-defined coordinate type using the allowed class-template customization, test equal-key hash consistency, and place an unrelated helper in blocksmith instead of std. Cite the precise C++20 exception rather than claiming all user-type specializations are permitted.

### `61.ub_float_conversion` — Validate numeric range and finiteness before converting floats to integers.

Floating-to-integer conversion discards the fractional part and requires the truncated value to fit the destination. NaN/infinite/out-of-range values must be rejected before conversion. Integer-to-float and narrowing-float conversions have their own representability and implementation-choice rules; a common rounding observation is not universal exactness.

**Required evidence.** Build a checked movement-to-block-coordinate conversion with finite and range checks before cast. Test negative fractions, destination edges and invalid large/nonfinite inputs. Compare representable/inexact integer-to-float cases with explicit implementation qualification.

### `61.ub_downcast` — Require the actual derived object before a static downcast.

A static base-to-derived downcast is not a runtime type check. Its valid-object/type relationship must already hold; dynamic_cast can expose failure under its requirements. A non-null base pointer alone is insufficient.

**Required evidence.** Compare checked pointer and reference downcasts on two block subtypes, then explain the proof needed for one valid static downcast. Analyze a base-only object downcast without using it.

### `61.ub_function_pointer` — Preserve call-compatible function pointer types.

A function pointer cast can form a different type without making invocation safe. The C++20 criterion is call compatibility, which includes relevant permitted function pointer conversions such as dropping noexcept, rather than literal spelling identity in every case. A C ABI declaration must agree on parameter and result types.

**Required evidence.** Invoke matching callbacks and a valid noexcept-to-potentially-throwing pointer conversion; reject or analyze a void/int signature mismatch without calling it. Compare C and C++ callback typedefs in the ABI lab.

### `61.ub_const_write` — Distinguish const view from an originally const object.

Casting away a const view of an originally mutable object can permit modification if its remaining constraints hold. Modifying an object originally const is UB, including through a mutable pointer captured during its construction; mutable members have their own exception.

**Required evidence.** Test a const view of a mutable coordinate and a mutable cache member in a const object. Analyze the constructor-leaked pointer to an originally const object and repair it with an ownership/const API boundary.

### `61.ub_member_access` — Apply a member pointer only to an object that contains its member.

A member pointer is more than a byte offset. Conversions can produce a pointer usable only when the actual object includes the denoted member. The declaration type alone may not guarantee that member exists on every object accepted by an interface.

**Required evidence.** Access a real base/derived data member through a valid member pointer, then classify the same converted member pointer applied to a base-only object. Design a constrained metadata accessor that checks the correct block type.

### `61.ub_member_conversion` — Respect inheritance relationships in member-pointer conversions.

A derived-to-base member-pointer cast has member-origin and hierarchy conditions distinct from ordinary object-pointer conversion. Ambiguous or virtual-base cases and nonexistent denoted members must be considered. A cast expression is not evidence that using the resulting member pointer is valid.

**Required evidence.** Draw a three-level public hierarchy and identify the declaring class of each member before converting its pointer. Compile the permitted cases, separately capture diagnostics for ill-formed hierarchy cases, and analyze invalid-object application without executing it.

### `61.ub_pointer_arithmetic` — Keep pointer arithmetic inside one array object with representable differences.

Pointer arithmetic is constrained to the same array and one-past boundary; pointer subtraction also requires a representable ptrdiff_t result. A pointer to a base subobject does not become an iterator over an array of derived objects. C++20 has specified null-pointer arithmetic cases that must be distinguished from dereferencing null.

**Required evidence.** Test first/last/one-past positions and differences in one live byte array. Compare two-array subtraction and base-subobject stepping in analysis only. Use span/range indexes for packet traversal and verify checked lengths before advancing.

### `61.ub_shift_count` — Validate the shift count after integer promotion.

A built-in shift count must be nonnegative and smaller than the bit width of the promoted left operand. A small integer operand often promotes to int. Other signed-shift semantics changed across standards; use unsigned storage for protocol bit assembly and explicit version tests.

**Required evidence.** Implement bounded bit insertion with unsigned fixed-width operands; test zero/last-valid counts and reject negative/width counts before shifting. Assert the promoted type of a char operand and compare C++14/C++20 rules in analysis.

### `61.ub_noreturn` — Use noreturn only when every path cannot return normally.

A noreturn function may throw or terminate but must not return to its caller. It is a behavioral contract, not a request for an implicit return value. Conditional error paths that can fall through do not satisfy it.

**Required evidence.** Design an always-throwing fatal configuration helper, catch its exception at the command boundary, and test the error path. Analyze a conditional fallthrough variant and fix either its control flow or attribute.

### `61.ub_double_destroy` — End a lifetime once and transfer cleanup responsibility explicitly.

Explicitly calling a destructor on an automatic object can leave a later automatic destruction of an ended lifetime unless a valid replacement is established under the lifetime rules. unique_ptr with its default deleter must not own a stack object. Independent shared_ptr adoption can also destroy twice.

**Required evidence.** Count construction/destruction in a valid tagged-union transition, unique move and shared copy. Analyze explicit automatic destruction and stack adoption. If reconstructing in storage, state the exact lifetime/tag/invariant before any later cleanup.

### `61.ub_template_recursion` — Classify unbounded template instantiation as translation failure/limits rather than a predicted runtime UB effect.

An endlessly growing by-value template member can require unbounded instantiations during translation. Implementations have resource/instantiation-depth limits. This is not an executed runtime operation whose output should be tested as UB. A pointer to the same incomplete specialization need not force the same recursive layout.

**Required evidence.** Compile a bounded recursive trait with a base case and a self-referential pointer node. Capture an instantiation-depth diagnostic for a bounded time/resource-controlled rejected experiment, then repair the recursive by-value member. Explain its translation category and why no runtime crash/output is required.

**Source qualification.** ODR examples are IFNDR rather than a universal runtime-UB classification; template recursion concerns translation/implementation limits. C++20 permits std::byte representation access and call-compatible function-pointer conversions. Not all containers use raw arrays. Floating model and conversion rules need qualification; no undefined example has a required observed result.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 138: Unit Testing in C++ — stage 06

RIP Tutorial printed pages 808–809; PDF pages 851–852.

### `06.framework_compare` — Compare assertions, fixture isolation and failure reporting in Google Test and Catch.

A test needs a claim about behavior; running a program or printing text alone is not an assertion. Google Test separates test registration from a main that initializes/runs the suite; link either your main or its provided main, avoiding duplicate entry points. Current Catch2 v3 is split into headers and compiled targets, unlike the historical header-only version shown in the PDF. TDD and BDD names express test organization, not stronger correctness. Pin packages during setup, then run offline.

**Required evidence.** Implement the comparison labs in docs/FRAMEWORK_LAB.md: express identical codec boundary tests in pinned Google Test and Catch2, include a known faulty codec mutant and prove each reports failure. Compare fatal/nonfatal assertions, fixture setup, section isolation, CTest discovery and CLI exit status. Investigate branch coverage that still lacks a boundary assertion; report unavailable optional frameworks as unsupported with required analysis.

**Source qualification.** Catch2 v3 is not the old header-only distribution; use the frozen version/target. The source vector CTAD/count example is incomplete. Both frameworks require meaningful assertions and correct main/link configuration.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.


## Chapter 141: User-Defined Literals — stage 65

RIP Tutorial printed pages 818–821; PDF pages 861–864.

### `65.literal_units` — Define cooked numeric literals with domain types and checked bounds.

An integer cooked literal receives unsigned long long; a floating cooked literal receives long double. A suffix does not by itself prevent mixing domains, so returning a TickCount or BlockDistance wrapper can be clearer than a bare number. User literal names normally use an underscore suffix to avoid reserved standard names. Literal parsing and representable-result checks remain necessary.

**Required evidence.** Define a constexpr tick-count literal and floating block-distance literal, assert their result types, test zero/maximum supported values and reject excessive values. Compare integer and floating forms and explain why a unit wrapper prevents accidental seconds-versus-ticks arithmetic. Do not assume long double size/precision matches one machine.

### `65.literal_standard` — Use duration, string and complex literals with their exact types and namespaces.

C++14 standard literal namespaces provide chrono durations, owning strings and imaginary complex values. Import them in a narrow scope so the identical s suffix remains clear from its literal form and intended use. A string literal operator receives length and can preserve embedded zeroes; construction from a C-string stops at its terminator. Duration conversions may truncate or require explicit casts. Wide/UTF string types express code-unit types, not automatic transcoding; deprecated codecvt conversion examples need version qualification.

**Required evidence.** Assert types and values for an integer and floating chrono duration, convert a measured time with explicit duration_cast, and compare an embedded-zero string with its C-string construction. Exercise u16/u32/wide strings without printing through an incompatible byte stream and document the conversion boundary. Use complex literals in an isolated terrain-wave lab with tolerances, comparing i/if/il types; identify codecvt historical status.

### `65.literal_raw` — Parse raw numeric literal characters with a finite width and valid digit policy.

A numeric literal operator template can receive a character pack and validate digits before evaluation. Native 0b binary syntax and digit separators arrived in C++14; a custom raw binary suffix has an independent grammar. Building a value with shifts requires a width bound, a valid digit check and a base case. Compile-time validation does not justify arbitrary-depth instantiation or invalid shifts.

**Required evidence.** Implement a bounded raw binary suffix, test one/multiple digits, zero and the maximum accepted width, and submit rejected invalid-digit and excessive-width compilations. Compare its accepted spelling with native binary literals and separators. Prefer a checked iterative constexpr parser if it gives clearer diagnostics than recursive templates.

**Source qualification.** Literal conversion does not establish portable representation/precision or Unicode transcoding. Bound custom binary width before shifting. codecvt/wstring_convert examples are historical/deprecated material.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 142: Using declaration — stage 41

RIP Tutorial printed pages 822–823; PDF pages 865–866.

### `41.using_names` — Distinguish name introduction, namespace lookup directives and type aliases.

A using declaration introduces selected declarations into a scope. A using namespace directive changes unqualified lookup across a namespace, while using Alias=Type declares an alias; these are different grammar and interface choices. A narrow declaration such as using std::swap can expose a standard fallback while ADL finds a type-specific overload. Avoid a namespace directive in a public header because it affects callers' lookup.

**Required evidence.** Refactor a header using a broad namespace directive into qualified names and local selected declarations. Contrast a type alias with a function-name declaration, then call an ADL swap using a std fallback. Test a name collision and explain which candidates lookup admits.

### `41.using_base_members` — Restore hidden base overloads without changing virtual override rules.

A derived declaration with a matching name can hide all base overloads during name lookup even if parameter lists differ. using Base::operation can bring those overloads back for overload resolution. It does not make a mismatched signature override a virtual function and does not bypass inaccessible private declarations. Inheriting constructors selects base construction paths; derived members still need valid initialization and inherited constructor access follows the relevant rules.

**Required evidence.** Build BaseCodec::encode(int) and a derived string overload, separately demonstrate hidden-name rejection, then restore with using and assert overload selection. Inherit a base constructor and verify derived default member initialization; compare explicit forwarding and reject an unavailable derived member construction. Use override to expose a mismatched virtual signature rather than relying on using to repair it.

**Source qualification.** Using base names restores lookup candidates; it does not alter override signatures or erase access/derived-initialization requirements.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 87: Random number generation — stage 22

The server needs reproducible generation by world seed and chunk coordinates, with independent feature streams so request order does not decide which random draws a chunk receives. A C++ random engine is stateful and deterministic after seeding; a distribution maps engine outputs into a range, and its exact mapping is not required to match across standard-library implementations. `std::random_device` is implementation-dependent and is not a portable cryptographic guarantee. Record the generator/version policy with the world seed, or persist realized blocks when old terrain must survive generator changes.

**Required evidence.** Complete manifest investigations `22.lc8_13.01`–`.03`, `22.lc8_14.01`–`.03`, `22.lc8_15.01`–`.03`, and `rip087.s001`–`.005`. Show explicit engine/distribution bounds, replayable injected streams, independent per-chunk or per-feature seeding, engine ownership under concurrency, seed metadata, the effects of hidden global state, convenience-wrapper policy, and the decision between regeneration and persisted terrain. Use a fixed seed and order-shuffled chunk requests; compare generated results on the same toolchain, and state when a cross-library result is not guaranteed.

**Source qualification.** Do not use `% bound` as an unbiased replacement for an integer distribution. Do not claim all `mt19937` distribution outputs match across libraries or that `random_device` is secure. The stage's small mixer lab specifies unsigned wrap for its own arithmetic but is not the server's terrain algorithm or a cryptographic hash.

## Chapter 143: Using std::unordered_map — stage 21

RIP Tutorial printed pages 824–825; PDF pages 867–868.

### `21.unordered_registry` — Design hash/equality, lookup and rehash policies without relying on iteration order.

unordered_map stores unique keys according to equality and a compatible hash: equal keys must hash equally. Lookup is average constant time with linear worst case; it is not universally faster than map. operator[] inserts and value-initializes on a miss, while find/contains can inspect without insertion. Rehash can invalidate iterators even though references/pointers to retained elements follow their own rules. Iteration is not a sorted order or a stable save-format ordering.

**Required evidence.** Build a coordinate-key chunk index with a hash/equality pair, test collisions and equal-key consistency, and compare find/contains with inserting operator[]. Exercise reserve/rehash under a stated load factor and reacquire iterators after invalidation. Serialize a sorted snapshot rather than unordered iteration order. Measure seeded map/unordered_map queries before choosing based on speed; include an intentionally collision-heavy hash to expose the worst-case tradeoff.

**Source qualification.** O(1) lookup is average, with linear worst case; unconditional faster-than-map claims are not justified. Iteration order is not guaranteed sorted or stable; rehash invalidates iterators.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 144: Value and Reference Semantics — stage 15

RIP Tutorial printed pages 826–829; PDF pages 869–872.

### `15.value_deep_move` — Separate independent value copies from shared referents and explicit move contracts.

Value behavior means changes to one copy do not change another's observable value. A pointer itself is copied by value while both copies can refer to one object; that does not imply owning responsibility. A deep-copy owner duplicates pointees, while a move can transfer storage under a documented moved-from state. Swapping in move assignment leaves the source holding the destination's former storage, which need not be empty or about to die. unique_ptr default copying is deleted; composing it does not provide automatic deep copy.

**Required evidence.** Implement an owning coordinate-array value with initialized elements, deep copy, move, self-assignment and copy from its valid empty moved-from state. Assert independent mutation and balanced cleanup; inject copy failure. Compare a move-only unique_ptr composition and a Rule-of-Zero vector composition. Repair the PDF missing assignment return, invalid defaulted destructor body and deleted-copy claim. Trace pointer reseating versus pointee mutation and repair its wrong final output without running leaked ownership examples.

**Source qualification.** Move assignment source need not be empty or destroyed soon. Both shown move assignments omit return *this. Defaulted unique_ptr composition copying is deleted, not deep copying; its destructor line is malformed. Pointers reseated to16 then incremented5 yield21 in the valid model, not9.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 145: Value Categories — stage 44

RIP Tutorial printed pages 830–833; PDF pages 873–876.

### `44.categories_tree` — Classify expression categories separately from type, names and lifetime.

Every expression has a value category: lvalue, xvalue or prvalue. glvalue groups lvalue/xvalue; rvalue groups xvalue/prvalue. Identity does not require a named variable: a dereference or member access can identify an object. A named rvalue-reference variable expression is an lvalue. Function expressions, constness and special deduction contexts show why a simplistic can-move slogan is not a complete rule. C++17 prvalues can initialize result objects directly with temporary materialization when needed.

**Required evidence.** Draw the category tree and classify literals, string literals, named T&&, dereference, function results returning T/T&/T&&, and members of temporaries. Verify classifications with decltype((expression)) type assertions and overload selection on live objects. Distinguish a reference to function from object moves and show a const rvalue can select copying.

### `44.categories_move_forward` — Treat move/forward as category casts and require actual operations for ownership transfer.

std::move casts to an xvalue; it does not itself move resources or promise imminent destruction. A move constructor/assignment selected afterward performs that operation if available. forward preserves the intended category after deduction, while a named forwarding-reference parameter is itself an lvalue expression. A moved-from standard string is valid but unspecified, not undefined; use operations whose preconditions remain satisfied, and do not assume it is empty.

**Required evidence.** Instrument lvalue/rvalue/const-rvalue construction and prove that move alone changes no stored data. Forward lvalue and rvalue arguments through a factory and assert selection; compare using a named T&& with moving it again. Reassign a moved-from string and test valid operations without asserting prior contents. Compare a directly initialized prvalue result with an unnecessary std::move that can inhibit elision.

**Source qualification.** Expression identity does not require a variable name. xvalue does not guarantee destruction soon. std::move does not itself move. Moved-from std::string has valid unspecified state, not undefined contents; account for C++17 prvalue materialization.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 146: Variable Declaration Keywords — stage 07a

RIP Tutorial printed pages 834–836; PDF pages 877–879.

### `07a.declaration_qualifiers` — Apply const/volatile and signedness to the intended type layer.

const-qualified interfaces restrict mutation through that interface, while an originally const object has a stronger write restriction. Pointer constness can affect the pointer, pointee or both. signed/unsigned form certain integer type names; plain char is distinct from signed/unsigned char and its signedness is implementation-defined. A signed char stream extraction generally reads a character, not a multi-digit temperature. volatile concerns observable accesses according to the implementation; it is not atomicity, a thread barrier or a portable device protocol.

**Required evidence.** Assert const pointer/pointee and distinct char types, reject invalid signed keyword combinations, and parse a temperature into an appropriate numeric type before range-checking a byte representation. Convert a char to unsigned char before indexing a byte table. Compare a platform-qualified volatile device-access sketch with atomic inter-thread publication, explaining access width/order and compiler documentation rather than using volatile for shared queues.

### `07a.declaration_decltype` — Preserve declared types or expression-reference categories deliberately.

For an unparenthesized id-expression or member access, decltype reports the declared type. Parenthesized expressions usually follow their category: lvalue gives T&, xvalue T&&, prvalue T. decltype(auto) uses these rules, unlike plain auto deduction. Returning a parenthesized local variable with decltype(auto) can therefore produce a dangling reference; an unevaluated type expression does not make the returned lifetime safe.

**Required evidence.** Assert decltype(x), decltype((x)), decltype(constObject.member), and parenthesized member types. Compare auto and decltype(auto) variable/return deductions and implement a safe forwarding accessor over a live owner. Analyze a return of a parenthesized local as a dangling interface; repair it with an explicit value type.

**Source qualification.** volatile does not synchronize threads or define a portable device access protocol. signed char iostream extraction behaves as character extraction. plain char signedness and device behavior need implementation qualification.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

## Chapter 147: Virtual Member Functions — stage 33

RIP Tutorial printed pages 837–843; PDF pages 880–886.

### `33.virtual_overrides` — Verify override signatures, hiding and final restrictions at translation time.

A virtual member establishes runtime dispatch; a derived override remains virtual without repeating virtual. override requires an actual matching base virtual and catches parameter/cv/ref mistakes. It does not prevent later overrides; final does. A same-name different-signature function can hide base names while being a separately usable member, not silently ignored by the compiler. Only suitable nonstatic nontemplate members are virtual; a member of a class template can still be virtual if it is not itself a member template.

**Required evidence.** Build block tick methods and compare virtual dispatch through a base reference with nonvirtual/static lookup. Submit rejected wrong-parameter, const/ref mismatch, final override, virtual static and virtual member-template cases. Restore a hidden overload with using and prove it remains separate from overriding. Compare final on a function and on a class.

### `33.virtual_lifecycle` — Trace dispatch during construction/destruction without reaching unavailable derived state.

During each constructor/destructor phase, virtual dispatch selects the final overrider for that class phase, excluding more-derived parts not valid in that phase. A valid nonpure call can be traced; a pure virtual call in that phase is undefined and has no required crash or diagnostic. A virtual destructor supports ordinary base ownership. An explicit post-construction hook often expresses extensible initialization more clearly.

**Required evidence.** Record base/derived construction and destruction callbacks using only initialized phase-valid state. Compare explicit post-construction initialization and test a failure before publication of the object. Keep the pure-call variant as analysis and explain why no derived field access is valid from the base constructor.

### `33.virtual_abstract` — Use abstract interfaces with defined pure destructor/shared implementations correctly.

An abstract class cannot be instantiated while a required final overrider remains pure. A pure function may have an out-of-class definition called explicitly with qualification; that definition does not make the class concrete. A pure virtual destructor still needs a definition for derived cleanup. A concrete derived class must actually inherit the interface and supply its required overrides. Private state access and unique_ptr assignment still obey ordinary rules in shared base implementations.

**Required evidence.** Implement an abstract Block interface, two concrete derived types, a defined pure destructor and a qualified shared base helper. Reject direct abstract instantiation and an unrelated class using override. Repair the PDF Concrete example missing inheritance, new-to-unique_ptr assignment and derived access to private base state. Count cleanup and compare interface, type-erased and variant designs under the same behavior tests.

**Source qualification.** override confirms an override; it does not prevent further overrides. A different-signature member is not ignored. PDF Concrete lacks inheritance; shared helper assigns raw new to unique_ptr and accesses private base state. Pure destructor requires a definition.

**Hints.** Conceptual: identify the type, operation set and object lifetime. Structural: split each investigation into valid, boundary and rejected/analyzed cases. Pseudocode: arrange live objects → invoke or form the operation → assert types/state → destroy or transfer ownership → classify invalid variants without executing undefined behavior.

