# LearnCpp chapters 12–17: original server labs

These notes are authored from the frozen full-body cache recorded in `sources/learncpp_body_hashes.json`. Each objective below links to a required stage exercise and review prompt. Read the source lesson at its frozen URL; this document supplies original explanations and server-related investigations, not copied article text or quiz solutions. Hashes and retrieval dates are retained in `course_data/authored/learncpp-12-17.json`.

## Chapter 12

Lvalues, references, pointers, deduction, and optional form the vocabulary for safe borrowing and explicit absence. Preserve owners across views, check pointer state, and state whether a function mutates or merely observes.

### [12.1 — Introduction to compound data types](https://www.learncpp.com/cpp-tutorial/introduction-to-compound-data-types/)

Compound types combine objects, functions, pointers, and references; the declared type constrains what an expression can designate. Required work: Define Coordinate and BlockState records from fundamental fields; explain which members own data and which are scalar.

Required exercise: `14.lc12_1.compound-types`. Required review: `14.lc12_1.compound-types.evidence`.

### [12.2 — Value categories (lvalues and rvalues)](https://www.learncpp.com/cpp-tutorial/value-categories-lvalues-and-rvalues/)

Value categories classify expressions by identity and value production. Distinguish lvalues, xvalues, and prvalues; category affects binding and overload selection. Required work: Classify packet cursor expressions and temporary decode results, then compile probes for lvalue/rvalue reference binding.

Required exercise: `14.lc12_2.value-categories`. Required review: `14.lc12_2.value-categories.evidence`.

### [12.3 — Lvalue references](https://www.learncpp.com/cpp-tutorial/lvalue-references/)

An lvalue reference aliases an existing object and cannot be reseated. Binding rules and referent lifetime determine whether an API is safe. Required work: Write an in-place coordinate normalizer taking two int references; test aliasing, non-reseating assignment, and reject binding to a temporary.

Required exercise: `14.lc12_3.lvalue-references`. Required review: `14.lc12_3.lvalue-references.evidence`. Compile evidence: `14.reference_binding`.

### [12.4 — Lvalue references to const](https://www.learncpp.com/cpp-tutorial/lvalue-references-to-const/)

A reference to const permits read-only access to const and mutable lvalues and can bind to many temporaries. Direct local binding can extend a temporary lifetime; a const reference is not itself a const object. Required work: Test binding to const and mutable lvalues and to a same-type temporary. Compare the const-reference declaration with a const object and with pointer-to-const; inspect the direct local lifetime boundary and never use a dangling alias.

Required exercise: `14a.lc12_4.const-reference-binding`. Required review: `14a.lc12_4.const-reference-binding.evidence`. Compile evidence: `14a.const_view`.

### [12.4 — Lvalue references to const](https://www.learncpp.com/cpp-tutorial/lvalue-references-to-const/)

When a const reference binds to a different type, an implicit conversion can materialize a temporary of the referenced type; the reference observes that temporary, not the original object. Required work: Trace a short-to-int and int-to-double binding, record source and temporary types, and test lifetime only within the direct reference initialization scope.

Required exercise: `14a.lc12_4.converted-temporary-binding`. Required review: `14a.lc12_4.converted-temporary-binding.evidence`.

### [12.5 — Pass by lvalue reference](https://www.learncpp.com/cpp-tutorial/pass-by-lvalue-reference/)

Pass-by-reference avoids copying and permits intentional mutation. Use it only when the function contract is genuinely in/out. Required work: Implement a function that normalizes and reports a player coordinate in place; compare with returning a new value and explain the visible mutation contract.

Required exercise: `14.lc12_5.mutable-reference-parameters`. Required review: `14.lc12_5.mutable-reference-parameters.evidence`.

### [12.6 — Pass by const lvalue reference](https://www.learncpp.com/cpp-tutorial/pass-by-const-lvalue-reference/)

Const-reference parameters avoid copies for larger objects and accept const objects and temporaries. For small scalar types, value parameters are usually simpler. Required work: Design text and scalar packet helpers with appropriate value/const-reference parameters; test that the read-only overload accepts const and temporary arguments.

Required exercise: `14.lc12_6.const-reference-parameters`. Required review: `14.lc12_6.const-reference-parameters.evidence`.

### [12.7 — Introduction to pointers](https://www.learncpp.com/cpp-tutorial/introduction-to-pointers/)

A pointer is an object holding an address; address-of and dereference are operators with distinct meanings from reference declarators. Initialization, null state, type compatibility, and lifetime are explicit obligations. Required work: Build a bounded view over a live byte buffer using pointer plus length; validate dereference only after checking non-null and range, and demonstrate why a saved pointer becomes dangling when its owner dies.

Required exercise: `14.lc12_7.pointer-identity-and-dereference`. Required review: `14.lc12_7.pointer-identity-and-dereference.evidence`.

### [12.7 — Introduction to pointers](https://www.learncpp.com/cpp-tutorial/introduction-to-pointers/)

Copying a pointer copies an address, not the pointed-to object. Reassignment changes the pointer target; dereference changes the referent. Required work: Trace two copied byte pointers through reassignment and mutation, then draw which pointer aliases which live buffer.

Required exercise: `14.lc12_7.pointer-copy-and-aliasing`. Required review: `14.lc12_7.pointer-copy-and-aliasing.evidence`.

### [12.8 — Null pointers](https://www.learncpp.com/cpp-tutorial/null-pointers/)

nullptr is the null pointer literal and represents no object address. Null checks must precede dereference; a null pointer is distinct from an uninitialized pointer. Required work: Add an optional observer pointer to a diagnostic helper; test nullptr and a valid object, and ensure no path dereferences null.

Required exercise: `14.lc12_8.nullptr`. Required review: `14.lc12_8.nullptr.evidence`.

### [12.9 — Pointers and const](https://www.learncpp.com/cpp-tutorial/pointers-and-const/)

Top-level const on a pointer prevents reseating; const on the pointed-to type prevents mutation through that pointer. These qualifiers compose independently. Required work: Create four packet-view declarations covering mutable/const pointee and mutable/const pointer; add accepted and rejected assignments that show each rule.

Required exercise: `14.lc12_9.pointer-constness`. Required review: `14.lc12_9.pointer-constness.evidence`.

### [12.10 — Pass by address](https://www.learncpp.com/cpp-tutorial/pass-by-address/)

Pass-by-address copies a pointer value into a parameter, allowing optional arguments and caller-visible mutation through the pointee. Required work: Implement a bounded output parameter that writes a decoded coordinate only when a non-null destination is supplied; compare its contract with a reference and optional return.

Required exercise: `14.lc12_10.pass-by-address`. Required review: `14.lc12_10.pass-by-address.evidence`.

### [12.11 — Pass by address (part 2)](https://www.learncpp.com/cpp-tutorial/pass-by-address-part-2/)

A pointer parameter can be reseated locally without changing the caller’s pointer unless passed by pointer-to-pointer/reference; output parameters should make ownership and success explicit. Required work: Refactor a parser that returns a view and status; compare pointer out-parameter, reference-to-pointer, and a named result type, rejecting outputs that point into expired storage.

Required exercise: `14.lc12_11.pointer-out-parameters`. Required review: `14.lc12_11.pointer-out-parameters.evidence`.

### [12.12 — Return by reference and return by address](https://www.learncpp.com/cpp-tutorial/return-by-reference-and-return-by-address/)

Returning a reference or pointer avoids a copy only if the referred object outlives the call. Returning a parameter alias is safe only while the caller’s argument remains alive; locals and temporaries are unsafe. Required work: Implement a lookup returning a reference to an element owned by a long-lived chunk and a pointer for an optional element; document invalidation on chunk replacement and reject local returns.

Required exercise: `14.lc12_12.returning-aliases`. Required review: `14.lc12_12.returning-aliases.evidence`.

### [12.12 — Return by reference and return by address](https://www.learncpp.com/cpp-tutorial/return-by-reference-and-return-by-address/)

A returned alias must refer to storage that survives the call; returning a reference to a local or temporary is unsafe, while returning an input reference is safe only while that argument remains alive. Required work: Classify lookup results that refer to a global owner, a parameter, a local, or a temporary. Inspect compiler diagnostics for local-reference returns as warnings where available, but do not treat a warning as required rejection and never execute a dangling result.

Required exercise: `14.lc12_12.return-reference-lifetime`. Required review: `14.lc12_12.return-reference-lifetime.evidence`.

### [12.12 — Return by reference and return by address](https://www.learncpp.com/cpp-tutorial/return-by-reference-and-return-by-address/)

Lifetime extension does not propagate through a function that returns a reference to its const-reference parameter; a caller can therefore receive a dangling reference even if it binds that result to a local const reference. Required work: Analyze direct and indirect temporary binding using lifetime diagrams; ensure the safe example uses a named caller-owned object and never evaluates the dangling case.

Required exercise: `14.lc12_12.reference-lifetime-boundaries`. Required review: `14.lc12_12.reference-lifetime-boundaries.evidence`.

### [12.13 — In and out parameters](https://www.learncpp.com/cpp-tutorial/in-and-out-parameters/)

In/out parameters communicate data flow but can obscure failure and aliasing. Prefer a direct return, named result, or optional when that makes the contract clearer. Required work: Refactor a decoder with input buffer, output position, and error flag into an explicit result type; test unchanged outputs on failure and explain remaining in/out needs.

Required exercise: `14.lc12_13.in-out-contracts`. Required review: `14.lc12_13.in-out-contracts.evidence`.

### [12.14 — Type deduction with pointers, references, and const](https://www.learncpp.com/cpp-tutorial/type-deduction-with-pointers-references-and-const/)

auto deduction removes references and top-level const from the deduced variable type; decltype and explicit declarations follow different rules. Required work: Record static_assert types for auto, auto&, const auto&, and decltype(auto) when binding a borrowed packet field; ensure no accidental copy hides a lifetime bug.

Required exercise: `14a.lc12_14.deduction-cvref`. Required review: `14a.lc12_14.deduction-cvref.evidence`.

### [12.14 — Type deduction with pointers, references, and const](https://www.learncpp.com/cpp-tutorial/type-deduction-with-pointers-references-and-const/)

Pointer deduction preserves pointee constness differently from top-level pointer constness; auto* makes pointer intent visible while const auto applies top-level const. Required work: Use static_assert to distinguish auto, auto*, auto* const, const auto*, and const auto* const from mutable and const pointers; test which operation reseats the pointer and which mutates the pointee.

Required exercise: `14a.lc12_14.pointer-type-deduction`. Required review: `14a.lc12_14.pointer-type-deduction.evidence`.

### [12.15 — std::optional](https://www.learncpp.com/cpp-tutorial/stdoptional/)

optional<T> represents either an engaged T or absence. Check engagement before dereference, distinguish value() throwing from operator* preconditions, and account for eager value_or fallback evaluation. Required work: Return optional<BlockState> from a non-owning block lookup; test hit/miss and use an explicit error result when malformed input must be distinguished from absence.

Required exercise: `17.lc12_15.optional-presence`. Required review: `17.lc12_15.optional-presence.evidence`. Compile evidence: `17.optional_value_or`.

### [12.x — Chapter 12 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-12-summary-and-quiz/)

Classify lvalues/prvalues and trace reference aliasing without confusing assignment with reseating. Required work: Create new expression traces for values, object identity, binding, and assignment; implement a two-value normalizer and test reversed, ordered, and equal inputs.

Required exercise: `14.lc12_x.quiz-category-and-binding`. Required review: `14.lc12_x.quiz-category-and-binding.evidence`.

### [12.x — Chapter 12 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-12-summary-and-quiz/)

Const pointer and pointer-to-const restrict different operations; output reasoning must follow declarator placement. Required work: Produce an accepted/rejected assignment matrix for mutable pointer, pointer-to-const, const pointer, and const pointer-to-const.

Required exercise: `14.lc12_x.quiz-pointer-qualification`. Required review: `14.lc12_x.quiz-pointer-qualification.evidence`.

### [12.x — Chapter 12 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-12-summary-and-quiz/)

An in/out API needs clear mutation and lifetime contracts. Required work: Review a parser API and submit a safe result type plus a dangling-alias counterexample; include which caller state changes on success/failure.

Required exercise: `14a.lc12_x.quiz-in-out-and-lifetime`. Required review: `14a.lc12_x.quiz-in-out-and-lifetime.evidence`.

## Chapter 13

Program-defined enums and records encode domains and invariants. Aggregate initialization, enum conversion, templates, CTAD, and aliases connect those types to protocol models.

### [13.1 — Introduction to program-defined (user-defined) types](https://www.learncpp.com/cpp-tutorial/introduction-to-program-defined-user-defined-types/)

Program-defined types model concepts with named invariants; enum and class types are distinct from built-in aliases. Required work: Define a BlockState domain type and a PlayerPosition record; list which invalid states each representation can prevent.

Required exercise: `13.lc13_1.program-defined-types`. Required review: `13.lc13_1.program-defined-types.evidence`.

### [13.2 — Unscoped enumerations](https://www.learncpp.com/cpp-tutorial/unscoped-enumerations/)

Unscoped enumerations provide named values but expose enumerators to an enclosing scope and allow integral conversions under specified rules. Required work: Replace numeric block-edit command values with an enum; handle every enumerator in a switch and avoid name collisions across namespaces.

Required exercise: `13.lc13_2.unscoped-enums`. Required review: `13.lc13_2.unscoped-enums.evidence`.

### [13.2 — Unscoped enumerations](https://www.learncpp.com/cpp-tutorial/unscoped-enumerations/)

Enumerators can represent options/bit flags, but bitwise combination requires deliberate underlying-type and mask semantics. Required work: Design a permission mask for read/write/inspect actions, test one-bit and combined values, and document whether unknown bits are accepted.

Required exercise: `13.lc13_2.enum-flags`. Required review: `13.lc13_2.enum-flags.evidence`.

### [13.2 — Unscoped enumerations](https://www.learncpp.com/cpp-tutorial/unscoped-enumerations/)

Unscoped enumerators appear in an enclosing scope and can collide; namespace/type scoping and naming conventions control collisions. Required work: Create two command enums with overlapping names, show a collision in the unscoped form, then separate the names into namespaces and use qualified references.

Required exercise: `13.lc13_2.enumerator-scope`. Required review: `13.lc13_2.enumerator-scope.evidence`.

### [13.3 — Unscoped enumerator integral conversions](https://www.learncpp.com/cpp-tutorial/unscoped-enumerator-integral-conversions/)

Enum-to-integer conversions and integer-to-enum conversions have different guarantees; an integer cast does not validate that a value names an enumerator. Required work: Decode an untrusted packet integer into a command enum using an explicit whitelist; reject holes and out-of-range values before casting.

Required exercise: `13.lc13_3.enum-integral-conversions`. Required review: `13.lc13_3.enum-integral-conversions.evidence`.

### [13.4 — Converting an enumeration to and from a string](https://www.learncpp.com/cpp-tutorial/converting-an-enumeration-to-and-from-a-string/)

Enum text conversion should be explicit and exhaustive; parsing unknown text must return a failure rather than invent a valid enumerator. Required work: Implement block-name formatting and parsing with a table or switch; test every supported value, case policy, and unknown input.

Required exercise: `13.lc13_4.enum-text-mapping`. Required review: `13.lc13_4.enum-text-mapping.evidence`.

### [13.5 — Introduction to overloading the I/O operators](https://www.learncpp.com/cpp-tutorial/introduction-to-overloading-the-i-o-operators/)

Stream insertion/extraction overloads should compose with streams and report parse state. They are for textual interfaces, not binary packet serialization. Required work: Add diagnostic output for Coordinate and strict extraction that leaves the object unchanged on malformed input; confirm wire encoding remains explicit bytes.

Required exercise: `13.lc13_5.io-operator-overload`. Required review: `13.lc13_5.io-operator-overload.evidence`.

### [13.6 — Scoped enumerations (enum classes)](https://www.learncpp.com/cpp-tutorial/scoped-enumerations-enum-classes/)

enum class scopes its enumerators and avoids implicit integer conversion. Choose a fixed underlying type only when the representation is part of a contract. Required work: Represent protocol state transitions with scoped enums; require explicit conversion at the wire boundary and test invalid numeric states.

Required exercise: `13.lc13_6.scoped-enums`. Required review: `13.lc13_6.scoped-enums.evidence`.

### [13.7 — Introduction to structs, members, and member selection](https://www.learncpp.com/cpp-tutorial/introduction-to-structs-members-and-member-selection/)

A struct groups related fields; dot selects a member on an object and arrow selects through a pointer. Public aggregate fields suit simple data carriers. Required work: Define ChunkPos and PacketHeader value records; test field access through object/reference/pointer and keep validation at the construction boundary.

Required exercise: `13.lc13_7.struct-members`. Required review: `13.lc13_7.struct-members.evidence`.

### [13.8 — Struct aggregate initialization](https://www.learncpp.com/cpp-tutorial/struct-aggregate-initialization/)

Aggregate initialization follows member order and initializes omitted members from their defaults/value initialization. C++20 designated initializers must follow declaration order. Required work: Initialize a chunk-job record with positional and designated forms; compile a wrong-order example as rejected and test omitted defaults.

Required exercise: `13.lc13_8.aggregate-initialization`. Required review: `13.lc13_8.aggregate-initialization.evidence`.

### [13.8 — Struct aggregate initialization](https://www.learncpp.com/cpp-tutorial/struct-aggregate-initialization/)

C++20 designated initialization names aggregate members but follows declaration order and does not provide arbitrary partial reordering. Required work: Initialize a WorldConfig with designated fields in declaration order; compile a reordered case as rejected and verify omitted members receive their specified defaults.

Required exercise: `13.lc13_8.designated-init-order`. Required review: `13.lc13_8.designated-init-order.evidence`.

### [13.9 — Default member initialization](https://www.learncpp.com/cpp-tutorial/default-member-initialization/)

Default member initializers establish defaults for constructors that omit a member; an explicit constructor initializer takes precedence. Required work: Give PlayerConfig a safe default view distance and spawn position; test default, aggregate, and constructor overrides without uninitialized fields.

Required exercise: `13.lc13_9.default-member-init`. Required review: `13.lc13_9.default-member-init.evidence`.

### [13.10 — Passing and returning structs](https://www.learncpp.com/cpp-tutorial/passing-and-returning-structs/)

Small value records are often best passed and returned by value; larger/owning data may use const reference or move. Returning a local by value enables elision. Required work: Design a ParseResult struct and pass/return it by value; compare with an out parameter and measure copies only as evidence, not as a reason to add unsafe aliases.

Required exercise: `13.lc13_10.pass-return-structs`. Required review: `13.lc13_10.pass-return-structs.evidence`.

### [13.11 — Struct miscellany](https://www.learncpp.com/cpp-tutorial/struct-miscellany/)

Object size can include padding, and member layout is not a portable serialization format. Avoid assuming sizeof equals the sum of member sizes. Required work: Inspect sizeof and alignof for a packet-header struct, then serialize each field explicitly in protocol order; explain why memcpy of the struct is not a wire codec.

Required exercise: `13.lc13_11.struct-layout-and-miscellany`. Required review: `13.lc13_11.struct-layout-and-miscellany.evidence`.

### [13.12 — Member selection with pointers and references](https://www.learncpp.com/cpp-tutorial/member-selection-with-pointers-and-references/)

Dot, arrow, and dereference/member-selection compose according to whether access begins with an object, reference, or pointer. Required work: Write equivalent field reads through a Chunk reference and pointer; guard nullable pointers and avoid confusing pointer-to-member with an ordinary pointer.

Required exercise: `13.lc13_12.member-selection`. Required review: `13.lc13_12.member-selection.evidence`.

### [13.13 — Class templates](https://www.learncpp.com/cpp-tutorial/class-templates/)

Class templates parameterize a family of types; definitions and member definitions must be available at instantiation unless explicitly instantiated. Required work: Implement a bounded byte buffer template with value type and capacity; test two capacities, compile an invalid capacity, and inspect where its definition must live.

Required exercise: `40a.lc13_13.class-templates`. Required review: `40a.lc13_13.class-templates.evidence`.

### [13.13 — Class templates](https://www.learncpp.com/cpp-tutorial/class-templates/)

Implicit class-template instantiation generally needs the definition visible; explicit instantiation can centralize code generation with correct declarations. Required work: Move a bounded codec template definition between header and source units; demonstrate a missing-definition link/instantiation failure, then use one explicit instantiation and extern declaration.

Required exercise: `40a.lc13_13.class-template-visibility`. Required review: `40a.lc13_13.class-template-visibility.evidence`.

### [13.14 — Class template argument deduction (CTAD) and deduction guides](https://www.learncpp.com/cpp-tutorial/class-template-argument-deduction-ctad-and-deduction-guides/)

CTAD deduces class template arguments from constructors; deduction guides resolve cases where constructor arguments do not directly expose the intended type. Required work: Construct a PacketBuffer from iterator pairs and add a deduction guide that selects the value type; assert the deduced type and include one deliberately ambiguous case.

Required exercise: `40a.lc13_14.ctad-guides`. Required review: `40a.lc13_14.ctad-guides.evidence`. Compile evidence: `40a.deduction`.

### [13.15 — Alias templates](https://www.learncpp.com/cpp-tutorial/alias-templates/)

Alias templates parameterize a type alias without creating a distinct type. They can simplify nested template spellings but do not add runtime behavior. Required work: Define ByteSpan<T> and CodecResult<T> aliases for reusable interfaces; static_assert the aliases match their intended underlying types.

Required exercise: `40a.lc13_15.alias-templates`. Required review: `40a.lc13_15.alias-templates.evidence`.

### [13.x — Chapter 13 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-13-summary-and-quiz/)

An enum plus aggregate record models a finite kind and per-instance state. Required work: Create a server entity record with a scoped kind, owned name, and health/state fields; format two distinct values and test exhaustive kind text.

Required exercise: `13.lc13_x.quiz-monster-record`. Required review: `13.lc13_x.quiz-monster-record.evidence`.

### [13.x — Chapter 13 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-13-summary-and-quiz/)

Parameter passing depends on size, ownership, and mutation, not one universal rule. Required work: Classify scalar, string, enum, and large record parameters as value, const reference, mutable reference, or view, and justify each with one API example.

Required exercise: `20a.lc13_x.quiz-parameter-policy`. Required review: `20a.lc13_x.quiz-parameter-policy.evidence`.

### [13.x — Chapter 13 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-13-summary-and-quiz/)

An enum count and fixed array/vector can encode inventory slots, but count and values must stay synchronized. Required work: Build enum-indexed creative inventory counts and assert initialization, total, and label mapping.

Required exercise: `20a.lc13_x.quiz-inventory-array`. Required review: `20a.lc13_x.quiz-inventory-array.evidence`.

### [13.y — Using a language reference](https://www.learncpp.com/cpp-tutorial/using-a-language-reference/)

A language reference is most effective when a question is converted into standard vocabulary and a narrow clause search. Required work: Look up a rule about erase invalidation or aggregate initialization; record search phrase, cited section, language version, and paraphrase, then explain how you checked it applies.

Required exercise: `65b.lc13_y.reference-search-workflow`. Required review: `65b.lc13_y.reference-search-workflow.evidence`.

## Chapter 14

Classes organize state around valid construction and operations. Encapsulation is useful when it protects an invariant; value records can remain simple aggregates. Lifetime extension and copy elision need exact language rules.

### [14.1 — Introduction to object-oriented programming](https://www.learncpp.com/cpp-tutorial/introduction-to-object-oriented-programming/)

Object-oriented design combines state with operations that preserve invariants; not every data type benefits from hiding simple value fields. Required work: Separate immutable Coordinate data from a stateful PlayerSession service; identify the invariant and who owns its enforcement.

Required exercise: `13.lc14_1.oop-objects-and-invariants`. Required review: `13.lc14_1.oop-objects-and-invariants.evidence`.

### [14.2 — Introduction to classes](https://www.learncpp.com/cpp-tutorial/introduction-to-classes/)

A class defines a type; class defaults to private access while struct defaults to public. Access control is a compile-time interface boundary, not a security boundary. Required work: Define a Session class with private protocol state and public transitions; compile one valid client and one rejected private-field access.

Required exercise: `13.lc14_2.class-definition-and-access`. Required review: `13.lc14_2.class-definition-and-access.evidence`.

### [14.3 — Member functions](https://www.learncpp.com/cpp-tutorial/member-functions/)

Member functions operate on an implicit object; definitions can be inside or outside the class, with in-class definitions implicitly inline. Required work: Implement PlayerSession::move and a const query; move the definition to a source file and verify the public interface stays minimal.

Required exercise: `13.lc14_3.member-functions`. Required review: `13.lc14_3.member-functions.evidence`.

### [14.3 — Member functions](https://www.learncpp.com/cpp-tutorial/member-functions/)

The implicit object parameter determines which member overload is callable; const members can be invoked on const objects and should not mutate observable state. Required work: Add const query and non-const update members to a PlayerSession; compile calls on const/non-const values and report which overload is selected.

Required exercise: `13.lc14_3.member-const-and-implicit-object`. Required review: `13.lc14_3.member-const-and-implicit-object.evidence`.

### [14.4 — Const class objects and const member functions](https://www.learncpp.com/cpp-tutorial/const-class-objects-and-const-member-functions/)

Const objects can call const member functions. A const member function treats the object as const through its implicit object parameter; mutable is a narrow logical-const tool, not synchronization. Required work: Make a const chunk snapshot query callable through const Chunk; reject mutation and document any synchronized mutable cache separately.

Required exercise: `13.lc14_4.const-member-functions`. Required review: `13.lc14_4.const-member-functions.evidence`.

### [14.5 — Public and private members and access specifiers](https://www.learncpp.com/cpp-tutorial/public-and-private-members-and-access-specifiers/)

Public members form the callable interface; private implementation allows invariants to be maintained. Access does not prevent memory corruption or replace validation. Required work: Hide session position and allow updates only through a range-checked movement operation; test that direct invalid state construction is unavailable.

Required exercise: `13.lc14_5.access-specifiers`. Required review: `13.lc14_5.access-specifiers.evidence`.

### [14.6 — Access functions](https://www.learncpp.com/cpp-tutorial/access-functions/)

Accessors should expose the smallest useful interface and preserve constness. A getter need not exist for every field. Required work: Provide a const name view and controlled rename operation; test that callers cannot mutate the stored name through the getter.

Required exercise: `13.lc14_6.access-functions`. Required review: `13.lc14_6.access-functions.evidence`.

### [14.7 — Member functions returning references to data members](https://www.learncpp.com/cpp-tutorial/member-functions-returning-references-to-data-members/)

Returning a reference to a member avoids a copy but ties the result lifetime and invalidation to its owning object. Required work: Expose a borrowed view of a live packet buffer only while the owner remains stable; forbid rvalue access or return an owning copy at the boundary.

Required exercise: `14a.lc14_7.member-reference-return`. Required review: `14a.lc14_7.member-reference-return.evidence`.

### [14.8 — The benefits of data hiding (encapsulation)](https://www.learncpp.com/cpp-tutorial/the-benefits-of-data-hiding-encapsulation/)

Data hiding centralizes invariant checks; interfaces should make invalid states harder to express. Non-member operations can improve symmetry and reduce coupling when they do not need private access. Required work: Refactor a Player record whose name and display name must agree; enforce consistency in one operation and compare a free formatter with a member method.

Required exercise: `13.lc14_8.encapsulation-invariants`. Required review: `13.lc14_8.encapsulation-invariants.evidence`.

### [14.8 — The benefits of data hiding (encapsulation)](https://www.learncpp.com/cpp-tutorial/the-benefits-of-data-hiding-encapsulation/)

Encapsulation should enforce invariants while non-member operations can reduce coupling and support symmetry when private access is unnecessary. Required work: Separate a coordinate formatter from the Coordinate class; keep range validation in one mutator and test that the invariant survives every public operation.

Required exercise: `13.lc14_8.encapsulation-and-free-functions`. Required review: `13.lc14_8.encapsulation-and-free-functions.evidence`.

### [14.9 — Introduction to constructors](https://www.learncpp.com/cpp-tutorial/introduction-to-constructors/)

Constructors establish a valid initial state. A user-declared constructor changes aggregate status and can suppress implicit default construction. Required work: Create a valid PlayerSession only when its ID and spawn are supplied; test default construction availability deliberately.

Required exercise: `13.lc14_9.constructors`. Required review: `13.lc14_9.constructors.evidence`.

### [14.10 — Constructor member initializer lists](https://www.learncpp.com/cpp-tutorial/constructor-member-initializer-lists/)

Members initialize in declaration order, regardless of initializer-list spelling. Initializer lists directly initialize members and avoid assignment after construction. Required work: Initialize a ChunkView pointer and length safely; reorder declarations or initializers to remove an order bug and test a reference member.

Required exercise: `13.lc14_10.member-initializer-order`. Required review: `13.lc14_10.member-initializer-order.evidence`. Compile evidence: `06a.initialization`.

### [14.10 — Constructor member initializer lists](https://www.learncpp.com/cpp-tutorial/constructor-member-initializer-lists/)

Members initialize in declaration order, not the written initializer-list order; direct initialization avoids a second assignment. Required work: Create two members where one depends on the other; trigger a warning with reversed initializer spelling, repair declaration/order dependence, and test a reference member.

Required exercise: `13.lc14_10.constructor-order`. Required review: `13.lc14_10.constructor-order.evidence`. Compile evidence: `06a.initialization`.

### [14.11 — Default constructors and default arguments](https://www.learncpp.com/cpp-tutorial/default-constructors-and-default-arguments/)

A default constructor can be implicit, explicitly defaulted, or unavailable; default arguments do not turn every constructor into a default constructor in all contexts. Required work: Test default construction for Config and Session with compile-time traits; add defaults only where they represent a valid server state.

Required exercise: `13.lc14_11.default-constructors`. Required review: `13.lc14_11.default-constructors.evidence`.

### [14.12 — Delegating constructors](https://www.learncpp.com/cpp-tutorial/delegating-constructors/)

A delegating constructor forwards initialization to another constructor of the same class, centralizing invariant setup. Required work: Provide a convenience Session constructor delegating to the validated full constructor; assert validation and initialization happen once.

Required exercise: `13.lc14_12.delegating-constructors`. Required review: `13.lc14_12.delegating-constructors.evidence`.

### [14.13 — Temporary class objects](https://www.learncpp.com/cpp-tutorial/temporary-class-objects/)

Temporary objects usually expire at the end of the full expression; lifetime extension applies only in defined binding contexts and does not make returned local references safe. Required work: Build a PacketView from a temporary buffer and identify the end-of-full-expression hazard; fix it with an owning object or bounded use.

Required exercise: `14.lc14_13.temporaries-lifetime`. Required review: `14.lc14_13.temporaries-lifetime.evidence`.

### [14.13 — Temporary class objects](https://www.learncpp.com/cpp-tutorial/temporary-class-objects/)

Binding a temporary to a local const reference can extend its lifetime to the reference scope, but forwarding/returning that alias does not extend it again. Required work: Compare a local const-reference binding with a function returning that reference; mark exact destruction points and replace the unsafe return with an owning value.

Required exercise: `14.lc14_13.temporary-binding`. Required review: `14.lc14_13.temporary-binding.evidence`.

### [14.14 — Introduction to the copy constructor](https://www.learncpp.com/cpp-tutorial/introduction-to-the-copy-constructor/)

A copy constructor initializes a new object from an existing object; memberwise copying is safe only when member semantics match ownership semantics. Required work: Copy a value-like BlockState and independently copy a resource-owning buffer; assert alias independence or prohibit copying for unique ownership.

Required exercise: `15a.lc14_14.copy-constructor`. Required review: `15a.lc14_14.copy-constructor.evidence`.

### [14.14 — Introduction to the copy constructor](https://www.learncpp.com/cpp-tutorial/introduction-to-the-copy-constructor/)

Memberwise copy is correct for value members but can duplicate raw owning pointers and cause double deletion or aliasing. Required work: Implement independent deep-copy behavior for a small owned byte buffer or explicitly delete copying; test independent mutation and exactly-once cleanup.

Required exercise: `15a.lc14_14.copy-ownership`. Required review: `15a.lc14_14.copy-ownership.evidence`.

### [14.15 — Class initialization and copy elision](https://www.learncpp.com/cpp-tutorial/class-initialization-and-copy-elision/)

C++17 guarantees elision in specified prvalue initialization cases; NRVO for named locals remains permitted rather than universally mandatory. Required work: Instrument copy and move constructors for returned ChunkSnapshot values; distinguish guaranteed prvalue elision from optional NRVO without asserting a specific optional count.

Required exercise: `15a.lc14_15.copy-elision`. Required review: `15a.lc14_15.copy-elision.evidence`. Compile evidence: `15a.relocation`.

### [14.15 — Class initialization and copy elision](https://www.learncpp.com/cpp-tutorial/class-initialization-and-copy-elision/)

C++17 mandatory prvalue elision is distinct from optional named return value optimization; compiler flags can affect observation but do not change the language guarantee. Required work: Use a noncopyable return type to test a guaranteed prvalue case and a named-local case; describe what is guaranteed without asserting optional NRVO.

Required exercise: `15a.lc14_15.elision-guarantees`. Required review: `15a.lc14_15.elision-guarantees.evidence`.

### [14.16 — Converting constructors and the explicit keyword](https://www.learncpp.com/cpp-tutorial/converting-constructors-and-the-explicit-keyword/)

Converting constructors can create implicit conversions; explicit prevents unintended copy-initialization while allowing direct construction. Required work: Wrap a protocol integer as ValidatedBlockId with an explicit constructor; reject accidental conversion from unvalidated integers.

Required exercise: `36a.lc14_16.explicit-construction`. Required review: `36a.lc14_16.explicit-construction.evidence`. Compile evidence: `36a.explicit_conversion`.

### [14.16 — Converting constructors and the explicit keyword](https://www.learncpp.com/cpp-tutorial/converting-constructors-and-the-explicit-keyword/)

explicit constructors block unintended implicit conversions while remaining usable in direct initialization and direct-list initialization. Required work: Test copy-initialization, direct-initialization, and list-initialization of a validated protocol ID; link compile success/failure to the intended conversion boundary.

Required exercise: `36a.lc14_16.explicit-init-contexts`. Required review: `36a.lc14_16.explicit-init-contexts.evidence`. Compile evidence: `36a.explicit_conversion`.

### [14.17 — Constexpr aggregates and classes](https://www.learncpp.com/cpp-tutorial/constexpr-aggregates-and-classes/)

Literal/constexpr class rules allow compile-time value objects when constructors and operations meet constant-evaluation requirements. Required work: Create a constexpr ChunkBounds value and static_assert coordinate containment; keep runtime socket/world state out of constant evaluation.

Required exercise: `39.lc14_17.constexpr-classes`. Required review: `39.lc14_17.constexpr-classes.evidence`. Compile evidence: `39.constant_context`.

### [14.x — Chapter 14 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-14-summary-and-quiz/)

Class design should maintain invariants and use constructors/explicit conversions to prevent invalid states. Required work: Model a validated fraction-like or coordinate type; test construction boundaries and keep parsing/formatting contracts separate.

Required exercise: `13.lc14_x.quiz-class-invariant`. Required review: `13.lc14_x.quiz-class-invariant.evidence`.

### [14.x — Chapter 14 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-14-summary-and-quiz/)

Free and member operator choices affect symmetry and conversion behavior. Required work: Choose member/non-member placements for equality, arithmetic, and output; compile const-left and implicit-conversion cases and justify access needs.

Required exercise: `36a.lc14_x.quiz-operator-interface`. Required review: `36a.lc14_x.quiz-operator-interface.evidence`.

## Chapter 15

Class interfaces span member lookup, translation units, nested types, cleanup, templates, static state, friendship, and ref-qualified borrowing. Keep resource ownership automatic and access narrow.

### [15.1 — The hidden “this” pointer and member function chaining](https://www.learncpp.com/cpp-tutorial/the-hidden-this-pointer-and-member-function-chaining/)

this denotes the current object; member chaining depends on the return type and reference category. Required work: Implement a builder for a PacketHeader that returns PacketHeader& for lvalues; test the resulting chain and avoid returning a reference to a temporary.

Required exercise: `13.lc15_1.this-and-chaining`. Required review: `13.lc15_1.this-and-chaining.evidence`.

### [15.2 — Classes and header files](https://www.learncpp.com/cpp-tutorial/classes-and-header-files/)

Class declarations belong in headers while non-inline definitions usually belong in one source file. Include guards/pragma once prevent repeated inclusion; ODR violations can arise from duplicate definitions. Required work: Split Coordinate declaration and definitions across translation units; build two users and inspect a duplicate-definition failure when a non-inline body is placed in the header.

Required exercise: `02.lc15_2.class-headers-and-odr`. Required review: `02.lc15_2.class-headers-and-odr.evidence`.

### [15.2 — Classes and header files](https://www.learncpp.com/cpp-tutorial/classes-and-header-files/)

A declaration header can be included in multiple translation units; non-inline function definitions should not be emitted redundantly in every translation unit. Required work: Build a class interface in one header and implementation in one source file; verify two clients link, then explain the duplicate symbol from a non-inline header definition.

Required exercise: `02.lc15_2.header-odr`. Required review: `02.lc15_2.header-odr.evidence`.

### [15.3 — Nested types (member types)](https://www.learncpp.com/cpp-tutorial/nested-types-member-types/)

Nested types keep helper types near the abstraction that owns their meaning; access rules still apply. Required work: Place a LocalPos type inside Chunk and use it through the public name; keep representation helpers private where clients do not need them.

Required exercise: `13.lc15_3.nested-types`. Required review: `13.lc15_3.nested-types.evidence`.

### [15.4 — Introduction to destructors](https://www.learncpp.com/cpp-tutorial/introduction-to-destructors/)

Destructors release owned resources and run during scope exit/unwinding. RAII ties cleanup to object lifetime; destructors should not let exceptions escape. Required work: Implement a mock socket owner with one close event on normal and exceptional exits; verify moved-from ownership is empty.

Required exercise: `15a.lc15_4.destructors`. Required review: `15a.lc15_4.destructors.evidence`.

### [15.4 — Introduction to destructors](https://www.learncpp.com/cpp-tutorial/introduction-to-destructors/)

Automatic objects are destroyed during normal scope exit and stack unwinding; RAII cleanup should not throw. Required work: Use an instrumented buffer owner in an exception path; assert cleanup exactly once and show why an explicit cleanup call plus destructor is unsafe.

Required exercise: `15a.lc15_4.destructor-unwinding`. Required review: `15a.lc15_4.destructor-unwinding.evidence`.

### [15.5 — Class templates with member functions](https://www.learncpp.com/cpp-tutorial/class-templates-with-member-functions/)

Class-template member definitions depend on the enclosing template parameters and normally remain visible for instantiation. Required work: Implement a templated bounded queue member in a header and test two element types from another translation unit.

Required exercise: `40a.lc15_5.template-member-functions`. Required review: `40a.lc15_5.template-member-functions.evidence`.

### [15.6 — Static member variables](https://www.learncpp.com/cpp-tutorial/static-member-variables/)

A static data member belongs to the class rather than each object. C++17 inline variables permit an in-class definition; earlier standards require one out-of-class definition when odr-used. Required work: Track a class-wide live-session counter with RAII and test creation/destruction across translation units; distinguish a static member from a global singleton.

Required exercise: `13.lc15_6.static-members`. Required review: `13.lc15_6.static-members.evidence`.

### [15.7 — Static member functions](https://www.learncpp.com/cpp-tutorial/static-member-functions/)

A static member function has no this object and can access only static members directly. Required work: Move pure session-ID validation to a static utility only if it needs class scope; compare with a namespace function and keep instance-dependent operations non-static.

Required exercise: `13.lc15_7.static-member-functions`. Required review: `13.lc15_7.static-member-functions.evidence`.

### [15.8 — Friend non-member functions](https://www.learncpp.com/cpp-tutorial/friend-non-member-functions/)

A friend non-member can access private state but remains a non-member; use friendship narrowly, often for symmetric operators. Required work: Implement stream formatting or equality for Coordinate as a non-member; justify any friend declaration and test it does not widen unrelated access.

Required exercise: `36a.lc15_8.friend-nonmember`. Required review: `36a.lc15_8.friend-nonmember.evidence`.

### [15.9 — Friend classes and friend member functions](https://www.learncpp.com/cpp-tutorial/friend-classes-and-friend-member-functions/)

Friendship grants access but is not inherited, transitive, or reciprocal. A friend class/member can tightly couple implementations and should be limited to a necessary boundary. Required work: Review Session/World access: replace broad friendship with a narrow public operation or one named friend helper, then test unrelated classes cannot inspect private state.

Required exercise: `13.lc15_9.friend-scope`. Required review: `13.lc15_9.friend-scope.evidence`.

### [15.9 — Friend classes and friend member functions](https://www.learncpp.com/cpp-tutorial/friend-classes-and-friend-member-functions/)

Friendship is granted by the class, is not transitive or inherited, and may require careful declaration order for member friends. Required work: Give one narrow inspection function friend access, then demonstrate that its sibling class and derived class cannot use that privilege.

Required exercise: `13.lc15_9.friend-access-boundary`. Required review: `13.lc15_9.friend-access-boundary.evidence`.

### [15.10 — Ref qualifiers](https://www.learncpp.com/cpp-tutorial/ref-qualifiers/)

Ref-qualified members select overloads based on the object’s value category; they can prevent borrowing from a temporary. Required work: Provide a packet bytes() & overload returning a borrowed view and an && overload returning an owning buffer; compile lvalue and rvalue calls.

Required exercise: `36a.lc15_10.ref-qualifiers`. Required review: `36a.lc15_10.ref-qualifiers.evidence`.

### [15.x — Chapter 15 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-15-summary-and-quiz/)

The class quiz combines member APIs, private state, nested types, friendship, and ref-qualified access. Required work: Design a Point3D/Vector3D world value interface with narrow friendship and value-return operations; test boundary access through a separately compiled client.

Required exercise: `13.lc15_x.quiz-class-composition`. Required review: `13.lc15_x.quiz-class-composition.evidence`.

## Chapter 16

Vectors and loops provide dynamic collections. Choose constructor forms deliberately, validate signed lengths before conversion, preserve iterator validity, and treat vector<bool> as a special proxy container.

### [16.1 — Introduction to containers and arrays](https://www.learncpp.com/cpp-tutorial/introduction-to-containers-and-arrays/)

Containers hold collections; fixed arrays encode extent in the type while vector manages dynamic storage and size. Required work: Choose vector for a variable player set and fixed array for a protocol-sized palette; justify storage and lifetime assumptions.

Required exercise: `20a.lc16_1.container-array-models`. Required review: `20a.lc16_1.container-array-models.evidence`.

### [16.2 — Introduction to std::vector and list constructors](https://www.learncpp.com/cpp-tutorial/introduction-to-stdvector-and-list-constructors/)

Vector constructors distinguish element-list initialization from a size/count constructor; braces and parentheses can select different meanings. Required work: Create a vector of block IDs by values and a vector of exactly N default elements; verify the chosen constructor and size in both cases.

Required exercise: `20a.lc16_2.vector-construction`. Required review: `20a.lc16_2.vector-construction.evidence`.

### [16.2 — Introduction to std::vector and list constructors](https://www.learncpp.com/cpp-tutorial/introduction-to-stdvector-and-list-constructors/)

Braced vector initialization often selects initializer_list while parentheses select the size/count constructor; element and count intentions must be explicit. Required work: Compare vector<int>{3,4} with vector<int>(3,4) and vector<int>(3); assert exact values and sizes so a future refactor cannot silently change constructor intent.

Required exercise: `20a.lc16_2.vector-init-list-vs-size`. Required review: `20a.lc16_2.vector-init-list-vs-size.evidence`.

### [16.3 — std::vector and the unsigned length and subscript problem](https://www.learncpp.com/cpp-tutorial/stdvector-and-the-unsigned-length-and-subscript-problem/)

vector size_type is unsigned, so mixed signed/unsigned comparisons can surprise. Validate before conversion and use an appropriate signed index type where needed. Required work: Process an untrusted packet count: reject negatives and oversized values before converting to size_t; test -1, 0, max bound, and one-past.

Required exercise: `07a.lc16_3.signed-indexing`. Required review: `07a.lc16_3.signed-indexing.evidence`. Compile evidence: `07a.checked_conversion`.

### [16.4 — Passing std::vector](https://www.learncpp.com/cpp-tutorial/passing-stdvector/)

Passing a vector by value copies elements unless moved; const reference avoids a copy for read-only access. Required work: Make a packet encoder accept vector data without copying and a mutator take a reference only when it must change the caller’s collection.

Required exercise: `20a.lc16_4.pass-vector`. Required review: `20a.lc16_4.pass-vector.evidence`.

### [16.5 — Returning std::vector, and an introduction to move semantics](https://www.learncpp.com/cpp-tutorial/returning-stdvector-and-an-introduction-to-move-semantics/)

Returning a local vector by value is efficient through elision/move; adding std::move to a named return can inhibit NRVO. Required work: Return a generated palette by value and instrument ownership transfer; compare a named local return with explicit std::move without asserting optional NRVO.

Required exercise: `15a.lc16_5.return-vector-move`. Required review: `15a.lc16_5.return-vector-move.evidence`.

### [16.6 — Arrays and loops](https://www.learncpp.com/cpp-tutorial/arrays-and-loops/)

Loops over arrays must preserve bounds and handle empty collections. Index loops, algorithms, and accumulation each make different invariants visible. Required work: Aggregate player scores over a vector; test empty, singleton, and maximum input, and expose the strict < bound that prevents off-by-one access.

Required exercise: `20a.lc16_6.array-loop-boundaries`. Required review: `20a.lc16_6.array-loop-boundaries.evidence`.

### [16.6 — Arrays and loops](https://www.learncpp.com/cpp-tutorial/arrays-and-loops/)

Array traversal must choose bounds that are valid for empty arrays and preserve accumulator types. Required work: Write forward and reverse traversal for a score vector; test empty/singleton cases, no unsigned underflow, and a total wider than one element.

Required exercise: `20a.lc16_6.loop-boundary-patterns`. Required review: `20a.lc16_6.loop-boundary-patterns.evidence`.

### [16.7 — Arrays, loops, and sign challenge solutions](https://www.learncpp.com/cpp-tutorial/arrays-loops-and-sign-challenge-solutions/)

Signed/unsigned index repairs must preserve valid bounds and avoid undefined behavior, not merely silence warnings. Required work: Rework the sign-challenge patterns for a chunk cell array using size_t/ssize_t-compatible boundaries; explain each conversion and reject negative lengths.

Required exercise: `07a.lc16_7.signed-loop-challenges`. Required review: `07a.lc16_7.signed-loop-challenges.evidence`.

### [16.8 — Range-based for loops (for-each)](https://www.learncpp.com/cpp-tutorial/range-based-for-loops-for-each/)

Range-for uses begin/end and can copy elements unless the loop variable is a reference. Const references avoid mutation and copying for large elements. Required work: Iterate a player list once by value, const reference, and mutable reference; choose the correct form for read-only replication and test no accidental copy.

Required exercise: `20a.lc16_8.range-for`. Required review: `20a.lc16_8.range-for.evidence`.

### [16.9 — Array indexing and length using enumerators](https://www.learncpp.com/cpp-tutorial/array-indexing-and-length-using-enumerators/)

An enum count can define fixed collection extent; enum values used as indices need explicit and validated mapping. Required work: Use a scoped slot enum and array for hotbar entries; assert extent, map only valid values to indices, and reject sentinel/out-of-range values.

Required exercise: `20a.lc16_9.enum-indexed-array`. Required review: `20a.lc16_9.enum-indexed-array.evidence`.

### [16.10 — std::vector resizing and capacity](https://www.learncpp.com/cpp-tutorial/stdvector-resizing-and-capacity/)

Vector size counts live elements; capacity is reserved storage. resize changes size, reserve changes capacity, and reallocation invalidates pointers/references/iterators. Required work: Measure size/capacity through chunk palette growth; retain no element pointer across a growth operation and verify reserve alone does not create elements.

Required exercise: `20a.lc16_10.vector-size-capacity`. Required review: `20a.lc16_10.vector-size-capacity.evidence`.

### [16.10 — std::vector resizing and capacity](https://www.learncpp.com/cpp-tutorial/stdvector-resizing-and-capacity/)

Capacity changes can reallocate and invalidate every element handle; erase/insert can invalidate a suffix even without reallocation. Required work: Hold an iterator only in a controlled test, force reserve/reallocation and erase, and explain invalidation without dereferencing an invalidated handle.

Required exercise: `20a.lc16_10.vector-invalidation`. Required review: `20a.lc16_10.vector-invalidation.evidence`.

### [16.11 — std::vector and stack behavior](https://www.learncpp.com/cpp-tutorial/stdvector-and-stack-behavior/)

Vector stack operations append/remove at the end; push/emplace may reallocate, while pop_back requires a nonempty vector. Required work: Model an outbound packet stack with push_back/pop_back and test empty-pop prevention, object construction, and reallocation invalidation.

Required exercise: `20a.lc16_11.vector-stack`. Required review: `20a.lc16_11.vector-stack.evidence`.

### [16.12 — std::vector<bool>](https://www.learncpp.com/cpp-tutorial/stdvector-bool/)

vector<bool> is a specialized packed-bit representation with proxy references and no ordinary contiguous bool array guarantee. Required work: Write a static type probe showing vector<bool>::reference differs from bool&; avoid passing its element address to an API that expects bool*.

Required exercise: `20a.lc16_12.vector-bool`. Required review: `20a.lc16_12.vector-bool.evidence`. Compile evidence: `20a.container_types`.

### [16.x — Chapter 16 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-16-summary-and-quiz/)

Vector CTAD and constructors distinguish element lists from element counts. Required work: Write independent cases for a vector of values and a vector of N default elements; add compile-time type/size assertions and explain constructor selection.

Required exercise: `20a.lc16_x.quiz-vector-forms`. Required review: `20a.lc16_x.quiz-vector-forms.evidence`.

### [16.x — Chapter 16 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-16-summary-and-quiz/)

Enum-indexed containers and algorithms support small server inventories and aggregate counts. Required work: Implement a creative hotbar/inventory with enum slots and deterministic total; test all slots, invalid index, and label pluralization.

Required exercise: `20a.lc16_x.quiz-enum-inventory`. Required review: `20a.lc16_x.quiz-enum-inventory.evidence`.

### [16.x — Chapter 16 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-16-summary-and-quiz/)

Collection algorithms need defined empty/tie behavior; game challenges benefit from deterministic inputs and incremental implementation. Required work: Find min/max indices with explicit ties and an injected seed; build one small state transition at a time, testing after each step.

Required exercise: `20a.lc16_x.quiz-minmax-and-state`. Required review: `20a.lc16_x.quiz-minmax-and-state.evidence`.

## Chapter 17

std::array preserves fixed extents and C arrays expose language-level decay. Understand bounds, nested layout, string termination, and borrowed references before using low-level array interfaces.

### [17.1 — Introduction to std::array](https://www.learncpp.com/cpp-tutorial/introduction-to-stdarray/)

std::array is a fixed-size aggregate whose extent is part of its type; prefer it for compile-time bounded data. Required work: Represent a fixed protocol slot list as std::array and prove its extent at compile time.

Required exercise: `20a.lc17_1.std-array-fixed-size`. Required review: `20a.lc17_1.std-array-fixed-size.evidence`.

### [17.2 — std::array length and indexing](https://www.learncpp.com/cpp-tutorial/stdarray-length-and-indexing/)

std::array indexing can be unchecked with [] or checked at runtime with at; std::get<I> can check a compile-time index. Required work: Read a fixed spawn tuple with checked boundary handling; use static index access for known header fields and test invalid dynamic indices.

Required exercise: `20a.lc17_2.array-indexing`. Required review: `20a.lc17_2.array-indexing.evidence`.

### [17.3 — Passing and returning std::array](https://www.learncpp.com/cpp-tutorial/passing-and-returning-stdarray/)

Array extent is preserved in std::array types, enabling template functions over element type and size. Returning by value copies elements unless elision/move applies. Required work: Write a templated helper accepting std::array<T,N> by const reference and returning a transformed array; test two extents and one move-aware element.

Required exercise: `20a.lc17_3.array-pass-return`. Required review: `20a.lc17_3.array-pass-return.evidence`.

### [17.4 — std::array of class types, and brace elision](https://www.learncpp.com/cpp-tutorial/stdarray-of-class-types-and-brace-elision/)

Nested aggregates and class elements may need nested braces; brace elision has rules, but explicit braces can improve clarity. Required work: Initialize a 2x2 array of coordinate records with explicit braces; add a rejected malformed initializer and explain the aggregate member order.

Required exercise: `20a.lc17_4.array-aggregate-braces`. Required review: `20a.lc17_4.array-aggregate-braces.evidence`.

### [17.5 — Arrays of references via std::reference_wrapper](https://www.learncpp.com/cpp-tutorial/arrays-of-references-via-stdreference_wrapper/)

C++ arrays cannot contain references, but reference_wrapper stores reseatable reference-like handles and converts back to T&. It does not own the referred object. Required work: Build a fixed observer list of live Player objects using reference_wrapper; reseat one wrapper, mutate through get(), and prove the owners outlive the array.

Required exercise: `20a.lc17_5.reference-wrapper`. Required review: `20a.lc17_5.reference-wrapper.evidence`. Compile evidence: `20a.container_types`.

### [17.6 — std::array and enumerations](https://www.learncpp.com/cpp-tutorial/stdarray-and-enumerations/)

Enums can name fixed array slots, but valid index ranges and count sentinels must be explicit. Required work: Index a fixed packet field table with an enum; assert each real enumerator maps to one slot and the count sentinel is never used as an element.

Required exercise: `20a.lc17_6.array-enum-index`. Required review: `20a.lc17_6.array-enum-index.evidence`.

### [17.7 — Introduction to C-style arrays](https://www.learncpp.com/cpp-tutorial/introduction-to-c-style-arrays/)

C-style arrays are built-in fixed-size aggregates with declaration syntax and limited value semantics; std::array is preferred for most owned fixed sequences. Required work: Compare a C array and std::array in a packet fixture; test length discovery, assignment, and function-parameter behavior.

Required exercise: `20a.lc17_7.c-style-arrays`. Required review: `20a.lc17_7.c-style-arrays.evidence`.

### [17.8 — C-style array decay](https://www.learncpp.com/cpp-tutorial/c-style-array-decay/)

In most expressions, a C array converts to a pointer to its first element. Function parameters written as arrays are adjusted to pointer types, losing extent. Required work: Pass a fixed C array to a helper and show sizeof observes a pointer there; repair the interface with std::span or an array-reference template that retains extent.

Required exercise: `20a.lc17_8.array-decay`. Required review: `20a.lc17_8.array-decay.evidence`.

### [17.8 — C-style array decay](https://www.learncpp.com/cpp-tutorial/c-style-array-decay/)

Arrays do not decay in every context; references, sizeof, and certain template deductions can preserve extent, while ordinary function parameters adjust to pointers. Required work: Write an array-reference template that retains N and a pointer-length overload; compile calls with C arrays and pointers and explain what extent each signature can know.

Required exercise: `20a.lc17_8.array-decay-exceptions`. Required review: `20a.lc17_8.array-decay-exceptions.evidence`.

### [17.9 — Pointer arithmetic and subscripting](https://www.learncpp.com/cpp-tutorial/pointer-arithmetic-and-subscripting/)

Pointer arithmetic is defined only within an array object and one-past its end; subscripting is defined in terms of pointer arithmetic. Required work: Walk a byte array with a bounded iterator and test first/last/one-past positions without dereferencing one-past.

Required exercise: `20a.lc17_9.pointer-arithmetic`. Required review: `20a.lc17_9.pointer-arithmetic.evidence`.

### [17.10 — C-style strings](https://www.learncpp.com/cpp-tutorial/c-style-strings/)

A C string is a char array terminated by NUL; capacity and terminator must both fit. Embedded NUL truncates C API interpretation. Required work: Validate and convert a bounded player name to a NUL-terminated buffer; reject missing terminator/overflow and preserve the protocol’s explicit byte length.

Required exercise: `08.lc17_10.c-strings`. Required review: `08.lc17_10.c-strings.evidence`.

### [17.10 — C-style strings](https://www.learncpp.com/cpp-tutorial/c-style-strings/)

C string operations require a reachable NUL terminator; buffer capacity must reserve room for it, and strlen cannot discover a bound safely. Required work: Validate a bounded byte span before constructing a C string; reject missing/late terminators and test empty, full-capacity, and embedded-NUL names.

Required exercise: `08.lc17_10.c-string-termination`. Required review: `08.lc17_10.c-string-termination.evidence`.

### [17.11 — C-style string symbolic constants](https://www.learncpp.com/cpp-tutorial/c-style-string-symbolic-constants/)

String literals have static storage duration and should be treated as immutable arrays; pointers to them are not owning mutable buffers. Required work: Store fixed command names as string_view literals and keep dynamic player names in std::string; test the ownership/lifetime distinction.

Required exercise: `08.lc17_11.string-literal-lifetime`. Required review: `08.lc17_11.string-literal-lifetime.evidence`.

### [17.12 — Multidimensional C-style Arrays](https://www.learncpp.com/cpp-tutorial/multidimensional-c-style-arrays/)

A multidimensional C array is an array of arrays with row-major contiguous subarrays; each dimension participates in indexing and bounds. Required work: Map a 2D chunk grid coordinate to row/column storage; assert dimensions and reject row/column boundaries separately.

Required exercise: `20a.lc17_12.multidimensional-c-array`. Required review: `20a.lc17_12.multidimensional-c-array.evidence`.

### [17.12 — Multidimensional C-style Arrays](https://www.learncpp.com/cpp-tutorial/multidimensional-c-style-arrays/)

A built-in multidimensional array is nested arrays with row-major layout and distinct extents for each dimension; flattening requires an explicit stride. Required work: Map row/column to a flattened chunk index and compare it with a 2D fixed array; test each boundary and derive the row-major offset.

Required exercise: `20a.lc17_12.multidimensional-layout`. Required review: `20a.lc17_12.multidimensional-layout.evidence`.

### [17.13 — Multidimensional std::array](https://www.learncpp.com/cpp-tutorial/multidimensional-stdarray/)

Nested std::array preserves each dimension in the type and supports aggregate initialization; it is distinct from a flat vector plus explicit stride. Required work: Represent a tiny 2D block region with nested std::array, compare its indexing with a flat chunk layout, and verify bounds/type extents.

Required exercise: `20a.lc17_13.multidimensional-std-array`. Required review: `20a.lc17_13.multidimensional-std-array.evidence`.

### [17.x — Chapter 17 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-17-summary-and-quiz/)

Array bug diagnosis requires checking bounds, decay, and whether extent is a constant expression. Required work: Repair three original snippets: off-by-one loop, array parameter decay, and runtime extent used for std::array; explain the right container/interface in each.

Required exercise: `20a.lc17_x.quiz-array-diagnostics`. Required review: `20a.lc17_x.quiz-array-diagnostics.evidence`.

### [17.x — Chapter 17 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-17-summary-and-quiz/)

A multi-step inventory/potion task exercises arrays, enums, input validation, and state updates. Required work: Build a bounded creative shop-command simulation with enum item IDs, validated input, inventory counts, and a deterministic balance; do not reproduce the tutorial output.

Required exercise: `20a.lc17_x.quiz-inventory-state-machine`. Required review: `20a.lc17_x.quiz-inventory-state-machine.evidence`.

### [17.x — Chapter 17 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-17-summary-and-quiz/)

Card-like state is a useful array/enum exercise but should keep random generation deterministic for tests. Required work: Model a tiny seeded card-hand lab with fixed-size storage, bounds-checked insertion, and explicit outcome rules; test empty and full hands.

Required exercise: `20a.lc17_x.quiz-blackjack-arrays`. Required review: `20a.lc17_x.quiz-blackjack-arrays.evidence`.


## Additional focused objectives from the granularity audit
These source-body details were distinct enough to receive separate exercises rather than sharing a broad article-level task. Each entry keeps the lesson’s frozen URL/hash identity and has an individual review record.
### [12.2 — Value categories (lvalues and rvalues)](https://www.learncpp.com/cpp-tutorial/value-categories-lvalues-and-rvalues/) — `objective-002`: expression-type-category

Type and category answer different questions. `auto value = x + 1` deduces the expression type, while the category tells whether the expression refers to an existing object. For a simple trace, `int x{4};` makes `x` an `int` lvalue and `x + 1` an `int` prvalue.

**Boundary and alternative:** Do not infer category from type alone: both expressions can have type `int`. Keep the static type assertion separate from the assignment/binding check.

**Required exercise:** `14.lc12_2.expression-type-category`. **Required review:** `14.lc12_2.expression-type-category.evidence`.

### [12.2 — Value categories (lvalues and rvalues)](https://www.learncpp.com/cpp-tutorial/value-categories-lvalues-and-rvalues/) — `objective-003`: modern-value-category-taxonomy

C++11 added glvalues, prvalues, and xvalues to describe identity and value production precisely. The older lvalue/rvalue partition remains useful, but `std::move(x)` is an xvalue cast; it does not itself transfer resources. A move constructor or assignment selected afterward performs the state change.

**Boundary and alternative:** Classify without executing lifetime-unsafe code. Never claim that casting a live object with `std::move` destroys or empties it.

**Required exercise:** `14.lc12_2.modern-category-taxonomy`. **Required review:** `14.lc12_2.modern-category-taxonomy.evidence`.

### [12.6 — Pass by const lvalue reference](https://www.learncpp.com/cpp-tutorial/pass-by-const-lvalue-reference/) — `objective-002`: const-reference-conversion-lifetime

Binding a `const long&` to a `short` may first create a converted `long` temporary. A local reference bound directly to that temporary can extend its lifetime; a function parameter bound from a converted argument keeps the temporary only through the full call expression. A returned alias cannot extend it again.

**Boundary and alternative:** The API must not retain a parameter reference beyond the call. Pass small numeric values by value when borrowing adds no useful benefit.

**Required exercise:** `14.lc12_6.converted-temporary-parameter`. **Required review:** `14.lc12_6.converted-temporary-parameter.evidence`.

### [12.11 — Pass by address (part 2)](https://www.learncpp.com/cpp-tutorial/pass-by-address-part-2/) — `objective-002`: pointer-parameter-reseating

A pointer parameter is copied into the function. `void f(int* p) { p = nullptr; }` changes only the local pointer; `*p = 7` changes the pointed-to integer. Use `T*&` or `T**` only when the caller must observe target replacement.

**Boundary and alternative:** When a parse result also carries failure state, a named result containing a view and status is usually clearer than a pointer-to-pointer output.

**Required exercise:** `14.lc12_11.pointer-parameter-reseating`. **Required review:** `14.lc12_11.pointer-parameter-reseating.evidence`.

### [12.15 — std::optional](https://www.learncpp.com/cpp-tutorial/stdoptional/) — `objective-002`: optional-access-and-fallback

`optional<T>` represents presence, not all failure causes. `if (value)` safely checks engagement; `value()` reports empty access by throwing, while dereference has an engagement precondition. `value_or(make_fallback())` evaluates the fallback expression before the call, even when a value is present.

**Boundary and alternative:** If parsing distinguishes “not found” from malformed input, use a richer result type. Do not use a crash or an empty value as an implicit error code.

**Required exercise:** `17.lc12_15.optional-access-fallback`. **Required review:** `17.lc12_15.optional-access-fallback.evidence`.

### [13.1 — Introduction to program-defined (user-defined) types](https://www.learncpp.com/cpp-tutorial/introduction-to-program-defined-user-defined-types/) — `objective-002`: type-alias-and-odr

`using BlockId = std::uint16_t` is a spelling alias, so it still mixes freely with other 16-bit values. A wrapper type can enforce a domain invariant. A class definition placed in a header needs the same definition in every translation unit, while its permitted ODR treatment differs from ordinary non-inline function definitions.

**Boundary and alternative:** Include a guarded record header in two translation units. Keep non-inline function bodies in one source file and do not mistake a type alias for a distinct type.

**Required exercise:** `13.lc13_1.alias-vs-type-definition`. **Required review:** `13.lc13_1.alias-vs-type-definition.evidence`.

### [13.4 — Converting an enumeration to and from a string](https://www.learncpp.com/cpp-tutorial/converting-an-enumeration-to-and-from-a-string/) — `objective-002`: enum-name-and-parser-directions

A `to_string`-style mapping and a text parser have opposite directions. Formatting should cover each valid enumerator; parsing should return failure for an unknown token. A cast from an arbitrary integer does not prove it names an enumerator.

**Boundary and alternative:** Test every valid value and one unknown string. Keep validation before state mutation so a failed parse cannot leave a partially changed command.

**Required exercise:** `13.lc13_4.enum-name-parser-directions`. **Required review:** `13.lc13_4.enum-name-parser-directions.evidence`.

### [13.5 — Introduction to overloading the I/O operators](https://www.learncpp.com/cpp-tutorial/introduction-to-overloading-the-i-o-operators/) — `objective-002`: stream-extraction-validation

Formatted extraction updates fields incrementally. Parse into a temporary record, check every extraction and the remaining grammar, then publish the record in one assignment. This gives the caller a simple guarantee: failure leaves the prior value unchanged.

**Boundary and alternative:** Test missing fields, a non-number, and trailing input. Text stream formatting is not a substitute for the binary packet codec.

**Required exercise:** `13.lc13_5.extraction-transaction`. **Required review:** `13.lc13_5.extraction-transaction.evidence`.

### [13.6 — Scoped enumerations (enum classes)](https://www.learncpp.com/cpp-tutorial/scoped-enumerations-enum-classes/) — `objective-002`: scoped-enum-representation

An enum class keeps enumerators scoped and avoids implicit integer conversion. Selecting `std::uint8_t` as its underlying type describes representation, not membership: an explicit cast can still create a value outside the named set. Validate the numeric packet ID before constructing a state.

**Boundary and alternative:** Keep conversions at one protocol boundary and reject unknown IDs before a switch or table lookup.

**Required exercise:** `13.lc13_6.enum-underlying-wire-boundary`. **Required review:** `13.lc13_6.enum-underlying-wire-boundary.evidence`.

### [13.11 — Struct miscellany](https://www.learncpp.com/cpp-tutorial/struct-miscellany/) — `objective-002`: struct-member-order-and-padding

Two structs with the same members can have different `sizeof` values when declaration order changes padding. That is an ABI observation for a particular compiler/target, not a stable wire format. Write each named member in explicit byte order instead of copying `sizeof(record)` bytes to a packet.

**Boundary and alternative:** Record compiler, target, `sizeof`, and `alignof` for the local experiment. Assert wire bytes independently from the compiler’s in-memory layout.

**Required exercise:** `13.lc13_11.padding-vs-wire-layout`. **Required review:** `13.lc13_11.padding-vs-wire-layout.evidence`.

### [13.14 — Class template argument deduction (CTAD) and deduction guides](https://www.learncpp.com/cpp-tutorial/class-template-argument-deduction-ctad-and-deduction-guides/) — `objective-002`: ctad-version-and-context

C++17 deduction guides can direct CTAD when constructors do not reveal the intended template arguments; C++20 can synthesize guides for aggregates. That version distinction does not make deduction available in every declaration context. A non-static member initializer may require explicit arguments.

**Boundary and alternative:** Compile the two cases in explicit standard modes. Keep explicit template spelling when it communicates the member’s stored type more clearly.

**Required exercise:** `40a.lc13_14.ctad-version-context`. **Required review:** `40a.lc13_14.ctad-version-context.evidence`.

### [14.2 — Introduction to classes](https://www.learncpp.com/cpp-tutorial/introduction-to-classes/) — `objective-002`: class-struct-default-access

`struct` and `class` both define class types. Their default member/base access differs: public for `struct`, private for `class`. Access checking controls which source expressions are valid; it does not protect an object from malformed input or memory corruption.

**Boundary and alternative:** A compile rejection proves an access boundary, not a runtime security property. Validate values at the operation that mutates state.

**Required exercise:** `13.lc14_2.default-access-boundary`. **Required review:** `13.lc14_2.default-access-boundary.evidence`.

### [14.7 — Member functions returning references to data members](https://www.learncpp.com/cpp-tutorial/member-functions-returning-references-to-data-members/) — `objective-002`: member-reference-escape

A reference returned from a member function still points into its owning object. It becomes invalid when that owner dies, and may be invalidated when the member is replaced or reallocated. A copied value gives up zero-copy access in exchange for independent lifetime.

**Boundary and alternative:** Document the owner and invalidation events next to a borrowed accessor. Prefer a copy or view with explicit ownership when callers cannot satisfy that lifetime contract.

**Required exercise:** `14a.lc14_7.member-reference-escape`. **Required review:** `14a.lc14_7.member-reference-escape.evidence`.

### [14.11 — Default constructors and default arguments](https://www.learncpp.com/cpp-tutorial/default-constructors-and-default-arguments/) — `objective-002`: default-argument-vs-default-constructor

Default arguments fill omitted parameters at a call site; they do not automatically define a distinct default constructor. Use `std::is_default_constructible_v<T>` and actual `T{}` expressions to test whether a type can be default constructed.

**Boundary and alternative:** Make default construction represent a valid state, and delete it when no meaningful default exists.

**Required exercise:** `13.lc14_11.default-constructor-traits`. **Required review:** `13.lc14_11.default-constructor-traits.evidence`.

### [14.17 — Constexpr aggregates and classes](https://www.learncpp.com/cpp-tutorial/constexpr-aggregates-and-classes/) — `objective-002`: constexpr-constructor-and-members

A constexpr constructor or member can participate in constant evaluation when its operations and arguments satisfy the language rules. A runtime world lookup cannot become compile-time merely because the wrapper function is marked `constexpr`.

**Boundary and alternative:** Keep pure bounds and protocol constants in constexpr value types; isolate socket, clock, and filesystem state in runtime components.

**Required exercise:** `39.lc14_17.constexpr-class-operations`. **Required review:** `39.lc14_17.constexpr-class-operations.evidence`.

### [15.1 — The hidden “this” pointer and member function chaining](https://www.learncpp.com/cpp-tutorial/the-hidden-this-pointer-and-member-function-chaining/) — `objective-002`: this-and-chain-reference

Inside a non-static member, `this` identifies the current object. Returning `*this` by reference permits `value.set_x(1).set_y(2)`, but each result still aliases that object and does not make a temporary owner live longer.

**Boundary and alternative:** Use chaining only when mutation is clear. Do not return an alias from an object whose lifetime ends at the semicolon.

**Required exercise:** `13.lc15_1.this-chain-lifetime`. **Required review:** `13.lc15_1.this-chain-lifetime.evidence`.

### [15.6 — Static member variables](https://www.learncpp.com/cpp-tutorial/static-member-variables/) — `objective-002`: static-member-definition-odr

A static data member belongs to the class, so all objects observe the same counter. C++17 inline variables allow an in-class definition; older language modes need one out-of-class definition when the member is odr-used.

**Boundary and alternative:** Use a multi-translation-unit test to catch duplicate or missing definitions. Do not use one global counter as a substitute for synchronized ownership in concurrent code.

**Required exercise:** `13.lc15_6.static-member-odr`. **Required review:** `13.lc15_6.static-member-odr.evidence`.

### [15.x — Chapter 15 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-15-summary-and-quiz/) — `objective-002`: class-quiz-enum-domain

A count enumerator is useful for sizing a fixed lookup table, but it is not a valid entity kind. Separate valid symbolic values from the extent sentinel and statically check that the table covers each real value.

**Boundary and alternative:** The course exercise uses a server entity catalog rather than reproducing the source quiz’s named example.

**Required exercise:** `13.lc15_x.nested-entity-kind`. **Required review:** `13.lc15_x.nested-entity-kind.evidence`.

### [15.x — Chapter 15 summary and quiz](https://www.learncpp.com/cpp-tutorial/chapter-15-summary-and-quiz/) — `objective-003`: class-quiz-constructor-and-factory

A constructor should establish a valid record. If creation needs parsing or range checks, a factory can return an explicit error without leaving a half-constructed public state. The factory and constructor should agree on the invariant.

**Boundary and alternative:** Use a different domain object from the source quiz. Test success, invalid input, and that no invalid object becomes visible to the world.

**Required exercise:** `13.lc15_x.entity-factory-invariant`. **Required review:** `13.lc15_x.entity-factory-invariant.evidence`.

### [16.3 — std::vector and the unsigned length and subscript problem](https://www.learncpp.com/cpp-tutorial/stdvector-and-the-unsigned-length-and-subscript-problem/) — `objective-002`: vector-index-and-bounds-api

A vector index is unsigned `size_type`; validate a signed external index before converting it. `operator[]` assumes a valid index, while `at()` checks at runtime and throws on an invalid one.

**Boundary and alternative:** Do not probe an invalid `operator[]` to learn its behavior. Check negative, empty, last-valid, and one-past cases before access.

**Required exercise:** `07a.lc16_3.vector-index-boundary`. **Required review:** `07a.lc16_3.vector-index-boundary.evidence`.

### [16.5 — Returning std::vector, and an introduction to move semantics](https://www.learncpp.com/cpp-tutorial/returning-stdvector-and-an-introduction-to-move-semantics/) — `objective-002`: vector-move-vs-copy

A move-capable vector can transfer its allocation when an rvalue overload is selected. `std::move` is a cast, not an operation; the source remains valid but its value is unspecified. Returning a named local by value may use NRVO, while adding `std::move` can prevent that optimization.

**Boundary and alternative:** Test properties the language guarantees and count operations only as local measurement. Never require a particular optional NRVO decision.

**Required exercise:** `15a.lc16_5.move-vs-copy`. **Required review:** `15a.lc16_5.move-vs-copy.evidence`.

### [16.7 — Arrays, loops, and sign challenge solutions](https://www.learncpp.com/cpp-tutorial/arrays-loops-and-sign-challenge-solutions/) — `objective-002`: array-sign-challenge-oracles

A signedness warning can reveal a range mismatch, but changing the loop variable type alone may alter behavior. State whether an empty scan returns no result, a neutral sum, or an error, then prove the index remains inside the sequence.

**Boundary and alternative:** Use an explicit optional index for a minimum search over an empty vector. Define ties and validate an untrusted count before allocation.

**Required exercise:** `07a.lc16_7.loop-boundary-oracles`. **Required review:** `07a.lc16_7.loop-boundary-oracles.evidence`.

### [17.2 — std::array length and indexing](https://www.learncpp.com/cpp-tutorial/stdarray-length-and-indexing/) — `objective-002`: array-length-constant-context

`std::array<T, N>` stores `N` in its type, so the extent must be a constant expression when the type is formed. The runtime `size()` result and whether a reference-based query can be used in constant evaluation depend on the exact expression and standard-version rules.

**Boundary and alternative:** Use separate accepted/rejected snippets for a constexpr extent and a runtime length. Record C++20/C++23 differences instead of attributing them to optimization.

**Required exercise:** `20a.lc17_2.array-extent-constant-context`. **Required review:** `20a.lc17_2.array-extent-constant-context.evidence`.

### [17.3 — Passing and returning std::array](https://www.learncpp.com/cpp-tutorial/passing-and-returning-stdarray/) — `objective-002`: array-pass-return-cost

Passing a `std::array` by const reference borrows the existing object and retains its extent in the template argument. Returning by value creates an independent result; it can be a good API for small values, while large elements may make output buffers or views worth considering.

**Boundary and alternative:** Compare element operations in a measurement, but do not make correctness depend on optional copy elision.

**Required exercise:** `20a.lc17_3.array-copy-policy`. **Required review:** `20a.lc17_3.array-copy-policy.evidence`.

### [17.7 — Introduction to C-style arrays](https://www.learncpp.com/cpp-tutorial/introduction-to-c-style-arrays/) — `objective-002`: c-array-size-and-assignment

A local C array retains its extent for `sizeof` and `std::size`; when passed as an ordinary array parameter it adjusts to a pointer and loses that extent. Built-in arrays also cannot be assigned as whole objects.

**Boundary and alternative:** Use a span or array-reference template when the callee needs the bound, and copy elements explicitly when a destination array already exists.

**Required exercise:** `20a.lc17_7.c-array-size-assignment`. **Required review:** `20a.lc17_7.c-array-size-assignment.evidence`.

### [17.11 — C-style string symbolic constants](https://www.learncpp.com/cpp-tutorial/c-style-string-symbolic-constants/) — `objective-002`: string-literal-identity

A string literal is immutable static-duration storage. Implementations may merge identical literal objects, so comparing their addresses does not portably compare their text. Use `std::string_view` content comparison for fixed command names.

**Boundary and alternative:** Never write through a pointer to a literal, and never require equal or unequal literal addresses as a correctness condition.

**Required exercise:** `08.lc17_11.literal-identity`. **Required review:** `08.lc17_11.literal-identity.evidence`.

### [17.13 — Multidimensional std::array](https://www.learncpp.com/cpp-tutorial/multidimensional-stdarray/) — `objective-002`: multidimensional-array-alias-and-extents

Nested `std::array` keeps each extent in the type. An alias template can name a reusable two-dimensional form, while `rows.size()` and `rows[0].size()` answer different dimension questions. Flat storage instead needs an explicit stride formula.

**Boundary and alternative:** Prove both dimensions independently and test the flattened index at each boundary.

**Required exercise:** `20a.lc17_13.alias-and-dimension-queries`. **Required review:** `20a.lc17_13.alias-and-dimension-queries.evidence`.


## Focused follow-up objectives from the body audit

### 12.3 — Lvalue references

The added objective isolates a separate rule from the main lesson task. It uses the complete frozen lesson body and keeps undefined or dangling behavior out of executable tests.

Required exercise `14.lc12_3.reference-referent-lifetime`: Trace a Chunk reference that aliases a caller-owned cell and a reference that aliases a local temporary. Mark each scope end, test only the safe alias, and do not run the dangling case.

Required review `14.lc12_3.reference-referent-lifetime.evidence`: Submit both lifetime diagrams and identify exactly which object owns each referred-to lifetime.

### 13.3 — Unscoped enumerator integral conversions

The added objective isolates a separate rule from the main lesson task. It uses the complete frozen lesson body and keeps undefined or dangling behavior out of executable tests.

Required exercise `13.lc13_3.unscoped-enum-integral-direction`: Write a scoped fixture for the conversion lab plus a distinct unscoped enum; assert the unscoped enum converts to its chosen integer value at compile time, demonstrate duplicate enumerator values, and record which integer-to-enum conversions your decoder rejects.

Required review `13.lc13_3.unscoped-enum-integral-direction.evidence`: Attach the accepted compile probe and validation table; explain why an enum-to-integer conversion does not make an untrusted integer a valid enum.

### 17.9 — Pointer arithmetic and subscripting

The added objective isolates a separate rule from the main lesson task. It uses the complete frozen lesson body and keeps undefined or dangling behavior out of executable tests.

Required exercise `20a.lc17_9.pointer-subscripting-scaling`: Use fixed arrays of std::byte and uint32_t; verify adjacent element addresses differ by the element size, compare `a[i]` with `*(a + i)`, and read `interior[-1]` only when the interior pointer is known to designate a non-first element of that same array. Never form or dereference an out-of-array pointer.

Required review `20a.lc17_9.pointer-subscripting-scaling.evidence`: Provide the bounds table for first, interior, last, and one-past positions; distinguish a valid negative subscript from an invalid pointer-before-begin operation.
