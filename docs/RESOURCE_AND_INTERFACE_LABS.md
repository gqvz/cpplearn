# Resource, command and result investigations

These required companion investigations supplement the server milestone. Work in `learner/investigations/STAGE/` and submit the listed review IDs with source, assertions, observed compiler output and reasoning. A review is recorded as learner evidence; it does not become an automated pass merely because a prompt exists. Keep undefined-behavior variants as analysis.

The primary technical qualifications are the C++20 working draft [reference rules](https://timsong-cpp.github.io/cppwp/n4861/dcl.ref), [virtual functions](https://timsong-cpp.github.io/cppwp/n4861/class.virtual), [structured bindings](https://timsong-cpp.github.io/cppwp/n4861/dcl.struct.bind), and [regular-expression grammar](https://timsong-cpp.github.io/cppwp/n4861/re.grammar), which incorporates the [ECMAScript 5.1 grammar](https://262.ecma-international.org/5.1/#sec-15.10.1). LearnCpp remains the primary explanatory reading listed in each stage.

## Chapter 91: References — stage 14

RIP Tutorial printed pages 513–514; PDF pages 556–557. Read the full body, including examples and remarks.

### `14.reference_alias` — Distinguish reference binding from assignment and pointer reseating.

A reference names an existing object. Binding selects that object; later assignment through the reference modifies the object rather than selecting a new one. The ampersand belongs to each declarator: `int& a=x, b=y;` gives only a reference type to a. An ordinary local reference definition needs an initializer. A reference parameter may be declared without one because a call supplies its binding. Neither a reference nor a pointer proves that its referent remains alive.

**Required evidence.** Write a coordinate alias test: bind two references to one live integer, mutate through each, compare their addresses to the owner, then assign the value of another integer and prove that the original binding did not change. Add type assertions for a mixed declaration. Submit a separate rejected compilation for an uninitialized local reference; identify why reference parameter declarations remain valid.

### `14.reference_storage` — Explain referent addresses without asserting a reference has zero storage.

Taking the address of a reference expression gives the address of the referred object. This does not reveal how a compiler represents a reference member or parameter. The standard leaves reference storage unspecified. A World reference can express a required dependency, but its owner must outlive the Session. A nullable or reseatable dependency usually needs another interface.

**Required evidence.** Draw the World/Session lifetime relation, repair the PDF address examples (an undeclared identifier and printing a value instead of an address), and compare `&alias == &owner`. Record sizes of a class containing a reference as observations only. Explain why neither those measurements nor matching addresses establish a portable zero-storage rule.

**Source qualification.** Reference storage is unspecified. PDF address examples contain an undeclared identifier and a missing address-of operator. Local-reference initialization rules have parameter/member/extern exceptions.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 92: Regular expressions — stage 30

RIP Tutorial printed pages 515–520; PDF pages 558–563. Read the full body, including examples and remarks.

### `30.regex_match_search` — Distinguish full command validation from substring search and capture lifetime.

A regex object stores a pattern and grammar. The default grammar is modified ECMAScript. `regex_match` accepts the entire range; `regex_search` finds a matching subrange. Match results store iterators into the subject, so subject lifetime and mutation matter. Captured strings can be copied when they must outlive the subject. C++ source escaping is separate from pattern escaping; raw string literals often make the distinction easier to inspect.

**Required evidence.** Validate a whole diagnostic command of the form `chunk -2 3` with full matching, then search for its coordinate pair inside `log: chunk -2 3 ok`. Test missing arguments, leading/trailing garbage, empty subject, and a negative coordinate. Extract named local values from capture indexes while the source is live. Show both raw and escaped ordinary string patterns; catch regex_error from an invalid pattern.

### `30.regex_replace` — Apply replacement formatting while preserving intentional unmatched text.

Replacement formatting interprets capture references such as `$1`, independently of pattern syntax. By default replacement proceeds over matches and copies unmatched text. A log redactor needs a stated policy for multiple matches and lines without a match. Reformatting source code by regex is a different, much harder problem because lexical structure matters.

**Required evidence.** Replace player names in `join Ada; leave Bo` with indexed-capture markers, test zero/one/two matches, and compare default copying with format_no_copy. Explain why a regex brace reformatter is not a complete C++ parser.

### `30.regex_tokens` — Use regex token and match iterators with live subject and pattern storage.

A token iterator can select capture groups or the unmatched fragments selected by index -1; a match iterator visits complete match_results. Both retain dependencies on the regex and underlying character range. An escaped-comma pattern defines its own format, not all CSV dialects. Iterator-based results need copies if queued beyond those owners.

**Required evidence.** Use a persistent regex and persistent subject to extract coordinate-number captures with sregex_token_iterator, inspect complete records with sregex_iterator, and split a command argument list with index -1. Test adjacent separators, an empty string, trailing separator, and escaped commas; document the exact results and grammar limits. Do not substitute a temporary regex or invalidate the subject during iteration.

### `30.regex_quantifiers` — Separate optionality, greedy/lazy quantifiers and supported grammar.

A plain `?` makes the preceding atom optional; it is greedy. Appending `?` to a quantifier makes that quantifier lazy, as in `+?`. Greedy and lazy forms can backtrack to satisfy later atoms. Possessive quantifiers are not part of standard modified ECMAScript grammar; an engine accepting an extension does not make it portable. Bounding a command subject is still necessary because regex syntax alone supplies no general execution-time budget.

**Required evidence.** Compare greedy and lazy captures on a fixed short record, require a bounded decimal field with `{1,3}`, and demonstrate that an optional group allows its absence. Contrast a PCRE-style possessive example with the standard grammar; record compiler/library behavior without asserting it is portable support. Propose a bounded hand-written scanner for untrusted chat and compare its failure cases.

### `30.regex_anchors` — Treat anchors and word boundaries as zero-width assertions.

`^` and `$` constrain positions; `\b` is a word/nonword boundary and `\B` is its complement. They do not consume a word or nonword character. Matching flags and grammar affect interpretation. A pattern such as `^chunk\b` distinguishes a command from `chunky` without removing the separator.

**Required evidence.** Test `chunk`, `chunk 1`, `chunky`, and a command embedded in a log against anchored and unanchored patterns; record match positions and capture lengths. Show a boundary between two word characters and between word/nonword characters. Explain why the PDF definitions of \b/\B cannot be used as consuming character classes.

**Source qualification.** Plain ? is greedy optionality, not a lazy quantifier. Possessive quantifiers are not standard ECMAScript syntax. Word boundaries are zero-width transitions, not character classes. The PDF escaped-comma format is not a general CSV implementation.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 93: Resource Management — stage 16

RIP Tutorial printed pages 521–523; PDF pages 564–566. Read the full body, including examples and remarks.

### `16.raii_resources` — Give resources a unique, scope-bound owner with explicit transfer.

RAII couples acquisition with an object whose destructor performs cleanup. It applies to sockets, files, locks and threads as well as heap storage. Acquire fully before publishing a valid owner; make cleanup nonthrowing. Unique ownership transfers by move. Shared ownership delays final cleanup until the last owning handle ends and should express an actual shared lifetime. Borrowing does not transfer ownership.

**Required evidence.** Implement an instrumented mock socket owner: reject copying, transfer ownership by move, handle self-move according to a documented policy, and prove exactly one close on ordinary exit and exception unwinding. Compare unique and shared lifetime traces. Explain why auto_ptr historical copy-as-transfer is unsuitable for the C++20 server.

### `16.locked_resource` — Repair the mutex example and distinguish data-race UB from a lost-update illustration.

A mutex lock operation changes the mutex, so locking a const mutex is not the intended interface. std::thread stores arguments by value unless wrapped; use std::ref for deliberate shared references. Protect the entire read-modify-write with a lock_guard so exceptions release the lock. A plain concurrent integer increment has a data race and undefined behavior; a timeline illustrating a lost update is not a prediction of its C++ output. Mutex scheduling has no general FIFO guarantee.

**Required evidence.** Build two joined threads that increment one integer under one mutex passed with std::ref. Test a controlled exception inside a scoped lock and subsequent acquisition. Submit the happens-before reasoning and repair const-mutex/thread-argument problems from the source. Explain the simulation-owner alternative; analyze the unsynchronized variant without executing it to seek a particular value.

**Source qualification.** auto_ptr deprecated C++11 and removed C++17; historical code also omits template arguments. std::mutex::lock is non-const, thread reference arguments need std::ref, unsynchronized increments have undefined behavior, and mutex fairness is not FIFO-guaranteed.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 94: Return Type Covariance — stage 35

RIP Tutorial printed pages 524–527; PDF pages 567–570. Read the full body, including examples and remarks.

### `35.covariant_raw` — Distinguish covariant virtual pointer/reference returns from static call-site types.

An override can narrow a base-class pointer or reference result to an accessible, unambiguous derived class subject to the cv/type rules. Its parameter types still have to match: narrowing an input would reject valid base-interface callers. The expression type depends on the static interface used at the call site. Covariance ensures the result type relationship, not successful allocation, non-nullness, or the implementation returning a newly cloned most-derived object.

**Required evidence.** Implement BaseBlock and two derived clone types with override on every override. Compare calls through a derived reference and through a base reference using static_asserts; check the clone dynamic type and independent state at runtime. Use owning handles immediately and a virtual destructor for base deletion. Add a rejected example narrowing a parameter and another returning an unrelated pointer.

### `35.covariant_owner` — Wrap covariant raw implementation returns in owning nonvirtual clone interfaces.

unique_ptr<Derived> and unique_ptr<Base> are different class types, so virtual returns do not have built-in covariance for them. A nonvirtual typed clone wrapper can call a private virtual raw-pointer implementation, immediately placing the result into an owner. Derived wrappers hide the base name; they do not override a virtual smart-pointer return. Alternatively, keep one virtual unique_ptr<Base> API and avoid hierarchy-specific wrappers.

**Required evidence.** Compare the wrapper design with one virtual unique_ptr<Base> clone API. Count clone destruction, exercise a base-interface call and a derived-interface call, and inject copy construction failure. Explain the ownership boundary between allocation and unique_ptr construction. Reject an attempted unique_ptr<Derived> override of unique_ptr<Base>; document hiding versus overriding.

**Source qualification.** Covariance relates return types; it does not guarantee a clone is non-null or exactly the receiver dynamic type. Smart pointer wrappers hide a nonvirtual function; unique_ptr return types are not virtual covariance.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 95: Returning several values from a function — stage 19

RIP Tutorial printed pages 528–535; PDF pages 571–578. Read the full body, including examples and remarks.

### `19.results_outputs` — Compare value results with pointer/reference output parameters.

A DecodeResult groups decoded value, bytes consumed and status with meaningful names. Output references require live writable referents; pointers need an explicit null policy. Multiple output parameters also need a policy for aliases and partial mutation on failure. Returning one result object can make a successful result atomic from the caller perspective. An OUT macro only documents intent.

**Required evidence.** Design bounded coordinate decoding as both a value-result struct and a reference-output interface. Test failure without partial output, aliases, and the pointer variant with null inputs. Use initialized outputs and no unchecked arithmetic. Explain which API communicates ownership and validity most clearly.

### `19.results_tuple` — Return tuple/pair/array values and unpack them without borrowed-temporary lifetime errors.

tuple holds a fixed heterogeneous set; pair exactly two fields; array a fixed homogeneous set. get<I> accesses tuple elements at compile time; tie writes existing variables and ignore skips positions. make_tuple ordinarily creates values, while tie creates references to existing lvalues. forward_as_tuple may retain references to temporaries whose lifetimes it does not extend. A named result struct often communicates the same information more clearly.

**Required evidence.** Return a decoded packet-ID/consumed-count pair, a tuple including status, and a three-axis array. Extract using get and tie/ignore, and assert value types. Separately return a tuple of references into a live coordinate object and mutate it. Identify a dangling forward_as_tuple example on paper and repair it with owned values.

### `19.results_bindings` — Use structured bindings by value/reference and implement a tuple-like view correctly.

Structured bindings introduce names for an underlying object or reference. `auto [x,z]=coordinate` normally binds a stored copy; `auto& [x,z]=coordinate` follows the original aggregate. Member decomposition cannot mix nonstatic members from a base and derived class as the PDF example attempts. Tuple-like customization uses tuple_size, tuple_element and get, with overloads that preserve the intended references. In decltype(auto), an unparenthesized member-access return deduces its declared value type; parentheses can change the result to a reference.

**Required evidence.** Decompose an insert result and a coordinate aggregate by value and reference. Show that only the reference form changes the owner. Create a tuple-like coordinate view with ADL get and type assertions, test a const view, and reject a type mixing base/derived data members. Explain the PDF get return-expression issue; do not silently claim a copying view mutates its owner.

### `19.results_streaming` — Choose callback, dynamic container or output iterator for variable-length results.

A callback consumes results at the producer-selected time; std::apply adapts a tuple to a callable. A vector owns a dynamic homogeneous result and supports many nontrivially copyable or move-only element types subject to each operation's requirements. An output iterator lets callers select their destination. Generation needs an explicit endpoint and bound: an inclusive signed loop can overflow at its maximum. A callback or iterator returning from one thread does not permit mutation of simulation-owned state from another.

**Required evidence.** Generate a bounded half-open list of chunk coordinates into a vector, a back_inserter and a callback. Compare empty/single/negative ranges, reject reversed or excessive ranges, and test a vector of move-only job handles. Adapt an owned tuple with apply and confirm callback arguments. Document when each result is consumed and who owns it afterward.

**Source qualification.** vector is not restricted to trivially copyable types. Mixed base/derived nonstatic members do not qualify for member structured binding. Unparenthesized member-access decltype(auto) returns values in the PDF tuple-like view. Inclusive integer generation can overflow.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 96: RTTI: Run-Time Type Information — stage 35

RIP Tutorial printed pages 536–537; PDF pages 579–580. Read the full body, including examples and remarks.

### `35.rtti_identity` — Distinguish static and dynamic type information without treating type names as protocol IDs.

typeid returns type_info. For a polymorphic glvalue it identifies the most-derived type and evaluates the relevant expression; for other operands it generally reflects static type without evaluating the operand. Top-level cv/ref qualifications are removed for identification. name() is implementation-defined and is unsuitable as a save-format tag. A null pointer dereferenced for a polymorphic typeid operand produces bad_typeid; avoid inventing the same rule for ordinary dereferences elsewhere.

**Required evidence.** Use a polymorphic BaseBlock/GlassBlock hierarchy and a separate nonpolymorphic hierarchy. Assert typeid equality through base references and compare implementation name strings only as observations. Demonstrate a side-effect expression in an unevaluated nonpolymorphic operand, catch bad_typeid for the specified polymorphic null case, and design stable numeric metadata tags instead of saving name().

### `35.rtti_checked_cast` — Use checked casts with explicit failure handling and access requirements.

dynamic_cast can perform checked downcasts and cross-casts in appropriate polymorphic hierarchies. A failed pointer cast returns null; a failed reference cast throws bad_cast. Upcasts often need no runtime check. static_cast downcasts require a separate correctness proof. reinterpret_cast does not decode the wire or grant aliasing/lifetime permissions. Casting away const does not permit writing an object originally defined const.

**Required evidence.** Exercise successful/failed pointer and reference casts across two block subtypes, a cross-cast in a public multiple-inheritance example, and a null pointer cast. Compare dispatch through a virtual operation and a tagged variant. Classify four proposed casts in a packet decoder without executing an invalid aliasing or const-write case.

**Source qualification.** reinterpret_cast alone does not reinterpret a wire byte sequence safely or grant type-access/lifetime rights; writing an originally const object after const_cast is undefined.

**Hints.** Conceptual: identify the value, owner and dependent lifetime before choosing an interface. Structural: write one successful case and one boundary or rejected case for each named investigation. Pseudocode: arrange live owners → perform the operation → assert values/types/lifetimes → destroy owners → record the separately analyzed invalid case.

## Chapter 97: Scopes — stage 03

RIP Tutorial printed pages 538–539; PDF pages 581–582. Read the complete body and qualifications.

### `03.scope_shadowing` — Separate declaration scope, object lifetime and shadowing.

Names belong to scopes; objects have storage duration and lifetimes. An inner coordinate with the same spelling can hide an outer name without changing the outer value. Initializers require special care because a newly declared name can already hide the old one. A static local survives block exit although its name is locally scoped. A scope guard ends work at a lifetime boundary, not merely a name lookup boundary.

**Required evidence.** Trace a nested configuration/coordinate example using distinct initialized owners. Add a deliberate shadowed variable with a safe independent initializer, then rename it to improve review. Compare an automatic local and static local across two calls. Classify a self-initialization example without reading an indeterminate value. Submit the exact lookup and lifetime timeline.

### `03.scope_external` — Define shared globals once and distinguish linkage from scope.

A namespace-scope extern declaration normally announces a definition elsewhere; a declaration with an initializer can itself be a definition. The language linkage and one-definition requirements are separate from visibility. Header guards prevent duplicate inclusion in one translation unit, not multiple program definitions. Do not use reserved double-underscore guard names. Immutable configuration passed as a dependency is easier to isolate than mutable globals.

**Required evidence.** Build a configuration header, one definition translation unit and two readers; show each sees the same object address. Compare extern declaration, one definition, and C++17 inline variable. Produce separate missing-definition and duplicate-definition link diagnostics. Repair the PDF reserved guard spelling and stray quote, then replace the mutable global with an explicit constructor dependency.

**Source qualification.** Scope and lifetime are different. extern with an initializer defines an object; header guards do not ensure one definition across translation units. The PDF uses a reserved double-underscore guard and a stray quote.

**Hints.** Conceptual: separate name lookup, candidate selection and resource lifetime. Structural: give every named investigation a positive case and a boundary or rejected case. Pseudocode: create controlled inputs → perform lookup/substitution/ownership operation → assert selected path and valid state → clean up → record invalid variants separately.

## Chapter 99: SFINAE (Substitution Failure Is Not An Error) — stage 42

RIP Tutorial printed pages 542–551; PDF pages 585–594. Read the complete body and qualifications.

### `42.sfinae_immediate` — Remove invalid substitution candidates while preserving hard errors outside the immediate context.

SFINAE concerns substitution into the immediate context of a template interface. A dependent return expression can remove one candidate, leaving another viable overload. Invalid code in the selected function body generally remains a hard error. enable_if exposes a type only when a condition holds; it does not create SFINAE by itself. Matching overloads can still be ambiguous, and normal ranking can prefer a nontemplate without any substitution failure.

**Required evidence.** Write a size helper with a dependent `.size()` return expression plus an array overload; test vector, array and unsupported scalar. Compare enable_if integral selection with a C++20 requires clause. Compile a separate selected-template body with a genuinely unavailable member to show the hard-error boundary. Inspect the PDF negate overload with an int: the exact nontemplate already wins. Inspect string `+= 1`: int can convert to char, so use a truly invalid operation for the body-error experiment.

### `42.sfinae_detection` — Detect expressions with void_t and preserve detected/default types.

void_t maps well-formed argument types to void, letting a partial specialization identify a valid expression. declval forms an unevaluated expression with a specified value category. A detector can expose both whether an operation exists and its result type, with a fallback type when absent. The detected interface must match what the caller actually uses, including constness, reference category and argument types. is_detected utilities remain experimental rather than mandatory C++20 std facilities.

**Required evidence.** Build a has_encode trait for const/nonconst packet encoders, a referenceability trait that rejects void, and a detector returning a chosen fallback type. Assert positive/negative cases and result types; use `typename detector::type` rather than the source's erroneous detector/value syntax. Compare a local C++11 make_void workaround, C++17 std::void_t and C++20 requires-expression results.

### `42.sfinae_pack` — Constrain all/any pack elements with correct empty-pack identities.

An all-of predicate has true identity for an empty pack; any-of has false identity. conjunction and disjunction take trait types, not boolean values. They can short-circuit trait instantiation, while an eager boolean fold has different formation constraints. Choosing a value-level fold or type-level conjunction should follow the failure and instantiation behavior needed by the interface.

**Required evidence.** Implement all_unsigned and any_unsigned through recursive C++11 traits, C++17 conjunction/disjunction and C++20 constraints. Assert empty, one and mixed packs. Include a lazily invalid trait after an already decisive trait to expose short-circuit instantiation. Repair the PDF custom_conditions_v/type confusion.

### `42.sfinae_priority` — Rank fallbacks by viable expression and tag inheritance rather than negating every alternative.

A priority-tag overload can prefer a direct member operation, then a lower-priority operation, then an algorithm fallback. Exact tag matches beat base conversions. A trailing decltype only checks the expression it names: a library algorithm declaration can be callable while its body later rejects the iterator type. Detection of call syntax is not a proof of every semantic precondition.

**Required evidence.** Dispatch a sorting adapter between a member stable_sort, a member sort and a random-access library fallback. Exercise types supporting two, one or no member choices; assert selection counts and results. Add a linked-list input and constrain the fallback to valid iterator requirements. For string conversion, prefer ADL to_string and then stream insertion with explicit rejected unsupported types; compare exact/int/ellipsis ranking.

**Source qualification.** The PDF negate(1) example prefers the exact nontemplate rather than being ambiguous; std::string += 1 is valid via conversion to char. conjunction/disjunction require trait types. Detector examples contain typename/template and ::type mistakes. std::is_detected is not mandated in C++20. Algorithm-call detection does not validate its body/iterator requirements.

**Hints.** Conceptual: separate name lookup, candidate selection and resource lifetime. Structural: give every named investigation a positive case and a boundary or rejected case. Pseudocode: create controlled inputs → perform lookup/substitution/ownership operation → assert selected path and valid state → clean up → record invalid variants separately.

## Chapter 100: Side by Side Comparisons of classic C++ examples solved via C++ vs C++11 vs C++14 vs C++17 — stage 63

RIP Tutorial printed pages 552–553; PDF pages 595–596. Read the complete body and qualifications.

### `63.historical_ranges` — Compare indexed, iterator and range loops in their actual standard modes.

An index loop needs random access and an accurate half-open bound. Iterator traversal handles more containers but still needs valid iterators. A range for with auto& mutates elements; auto copies them. C++11 range for evaluates its range and obtains begin/end of a common type; C++17 permits a distinct sentinel compatible with the iterator comparison. Range for does not make iterator invalidation or a dangling range safe.

**Required evidence.** Run equivalent packet-length clearing loops in C++98, C++11, C++14 and C++17 modes; compare empty and nonempty vector results. Add a list to the iterator/range versions and explain why indexing no longer applies. Implement a counted range with a distinct sentinel: reject the C++11/14 form and accept C++17. Compare auto versus auto& and classify mutation-during-traversal invalidation without performing it.

**Source qualification.** An indexed loop does not apply to every sequence container; std::list has no subscript. Range for removes some syntactic errors but retains lifetime/invalidation preconditions.

**Hints.** Conceptual: separate name lookup, candidate selection and resource lifetime. Structural: give every named investigation a positive case and a boundary or rejected case. Pseudocode: create controlled inputs → perform lookup/substitution/ownership operation → assert selected path and valid state → clean up → record invalid variants separately.

## Chapter 101: Singleton Design Pattern — stage 38

RIP Tutorial printed pages 554–557; PDF pages 597–600. Read the complete body and qualifications.

### `38.singleton_access` — Compare process-wide singleton access with injected ownership and lazy construction.

A function-local static can provide one object and one global access route, with copy/move operations restricted. Since C++11 its initialization is synchronized; if construction throws, a later call may retry. This protects initialization, not the mutable operations of the object. Recursive reentry during initialization is not a supported construction pattern. One simulation-owned world per Server can meet the project's requirement without forbidding two isolated Server instances in tests.

**Required evidence.** Implement a local-static immutable registry with deleted copying, count construction across joined callers, and compare it with two explicitly constructed/injected registries. Inject a first-construction exception and prove a later retry succeeds. Analyze unsynchronized mutable operations and recursive initialization; do not execute data races or recursive undefined behavior.

### `38.singleton_subtypes` — Select platform implementations without confusing selection with safe shared state.

A base interface can return one platform-derived static instance. Conditional compilation selects what is built, and must use valid macro conditions. Global access to a virtual interface still hides dependencies from callers. A factory supplying an owned implementation is another option and permits deterministic testing.

**Required evidence.** Create Linux and fake platform adapters for the clock or file interface. Test the fake through dependency injection and compile the Linux selector. Repair the source #elif assignment syntax and non-void empty method body. List what is selected at compile time and what dispatches at runtime; compare singleton access with a factory argument.

### `38.singleton_shutdown` — Plan static teardown and shared lifetime without resurrecting destroyed access state.

Static destruction order can expose dependencies between separately initialized objects. A returned shared_ptr copy may keep its pointee alive beyond destruction of the accessor's static shared_ptr, but calling the accessor after that static handle is destroyed is not safe. Shared ownership is not a universal cure for teardown. Explicitly shutting down a Server while its dependencies are alive gives a reviewable ordering and allows resource-error reporting before destructors.

**Required evidence.** Build an explicitly owned server/registry/log lifetime trace and a held shared handle trace. Compare both to a static-destructor callback design on paper. Prove that last-owner cleanup happens after the last valid handle release, then show why accessor reentry after destruction is invalid. Document whether shutdown drops jobs or drains them, and test the explicit shutdown order.

**Source qualification.** Thread-safe static initialization is not thread-safe access to mutable state. shared_ptr copies extend pointee lifetime but do not permit reentering an accessor whose static handle has been destroyed. The platform selector contains an invalid #elif assignment.

**Hints.** Conceptual: separate name lookup, candidate selection and resource lifetime. Structural: give every named investigation a positive case and a boundary or rejected case. Pseudocode: create controlled inputs → perform lookup/substitution/ownership operation → assert selected path and valid state → clean up → record invalid variants separately.

## Chapter 102: Smart Pointers — stage 16

RIP Tutorial printed pages 558–571; PDF pages 601–614. Read the complete body and qualifications.

### `16.smart_unique` — Choose scalar/array unique owners and explicit transfer without size guarantees.

unique_ptr owns a resource with a deleter stored as part of its type. Moving normally empties the source and transfers responsibility; release hands responsibility back to the caller, while reset disposes the prior resource. Array specialization uses delete[] and subscripting; it does not track the length. make_unique is C++14. An empty deleter can enable storage optimization, but no universal handle-size or zero-cost promise follows from the interface.

**Required evidence.** Use an instrumented scalar and array owner, move into a factory result and function parameter, and count cleanup on reset/release/re-adoption. Verify moved-from null before any dereference. Compare empty functor versus function-pointer custom deleter sizes as implementation observations. Record an allocation-failure boundary and explain why vector provides a length whereas unique_ptr<T[]> does not.

### `16.smart_shared` — Distinguish stored pointer from shared control-block ownership and aliasing.

shared_ptr copies share one ownership control block; constructing independent owners from the same raw pointer can double-delete. An aliasing constructor stores a subobject pointer while sharing another object's ownership. The stored pointer alone does not identify the control block. C++17 supports shared_ptr<T[]>; C++20 adds make_shared array forms. make_shared can combine object/control-block allocation, and a weak owner may keep that allocation alive after the object is destroyed.

**Required evidence.** Trace an alias to a coordinate member after resetting the original owner; count object destruction only after the last owning alias ends. Test shared arrays and a C++20 make_shared<int[]>(count) without hardcoded allocation-count assumptions. Analyze independent-control-block double deletion without running it. Repair the source array aliasing constructor argument order and access (`r->data()`). Compare use_count only at controlled single-threaded points.

### `16.smart_weak` — Promote weak observers atomically to temporary owning handles and break cycles.

weak_ptr observes a control block without keeping its object alive. lock attempts to obtain a shared owner; retaining the returned owner secures that object lifetime for the operation. Testing expired first is not a replacement for lock because another owner may disappear between operations. A parent/child graph often needs weak back-edges to avoid ownership cycles. Lifetime safety from lock does not synchronize writes to the object.

**Required evidence.** Build a two-node ownership graph with a weak parent, count cleanup when the root ends, and test lock success/failure before/after the last owner. Compare it to a shared cycle in analysis and then break that cycle deliberately before test teardown. Distinguish object destruction from eventual control-block deallocation and propose stable IDs for simulation-owned players.

### `16.smart_custom` — Match C API release routines with nonthrowing custom deleters.

A C API can require fclose, free or a specific library release function rather than delete. Store that matching action in an owner immediately after successful acquisition. A function-pointer deleter needs a valid initialized function; an empty functor can encode it in the type, including a C++17 auto non-type template parameter. Cleanup errors such as fclose failures may need an explicit close operation because a destructor should not throw.

**Required evidence.** Wrap a temporary FILE using a custom fclose deleter and a mock C resource with a counted release routine. Test acquisition failure, move, exception unwinding and explicit close error reporting. Compare a function pointer and empty functor; do not assert fixed size or universal zero overhead. Keep shared_ptr deleter type erasure distinct from shared ownership justification.

### `16.smart_self_cast` — Share an existing control block for self handles and pointer casts.

enable_shared_from_this relies on a correctly established, accessible ownership relationship. Before that relationship exists, shared_from_this cannot produce the intended owner; in C++17 and later it throws bad_weak_ptr, not bad_alloc. weak_from_this provides a weak observation. Pointer-cast helper functions preserve the original control block, whereas constructing shared_ptr from a cast raw get() pointer does not. Cast validity and object mutation restrictions still apply.

**Required evidence.** Create a publicly derived shared session object through make_shared, compare ownership relationships of shared_from_this and the original handle, and test bad_weak_ptr on a stack object and during construction. Exercise successful and failed dynamic_pointer_cast and an alias-preserving static_pointer_cast. Analyze invalid const/reinterpret uses without executing them. Explain why obtaining a self owner can prolong disconnect cleanup.

### `16.smart_value` — Build deep-copy ownership with explicit empty and exception guarantees.

A value-like owner copies the pointee rather than sharing it. Pimpl can hide the pointee implementation while maintaining value semantics. A clone strategy can preserve derived dynamic type. Copying into an existing pointee may provide a weaker guarantee than first cloning then swapping; document which guarantee is offered. Avoid altering inherited pointer-access names in a way that breaks the cloning implementation; composition is often simpler.

**Required evidence.** Implement a small composition-based ValueOwner over unique_ptr, including empty state, deep copy, move, self-assignment and clone failure. Assert copied state is independent and a failed replacement leaves the old value intact. Extend the copier for polymorphic blocks and prove no slicing. Review the source value_ptr get()/clone name-hiding inconsistency and assignment guarantees instead of copying it blindly.

### `16.smart_historical` — Compare auto_ptr copy-as-transfer with modern move ownership.

auto_ptr was deprecated in C++11 and removed from the standard library in C++17. Some libraries retain extensions, so availability under a recent compiler is not a standard guarantee. Its copy-like transfer conflicted with normal value/container expectations. A C++03 companion experiment can document that behavior, while the server uses explicit moves of unique_ptr.

**Required evidence.** Write a C++03 ownership-transfer timeline or run a capability-checked historical experiment, then implement the same ownership operation with C++11 unique_ptr and an explicit move. Do not dereference the emptied source in either version. Explain why unavailable historical facilities are unsupported executable evidence and require analysis instead.

**Source qualification.** shared_from_this without ownership throws bad_weak_ptr since C++17, not bad_alloc. C++20 make_shared supports arrays. A custom-deleter unique_ptr has no standard fixed-size/zero-overhead guarantee. PDF shared-array alias constructor is reversed and uses r.data() instead of r->data(); value_ptr hides get() inconsistently.

**Hints.** Conceptual: separate name lookup, candidate selection and resource lifetime. Structural: give every named investigation a positive case and a boundary or rejected case. Pseudocode: create controlled inputs → perform lookup/substitution/ownership operation → assert selected path and valid state → clean up → record invalid variants separately.


## Chapter 103: Sorting — stage 32a

RIP Tutorial printed pages 572–578; PDF pages 615–621. Read the complete body and qualifications.

### `32a.sort_comparators` — Implement strict weak ordering through operators, functors, functions and lambdas.

A comparator asks whether one value precedes another; it must not report that a value precedes itself. Equivalence means neither direction compares less, which need not equal operator==. operator< supplies a reusable type ordering; a separate function, functor or lambda can supply a context-specific ranking. descending order and reverse iteration affect which sequence is produced. Floating NaNs need a stated handling policy because ordinary less-than over them can break the required ordering relation.

**Required evidence.** Rank players by descending score then ascending stable name using operator<, a function, a functor and a lambda. Compare empty, singleton, duplicate and tied records; assert irreflexivity, asymmetry, transitivity and equivalence transitivity over a generated bounded set. Add an explicit nonfinite-score rejection or total-order policy. Explain why <= is an invalid comparator and why mutable external ranking state can invalidate the ordering during a sort.

### `32a.sort_container` — Select library sorting from iterator requirements and stability guarantees.

std::sort requires random-access iterators and does not preserve the input order of equivalent records. stable_sort offers stability on suitable random-access ranges. list and forward_list offer member sort operations adapted to their linked structure. Raw arrays use pointer or begin/end ranges; the extent is lost when a raw array decays to a function parameter. Splicing a list subrange into a temporary for sorting needs valid boundaries and compatible allocators.

**Required evidence.** Apply the same comparator to vector, deque, std::array, a raw array, list and forward_list using their correct algorithms. Test a half-open subrange and assert untouched values outside it. Compare stable and unstable guarantees without demanding an unstable implementation change equivalent order. Repair the PDF sublist variable mismatch and document splice iterator/allocator requirements.

### `32a.sort_maps` — Distinguish ordered map insertion from sorting a sequence and preserve duplicate keys deliberately.

map iteration follows its key comparator, not insertion order or mapped-value order. Comparator-equivalent keys cannot coexist in map; multimap can retain them. A map used as a scoreboard can silently lose a player if score alone is the unique key. A tie-breaking composite key or a multimap makes the intended duplicate policy visible.

**Required evidence.** Insert two players with the same score into a map and a multimap with descending comparator. Check insertion success and retained record count, then use a composite score/name key to retain both. Compare key order with sorting by mapped player attributes and explain when a sorted vector is the better snapshot.

**Source qualification.** std::sort needs random-access iterators and strict weak ordering; a simple floating less-than is not sufficient when NaNs are admitted. Map key equivalence can discard records. The sublist snippet mixes mylist/list identifiers.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 104: Special Member Functions — stage 15

RIP Tutorial printed pages 579–586; PDF pages 622–629. Read the complete body and qualifications.

### `15.special_destructor` — Choose virtual public or protected nonvirtual destruction from allowed ownership operations.

Deleting an ordinary derived object through a base owner needs a suitable virtual base destructor. A protected nonvirtual destructor restricts outside destruction through that base interface but does not prevent all pointer destruction by derived classes or friends. This ownership question differs from slicing a derived value into a base value. A final class prevents derivation; it does not itself decide an ownership policy. Destruction invokes member/base cleanup in reverse construction order.

**Required evidence.** Count base/member/derived destruction through a unique_ptr<Base> with a virtual destructor. Create a protected nonvirtual mixin and a permitted derived destruction path, plus a separate rejected outside delete. Show slicing as an independent value-copy case. Add a final class rejected-derivation example and document the exact lifetime order during exception unwinding.

### `15.special_generation` — Investigate implicit/deleted/defaulted copy, move and default construction.

User-declared special members affect which other special members are implicitly declared and whether they are deleted. A user-declared destructor suppresses implicit move declaration; an rvalue can still bind to a copy constructor. Therefore is_move_constructible does not prove that a distinct move constructor runs. A declared move operation affects implicit copying. A user-declared constructor suppresses implicit default construction; a constructor with all defaulted arguments can serve as a default constructor. is_default_constructible tests accessibility as well as syntax.

**Required evidence.** Build a small matrix of no-special-member, destructor-only, move-only, explicit-copy/move and unique_ptr-member types. Assert constructibility/assignability traits and count the actual selected operations for lvalue/rvalue arguments. Compare `C c;`, `C c{}` and the valid function declaration `C c();`. Exercise defaulted/deleted/private default constructors and accessible/inaccessible/deleted destructors without calling invalid ones.

### `15.special_copy_swap` — Preserve old state when replacement construction fails and qualify copy-and-swap guarantees.

Deleting old storage before allocating replacement can leave an invalid owner if allocation throws. First constructing a replacement and then committing through a nonthrowing swap can provide the strong guarantee. Copy-and-swap reuses copy construction but can allocate even for self-assignment and may sacrifice buffer reuse. The guarantee depends on both copy construction and swap behavior; declaring noexcept without meeting it does not create exception safety.

**Required evidence.** Implement a named buffer owner and inject failure while creating its replacement. Assert unchanged old bytes and balanced resource counts, then test successful copy, move, self-copy and the documented self-move policy. Show ADL swap selection and its noexcept condition. Compare copy-and-swap with reuse of an existing vector/string rather than requiring manual ownership everywhere.

**Source qualification.** Protected destruction does not mean an object can never be destroyed through any pointer; access depends on context. C c() declares a function rather than being intrinsically a syntax error. is_move_constructible can be true because of copying. Empty user-provided and defaulted constructors can have different initialization effects.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 105: Standard Library Algorithms — stage 32

RIP Tutorial printed pages 587–597; PDF pages 630–640. Read the complete body and qualifications.

### `32.alg_for_each` — Consume each half-open element and recover callable state correctly.

for_each visits each element of a valid half-open range. A callable passed by value can hold its own state; inspect the returned callable if that is where accumulation occurs, or pass a deliberate reference wrapper. Input iterators do not generally support subtraction or last-1, so the source's arithmetic descriptions must be read as element counts rather than required iterator operations.

**Required evidence.** Count visits to player records with a stateful callable and with ref; assert empty and nonempty counts and distinguish copied state from original state. Repeat over a non-random-access range, and explain why dereferencing end or writing last-1 is not a generic traversal strategy.

### `32.alg_permutation` — Enumerate bounded lexicographic permutations and understand the final reset.

next_permutation advances to a lexicographically greater arrangement under a comparator, returning true when one exists. On reaching the last arrangement it resets to the first and returns false. Starting from a sorted range enumerates every distinct permutation; duplicate values reduce the number of distinct sequences. Factorial growth makes this suitable only for tiny schedule/model-check experiments.

**Required evidence.** Enumerate all orderings of three distinct mock events from sorted input, then repeat with duplicate event keys. Verify the result count, lexicographic order and final reset. Test empty/singleton sequences, an initially unsorted range and a reverse comparator; document which complete enumeration claim no longer applies when the start is unsorted.

### `32.alg_accumulate` — Select the accumulator type and bound arithmetic independently of element type.

accumulate folds left starting with its init value; that argument determines the accumulator type. An int initializer can overflow even when an element or desired result type is wider. A custom operation can assemble a bounded decimal field but must validate digits and multiplication/addition bounds. Empty input returns init. The PDF equivalent loop compares the wrong iterator, so it is not an executable model.

**Required evidence.** Accumulate seeded packet lengths with an explicitly wide unsigned initial value, test empty and nonempty ranges, and separately reject sums exceeding a stated application limit. Convert a bounded sequence of decimal digits with a checked fold, including invalid digits and overflow rejection. Explain why reduce with reordering would need stronger operation assumptions than this ordered fold.

### `32.alg_find_count` — Handle find/find_if sentinels and count/count_if predicates across boundaries.

find and find_if return the first matching iterator or end. Never dereference a missing result or decrement end unless the range is known nonempty and the iterator category permits it. count/count_if report a difference_type count. A remainder test for odd values must handle negative inputs: nonzero remainder works, equality to positive one does not. A named predicate, functor and lambda can encode the same selection contract.

**Required evidence.** Find the first repeated player ID and a predicate-selected slow connection; test empty/no/first/last match and verify iterator positions. Count exact and predicate matches using function/functor/lambda forms. Include -3,-2,0,2,3 and repair the source odd test. Preserve counts for duplicates and distinguish count from whether any match exists.

### `32.alg_minimum` — Find a minimum without treating an empty result as an element.

min_element returns end for an empty range and otherwise a minimum under its comparator. Equivalent minima select the first minimum for the ordinary sequential overload. A comparison on score alone may intentionally treat distinct players as equivalent; a deterministic reporting policy can add a stable tie-breaker.

**Required evidence.** Select the lowest latency record from empty, singleton, tied and reordered inputs. Check end before dereferencing and compare a score-only comparator with a score/name comparator. Record expected comparison counts for small ranges without relying on a particular optimized implementation beyond the documented contract.

### `32.alg_quantiles` — Use nth_element partitioning with an explicit median and complexity policy.

nth_element places the selected position as it would occur in a fully ordered range and partitions around it; the two sides need not be sorted. For ordinary overloads its complexity is linear on average, not a worst-case universal promise. Lower median, upper median and average-of-two are different policies for even cardinality. With zero-based indexing, n/2 gives the upper middle for an even count, contrary to the PDF's lower-middle prose. Quantile positions require checked bounds, especially p=1.

**Required evidence.** Compute upper and lower medians from seeded latency samples, compare with a sorted oracle, and assert the partition relation while allowing arbitrary within-partition order. Test empty, odd/even, duplicates and one element. State and implement the quantile endpoint policy for p=0 and p=1; reject invalid p and avoid integer overflow when averaging central values.

**Source qualification.** The accumulate model compares first while incrementing it. i%2==1 misses negative odd values. nth_element ordinary complexity is average linear; n/2 chooses upper middle for even n, inconsistent with lower-middle prose. Not-found/empty iterators cannot be dereferenced.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 106: static_assert — stage 39

RIP Tutorial printed pages 598–599; PDF pages 641–642. Read the complete body and qualifications.

### `39.static_assert_contract` — Use compile-time assertions for constants and types without confusing them with candidate constraints.

static_assert checks a constant condition during translation, including optimized builds with NDEBUG. Its message was required before C++17; C++20 permits the one-argument form. A failed assertion inside an instantiated body is a hard diagnostic, not candidate removal by SFINAE. Asserting that a type is integral does not prove that an arithmetic calculation on runtime values is in range. A packing or sizeof assertion can state a platform requirement but does not make native object bytes a portable wire format.

**Required evidence.** Assert chunk dimensions and constant codec bounds, then instantiate a rejected unsupported type with a useful static_assert message. Compare with enable_if/requires fallback selection and with a runtime assert under NDEBUG. Analyze the PDF shift/add multiplier for promoted types and overflow; replace it with checked arithmetic for runtime lengths. Record one platform sizeof requirement explicitly and serialize fields individually instead of copying native layout.

**Source qualification.** static_assert verifies its stated condition, not the range safety of subsequent runtime arithmetic. Assertions do not participate in SFINAE; native layout checks do not establish portable wire encoding.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 107: std::any — stage 38

RIP Tutorial printed pages 600–600; PDF pages 643–643. Read the complete body and qualifications.

### `38.any_metadata` — Use any for copyable open-ended metadata and distinguish value, reference and pointer casts.

any owns one copyable value with erased type, or an empty state. A value any_cast copies the stored value; reference forms refer to it. Wrong checked value/reference casts throw bad_any_cast, while pointer-form casts return null. has_value tells only whether some value exists, not whether it has a particular requested type. The copyable-value requirement means any is not a general owner for arbitrary move-only jobs. A closed variant offers exhaustive known alternatives with different tradeoffs.

**Required evidence.** Store string and numeric diagnostic metadata, mutate through any_cast<string&>, test wrong value/reference casts and null pointer-form results, reset to empty, and count copying. Add a rejected attempt to store unique_ptr directly and compare a variant-based fixed schema. Do not use type-erased metadata names as unversioned persistence records.

**Source qualification.** std::any stores copy-constructible values, not literally every possible C++ type. has_value does not identify the stored type.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 108: std::array — stage 20a

RIP Tutorial printed pages 601–605; PDF pages 644–648. Read the complete body and qualifications.

### `20a.array_initialization` — Retain compile-time extent and distinguish aggregate initialization from observed copy elision.

array<T,N> stores a fixed-size homogeneous sequence with no resizing. Aggregate initialization initializes the elements; omitted scalar elements in a braced initializer are value-initialized, while an uninitialized default local scalar array leaves values unusable. Element copy/move behavior depends on T. In C++17 and later, an array initialized directly from a same-type prvalue can be guaranteed elision, so it is not evidence of a move constructor executing.

**Required evidence.** Create arrays of scalars, nested aggregate coordinates and instrumented class elements using explicit braces and brace elision. Assert extent and omitted-value behavior without reading an uninitialized default array. Compare copy from lvalue, move from xvalue and same-type prvalue initialization; count actual operations rather than labeling all prvalues moves.

### `20a.array_access` — Separate runtime bounds checking from compile-time get bounds and unchecked access.

at throws out_of_range for an invalid runtime index. operator[] requires an in-range index; a C++20 violation is undefined behavior with no promised crash. get<I> requires I<N at compile time, so an out-of-range constant index is ill-formed, not a runtime segmentation example. front/back require a nonempty array. For N=0, data may be null or non-null and must not be dereferenced.

**Required evidence.** Test first/last valid access through at, subscript and get, then catch at(size()). Submit a separately rejected get<N> program. Exercise array<T,0> size/empty/iterator equality without using front/back/data dereference. Compare const/nonconst reference types. Classify unchecked out-of-range access in analysis rather than executing it.

### `20a.array_ranges` — Use size, iterators, data and fill without assuming a C string contract.

array retains its size when passed as its own type, unlike a decayed raw array. Its contiguous data view is useful for the codec while the owner remains alive. A character array is a C string only when an accessible terminator exists within the intended bounds. Range iteration by value copies elements; a reference permits mutation. fill assigns each existing element and does not alter extent.

**Required evidence.** Implement a three-axis transform over array references, compare value and reference loops, fill a light array and verify unchanged size, and pass a span over live data to a consumer. Copy a bounded byte sequence containing embedded zeroes and print by explicit length; separately construct a properly terminated character array for a C-string consumer. Demonstrate an invalidated-lifetime scenario on paper.

**Source qualification.** get<I> with I>=N is ill-formed, not a promised runtime segmentation failure. Out-of-range subscript is undefined. Same-type prvalue initialization can be guaranteed elision rather than a move. data alone does not establish a terminated C string.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 109: std::atomics — stage 50

RIP Tutorial printed pages 606–608; PDF pages 649–651. Read the complete body and qualifications.

### `50.atomic_types` — Qualify atomic type requirements, initialization and specialization capabilities.

Atomic load/store makes operations on that atomic object indivisible; it does not automatically publish unrelated payloads. The primary template has type requirements beyond a casual promise of any type, and atomic objects are not copied or moved as ordinary values. Integral, pointer and C++20 floating-point specializations offer different operations. Fixed-width aliases exist only with their corresponding implementation integer types. is_lock_free is an observed capability; atomicity is not the same as lock freedom.

**Required evidence.** Build initialized atomic bool/integer/pointer and a valid trivially copyable record case, assert deleted copy/move traits, and record lock-free capabilities without requiring them. Compare load/store with fetch_add and pointer increment under valid bounds. Include a C++20 atomic floating-point operation and explain available specialization behavior. Test the joined relaxed counter and publish a separate payload with release/acquire from stage51.

### `50.atomic_joining` — Join every thread and distinguish atomic observation from scheduling progress.

A thread destructor calls terminate if the thread remains joinable, even when its function already returned. The PDF reader spins on an initialized atomic integer with relaxed operations, but comments out the second join; the displayed output is therefore not a complete successful termination guarantee. A busy loop has no portable fairness or deadline proof. If a flag announces ordinary payload data, acquire/release or another synchronization mechanism is required.

**Required evidence.** Repair both joins using scope-bound thread ownership, arrange a controlled writer/reader handshake, and assert the value after synchronization. Compare a relaxed standalone atomic counter with a payload publication flag, draw the happens-before chain, and choose a blocking queue/condition or atomic wait where appropriate. Analyze the unjoined destructor without deliberately terminating the course runner.

**Source qualification.** Unjoined second thread causes terminate at destruction. C++20 adds floating-point atomic specializations and changes default construction; fixed-width aliases are conditional. Lock-free behavior and scheduling fairness are not universal guarantees.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

## Chapter 110: std::forward_list — stage 20a

RIP Tutorial printed pages 609–611; PDF pages 652–654. Read the complete body and qualifications.

### `20a.forward_list_basics` — Model singly linked traversal, before-begin insertion and element lifetime.

forward_list offers forward iteration, not indexing or reverse traversal, and has no size() member. Insert/erase operate after a predecessor; before_begin permits modifying the first link without dereferencing a sentinel. An erased element invalidates its own references/iterators, while unaffected elements remain valid under the stated operations. Locating a predecessor can require linear traversal, so cheap relinking does not mean every position-based operation is constant time. Space/overhead claims depend on allocator and implementation.

**Required evidence.** Build an event list using initializer-list, range, copy and repeated-value construction. Insert/emplace after before_begin and an interior predecessor, then erase/pop safely while retaining an iterator to an unaffected node. Test empty front/pop preconditions in analysis, traverse to count size, and inspect get_allocator/max_size as capabilities rather than allocation promises.

### `20a.forward_list_operations` — Distinguish stable linked operations, consecutive uniqueness and allocator preconditions.

sort and merge operate on linked elements with their comparator; merge requires sorted inputs and compatible allocators. splice_after transfers existing nodes under its position/range/allocator rules. unique removes only consecutive equivalent elements, whereas remove/remove_if scan for a value/predicate. reverse relinks the sequence. assign and clear replace/remove elements and end the affected lifetimes; resize can construct or destroy nodes.

**Required evidence.** Exercise assign, swap, clear, resize, push/emplace_front and insert/erase_after with counted node lifetimes. Sort two lists, merge them and verify duplicates and stable identities; splice a valid subrange with equal allocators and retain references to transferred nodes. Contrast unique before and after sort with remove/remove_if, then reverse and assert final order. Document non-overlap and sortedness preconditions and compare allocation/iteration costs with vector for the server queue.

**Source qualification.** Constant-time relinking does not imply constant-time predecessor search or a universal zero-overhead representation. merge/splice have ordering/allocator/range preconditions. unique removes consecutive duplicates only.

**Hints.** Conceptual: identify the iterator/type/lifetime requirements before using an operation. Structural: compare a valid boundary case with a separately rejected or analyzed invalid case. Pseudocode: construct bounded inputs → perform the operation → inspect result and remaining ownership → compare with an independent simple oracle → clean up.

