# Required type-design investigations

These required compile/run cases complement production wire tests and text labs. Use real C++ language facilities, retain the emitted trace/diagnostic, and explain why it follows the applicable C++20 rule. A matching text-lab answer alone cannot establish virtual dispatch, constness, ownership, template substitution or implementation hiding.

For each accepted probe include assertions that fail for the stated defect; use fresh objects and safe lifetimes. Rejected probes must fail for the registered reason. Do not execute undefined behavior to prove a lifetime rule. No completed probe implementation is included in learner scaffolding.


## Stage 13

- `13.const_configuration` — Create a Config class with private initialized port, a const accessor and a validated setter that rejects 0 and 65536 without mutation. Assert both a const-reference read and the unchanged value after rejection; print configuration APIs verified followed by newline.

- `13.const_mutation` — Declare a const Config whose setter is nonconst and try to mutate it. Require a constness diagnostic; do not introduce unrelated syntax errors.


## Stage 15

- `15.buffer_copy_move` — Implement an owning int buffer with deep copying and noexcept move operations. Check copies remain independent, moved-from objects remain valid for assignment, self-assignment works, and every constructed element is released. Assert move traits and print buffer ownership verified followed by newline.


## Stage 33

- `33.block_dispatch_lifetime` — Implement an abstract Block interface with a defined pure virtual destructor, two concrete behaviors and virtual cloning to unique_ptr<Block>. Count derived cleanup through base pointers, assert dynamic dispatch and independent clone identity, and record base/derived constructor/destructor dispatch using only phase-valid data. Print block dispatch verified followed by newline.

- `33.override_mismatch` — Derive from a Block with virtual tick() const and incorrectly mark a nonconst tick() override. Require an override diagnostic, then explain the repair in review evidence.


## Stage 34

- `34.patterns_boundary` — Compose a small block factory, builder, callback observer and adapter in a required design lab. Reject an unsupported ID, validate before publishing an event, and assert exactly one notification for an accepted edit and zero for rejection. Explain callback lifetime and the difference between these patterns; print design boundaries verified followed by newline.

- `34.pimpl_translation_units` — Define a PacketLog public interface with an incomplete private Impl owned by unique_ptr. Define destruction and move operations where Impl is complete; build a separate caller, move the log, check retained count and cleanup, and print Pimpl verified followed by newline.


## Stage 37

- `37.member_descriptors` — Represent two Session int fields as named pointer-to-member descriptors and invoke const/nonconst member functions using std::invoke. Exercise two instances to prove the descriptor selects a member rather than an object address. Assert the member-pointer categories; print member descriptors verified followed by newline.


## Stage 40

- `40.generic_numeric_codec` — Implement constrained big-endian integer encode/decode templates for unsigned integer types. Assert uint16/32/64 round trips including zero and maximum, reject short or trailing buffers without out-of-bounds reads, and prove signed and floating types do not meet the constraint. Print generic codecs verified followed by newline.


## Stage 46

- `46.substitution_diagnosis` — Distinguish immediate-context SFINAE from a hard instantiation error. Implement a nested-type detection overload with an ellipsis fallback and assert both selections; retain the corresponding hard-error case as a separate rejected translation unit. Print substitution boundary verified followed by newline.

- `46.hard_instantiation_error` — Instantiate a class template that uses a nonexistent T::missing in its definition. This error occurs beyond immediate-context overload substitution; require a missing-type diagnostic.

