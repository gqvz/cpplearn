# LearnCpp 22–24 source labs

This companion material is original course work keyed to the captured LearnCpp lesson URLs. The frozen extracted-body hashes and lesson links live in `sources/learncpp_toc_snapshot.json` and the generated coverage ledger. Two groups of pages in the current table of contents use the printed labels `22.1`–`22.7`; the URL and title distinguish smart-pointer lessons from string lessons.

## Chapter 22: ownership and movement

A server value should have an explicit lifetime contract. A local RAII owner closes an early-return leak; `unique_ptr` communicates exclusive ownership; `shared_ptr` is appropriate only when multiple components truly co-own a value; `weak_ptr` observes without extending lifetime. A borrowed `T*` or reference communicates access without ownership. In the server, a session may borrow the world through a stable owner, while a queue job should own any payload that outlives its producer's stack frame.

For `std::move`, inspect the overload set and source lifetime before using it. The cast only changes the expression category. A move operation must preserve invariants and leave the source safely destructible. Returning a named local should not be decorated with `std::move` when that disables optional NRVO. The related stage evidence is `15a.copy_assignment`, `15a.lc16_5.return-vector-move`, and `15a.lc14_15.elision-guarantees`; smart-pointer investigations use the focused `16.smart_*` tasks.

The source's `auto_ptr` discussion is historical evidence, not a recommendation: its copy operation unexpectedly transferred ownership, arrays were mishandled, and C++17 removed it. Modern code expresses transfer with move operations and uses the ownership type that matches the relationship.

## Chapter 22: byte strings

The second set of `22.1`–`22.7` URLs covers `std::string`. It is an owning sequence of `char` code units; the course protocol contract interprets those bytes as UTF-8 at the wire boundary. A byte count, Unicode scalar count, and user-perceived character count are different measurements. `std::wstring` is not a portable wire encoding.

The seven stage-08 investigations ask the learner to test bounded construction, embedded NUL handling, size/capacity and invalidation, checked access, assignment/swap, append aliasing, and insertion boundaries. The code exercise records exact bytes so a successful display cannot hide truncation. A mutation may reallocate, so a view into the old buffer cannot be retained across it.

## Chapter 23: relationships and collection interfaces

Model a player, session, world, and registry by recording who creates each object, who destroys it, and which references are only temporary. Composition means the part's lifetime is controlled by its owner. Aggregation and association describe links that do not by themselves establish ownership. A function's short-lived use is a dependency. The classification must be supported by an actual lifetime graph before this material is counted as reviewed.

A container class should preserve its invariant through its public operations. Its iterator and mutation interface should make invalidation visible to callers. `std::initializer_list` gives a constructor a view of const elements; braces can select that overload instead of a size/value overload, so test the resulting size and values rather than assuming the syntax is cosmetic.

## Chapter 24: inheritance boundaries

Public inheritance communicates substitutability. Construction reaches base subobjects before derived members; destruction runs in reverse. A derived constructor initializes its base explicitly. `override` asks the compiler to check the intended virtual signature. Name hiding is a separate lookup rule from overriding, and a deliberate `using Base::operation` can restore hidden overloads.

Multiple inheritance can create repeated base subobjects and ambiguous lookup. The learner should compare a virtual-base design with interface-only inheritance and with composition before using it in a server capability model. Source objectives that lack a focused exercise/review remain pending in the ledger until those tasks exist.
