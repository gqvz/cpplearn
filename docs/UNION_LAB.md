# Stage 62: storage, lifetime, and the active alternative

Read RIP Tutorial chapter 137: Remarks, Basic Union Features, and Typical Use,
printed page 806 / PDF page 849; Undefined Behavior, printed page 807 / PDF
page 850. These two body pages were read during authoring, rather than inferred
from the table of contents.

A union shares storage among alternatives. At most one member is active; an
active member is an object whose lifetime has begun and not ended. The union
must accommodate its largest member and the alignment each member needs. All
non-static union members have the same address. The PDF's remark suggesting
otherwise is incorrect for C++20. Its example also reads a float after selecting
an integer: remove that read rather than testing a predicted result.
[C++20 draft, unions](https://timsong-cpp.github.io/cppwp/n4861/class.union).

An integer assignment can begin an eligible trivial union member's lifetime.
A string alternative requires deliberate construction and destruction. Storage
existing at an address does not, by itself, establish a live object there.
After a failed construction, a manual wrapper needs an empty state so its
destructor does not destroy a nonexistent string.
[C++20 draft, object lifetime](https://timsong-cpp.github.io/cppwp/n4861/basic.life).

An unchecked inactive-member read is not a portable conversion. There is a
narrow exception for inspecting the common initial sequence of standard-layout
struct alternatives in a standard-layout union. Matching a header field does
not permit reading subsequent unrelated payload fields.
[C++20 draft, class members](https://timsong-cpp.github.io/cppwp/n4861/class.mem#25).

For packet representation, compare an explicit tagged union with
`std::variant<MoveEvent, ChatEvent>`. A variant manages the active alternative;
visitation expresses a handler for each type. Account for its possible
valueless-by-exception state in the design review.
[C++20 draft, variant](https://timsong-cpp.github.io/cppwp/n4861/variant).

For the float wire codec, `std::bit_cast<std::uint32_t>(value)` expresses a
representation copy when its size and trivial-copyability constraints hold.
Encode those bits in protocol byte order separately. A union is unnecessary
for this task. [C++20 draft, bit_cast](https://timsong-cpp.github.io/cppwp/n4861/bit.cast).

The following declaration is an illustration, not the required wrapper:

```cpp
union Scalar {
    std::int32_t block_state;
    float yaw;
};
Scalar value{.block_state = 16};
// A live integer exists. Do not evaluate value.yaw here.
```

Complete these small investigations and attach the report with
`./course record-review 62 --evidence REPORT.md`:

1. **62.layout:** Declare integer, double, and array alternatives. Assert the
   union's size is at least each member's size and its alignment satisfies each
   member. Compare addresses converted to `void*` without reading inactive
   values. Explain why exact size equality is not a portable requirement.
2. **62.switching:** Complete `62.union_lifetime`. Add a counted string-like
   alternative and demonstrate int → text → text → int, scope exit, and an
   injected constructor failure. Record successful constructions/destructions;
   ensure each live nontrivial alternative is destroyed once. Explain how copy
   and move of the wrapper preserve the tag. Use an empty tag during switching.
3. **62.classify:** Review, without executing undefined reads, five cases:
   active integer read; inactive float read; eligible trivial-member assignment;
   common-header inspection in two standard-layout struct alternatives; and
   reading a non-common payload through the inactive alternative. Cite the
   applicable rule for each. Distinguish a compiler extension from portable
   C++20 behavior and never require a crash or particular bits for undefined
   behavior.
4. **62.variant:** Reimplement the event representation with `std::variant` and
   `std::visit`. Exercise movement and chat handlers, mismatched `get`, and a
   controlled throwing alternative. Report whether the tested operation leaves
   a value or the valueless state; do not assume every exception makes a
   variant valueless. Compare maintenance, exception behavior, and measured
   storage against the manual wrapper.

Conceptual hint: track live objects, not merely written bytes. Structural hint:
separate an empty state from each alternative and commit its tag after successful
construction. Pseudocode hint: destroy the old live alternative; mark empty;
construct the new alternative; publish the new tag; dispatch reads by that tag.

The text companion models tag decisions; the compiler probe and required review
establish the actual C++ investigation. These checks do not require the server
to adopt manual union storage.
