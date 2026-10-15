# Stage 61: classify the actual rule

Read RIP Tutorial chapter 140, all sections, printed 812–817 / PDF 855–860.
Every body page was reviewed. This laboratory reconciles historical examples
against C++20; a chapter heading does not decide the behavior of its examples.
Complete every named investigation below as required review evidence.

**61.taxonomy.** Distinguish a required result, implementation-defined choices
that must be documented, unspecified choices within a language contract, undefined
behavior, and an ill-formed program. Apply these distinctions to packet length
arithmetic and enum dispatch. Compilation success does not establish defined
execution. Never require a specific output or crash from undefined behavior.

**61.initialization.** Put two independent logger registrations in separate
translation units and record an observed order without declaring it portable.
Rework startup to construct the registry explicitly before sessions. Explain
ordered, partially ordered inline-variable, and unordered specialization
initialization; the PDF's blanket same-TU order claim needs these qualifications.
Also distinguish implementation-defined deferral from relative sequencing.
[C++20 dynamic initialization](https://timsong-cpp.github.io/cppwp/n4861/basic.start.dynamic).

**61.enums.** Compare a packet-kind enum with a fixed underlying type against
an enum without one. For the latter, an integer outside the enum's value range
causes undefined behavior on conversion; this is not the PDF's claimed
unspecified result. A non-enumerator value within the allowed range can still
exist. Validate the application packet-kind whitelist separately.
[C++20 explicit conversions](https://timsong-cpp.github.io/cppwp/n4861/expr.static.cast#10).

For a scoped enum converted to an integer, conversion proceeds through its
underlying type. C++20 integral conversion produces the destination value
congruent modulo its bit width; do not reuse the snapshot's unspecified narrowing
claim. Determine actual destination type properties before calculating a result.
[C++20 integral conversions](https://timsong-cpp.github.io/cppwp/n4861/conv.integral).

**61.casts.** Review conversion of a deliberately misaligned `void*` to `T*`
without dereferencing the result. The resulting pointer value is unspecified
when alignment is not satisfied. Then demonstrate a properly aligned live
object's `T* → void* → T*` round trip. Alignment alone is not an object-lifetime
or aliasing guarantee. [C++20 void-pointer conversions](https://timsong-cpp.github.io/cppwp/n4861/expr.static.cast#13).

Compare function-pointer conversion and its guaranteed round trip with calling
through an incompatible function type, which is unsafe. Review the historical
C++03 versus C++11 object-pointer rules without importing the older classification
into C++20. Use the standard representation-copy facilities for numeric wire
fields. [C++20 reinterpret casts](https://timsong-cpp.github.io/cppwp/n4861/expr.reinterpret.cast).

**61.pointer_order.** Demonstrate ordering within one array, including its
one-past pointer, without dereferencing one-past. Contrast built-in relational
comparison of unrelated object pointers with `std::less<T*>`'s library ordering
contract. Explain why stable session IDs make better persistent keys than
addresses. Review the C++20 restrictions on member ordering with different
access control; qualify historical rules when comparing later standards.
[C++20 pointer comparisons](https://timsong-cpp.github.io/cppwp/n4861/expr.rel).

**61.references.** Show that `sizeof(reference)` measures its referent type
and `&reference` addresses the referent. A reference's implementation storage
is unspecified. Compare an owning coordinate with a struct holding a reference;
do not infer a portable representation from one observed size.
[C++20 references](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref).

Correct another snapshot claim: applying `offsetof` to a non-standard-layout
class is conditionally supported in C++20, rather than categorically undefined.
It cannot be used as a portable way to inspect hidden reference storage.
[C++20 layout support](https://timsong-cpp.github.io/cppwp/n4861/support.types.layout).

**61.arguments.** Investigate `dispatch(next_id(), next_id())` in C++20,
recording which whole argument ran first while accepting both allowed orders.
Do not assume left-to-right. Parameter initializations are indeterminately
sequenced; this differs from unsequenced modifications elsewhere. Repair packet
construction that depends on order by creating named intermediate values.
The PDF's conditional output example has a precedence mistake; do not reproduce
its advertised trace. Its earlier `int f(...)` example also falls off a non-void
function without returning: repair it to a `void` observer or supply a return
before running it. Otherwise the whole program has undefined behavior, even
though argument-order rules themselves allow choices.
[C++20 function calls](https://timsong-cpp.github.io/cppwp/n4861/expr.call),
[C++20 return statements](https://timsong-cpp.github.io/cppwp/n4861/stmt.return).

**61.moved_from.** Move a packet buffer, then use only operations whose
preconditions are satisfied on the source. Destroy or assign it safely; never
assume a general moved-from object's exact contents. Compare this with a moved
`unique_ptr`'s specified empty ownership and document any stronger type-specific
guarantee you rely upon. [C++20 library moved-from objects](https://timsong-cpp.github.io/cppwp/n4861/lib.types.movedfrom).

Conceptual hint: identify the standard version, operation, and preconditions
before assigning a label. Structural hint: separate conversion, access, and
application validation. Pseudocode hint: document the permitted results;
execute only well-defined cases; repair unsafe cases; cite the governing rule.

The companion label-counting lab exercises categorization bookkeeping only.
These source investigations establish the underlying language distinctions.
