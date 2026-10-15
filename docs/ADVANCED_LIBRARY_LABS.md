# Advanced library labs: RIP Tutorial chapters 111–130

This companion is original course instruction based on the frozen RIP Tutorial PDF snapshot. For each chapter, read the cited printed pages (and PDF pages shown in the source ledger), then complete each named exercise in the corresponding stage. The exercise IDs are required evidence in `stages.json`; review IDs require a short explanation in progress. The PDF is a source to critique, not authority when its technical claims conflict with current C++ rules.

## Chapter 111: std::function: To wrap any element that is callable

Source: `cplusplus.pdf`, printed pages 612–618; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

A std::function<R(Args...)> is a type-erased, owning wrapper for a copyable callable with a compatible signature. It is useful at runtime boundaries such as callback registries, but a template parameter usually avoids type erasure and may avoid an indirect call. Empty wrappers must be checked before invocation. The source shows bind and tuple adaptation; lambdas usually make captures and argument flow easier to inspect.

Teaching stage: `38`. Stage application links: none.

**Server connection:** Callback contracts sit at the server’s event and worker-result boundaries. The server implementation can store a runtime callback, while hot generic codec operations can keep static types.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip111.orientation`; review `rip111.orientation.evidence` |
| Simple usage | Wrap a stateless packet callback in std::function<void(PacketView)>; invoke only when populated and show the empty-call failure contract. | `rip111.s002`; review `rip111.s002.evidence` |
| std::function used with std::bind | Bind a server event handler with placeholders; compare the bound argument order with a lambda and document the captured-object lifetime. | `rip111.s003`; review `rip111.s003.evidence` |
| std::function with lambda and std::bind | Implement the same player event with a capture-by-value lambda and a bind expression; test which inputs are fixed and which arrive at call time. | `rip111.s004`; review `rip111.s004.evidence` |
| `function` overhead | Pass a large capturing callable through std::function and a templated comparator; measure allocations and explain why small-object optimization is not guaranteed. | `rip111.s005`; review `rip111.s005.evidence` |
| Binding std::function to a different callable types | Adapt a function pointer, stateful functor, and lambda to one callback signature; identify which conversions preserve state and ownership. | `rip111.s006`; review `rip111.s006.evidence` |
| Storing function arguments in std::tuple | Expand a tuple of packet fields into a typed handler call using index_sequence; test empty, one-field, and mixed-type tuples. | `rip111.s007`; review `rip111.s007.evidence` |

**Source correction / qualification:** std::function owns a copyable callable target; C++20 does not guarantee small-object optimization or allocation-free calls. Allocator-extended constructors were removed in C++17. Capturing raw this does not extend object lifetime; prefer a lambda for new binding code unless bind materially helps.

## Chapter 112: std::integer_sequence

Source: `cplusplus.pdf`, printed pages 619–621; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

std::integer_sequence<T, I...> turns compile-time integer values into a pack. std::index_sequence is the positional form most often used to expand tuple-like objects. This is a compile-time tool, not a runtime list. If expansion has side effects, choose an expression context with a specified sequencing rule; do not infer order merely from “pack expansion.”

Teaching stage: `43`. Stage application links: none.

**Server connection:** Index sequences are a companion metaprogramming lab for expanding fixed packet-field tuples. The wire codec itself still writes fields explicitly so protocol order remains visible.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain why index sequences turn compile-time positions into a parameter pack, and identify the C++14 library facility that provides them. | `rip112.s001`; review `rip112.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip112.orientation`; review `rip112.orientation.evidence` |
| Turn a std::tuple into function parameters | Write tuple_apply for a small tuple-like value using tuple_size, get<I>, and make_index_sequence; verify zero and heterogeneous arity. | `rip112.s003`; review `rip112.s003.evidence` |
| Create a parameter pack consisting of integers | Generate an integer_sequence for a bounded chunk-column count and transform every value by a compile-time offset; reject a negative count. | `rip112.s004`; review `rip112.s004.evidence` |
| Turn a sequence of indices into copies of an element | Expand indices into repeated construction of a tiny test value; make side-effect order explicit and verify copy/move counts. | `rip112.s005`; review `rip112.s005.evidence` |

**Source correction / qualification:** std::integer_sequence and index_sequence are C++14 facilities. Pack expansion does not universally impose evaluation order; use a sequencing context where order matters. make_integer_sequence requires a nonnegative count.

## Chapter 113: std::iomanip

Source: `cplusplus.pdf`, printed pages 622–624; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

iomanip manipulators configure formatted streams. Width, fill, precision, alignment, base, and float formatting affect human-readable output. The stream retains some settings; width is a one-field setting for ordinary formatted output. These facilities are useful for logs and inspection, but wire formats need explicit byte encoders so locale, width, and flags cannot change protocol bytes.

Teaching stage: `59a`. Stage application links: none.

**Server connection:** Use manipulators only in diagnostics and progress reports. The server’s protocol and persistence bytes come from explicit endian-aware codecs, never formatted streams.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip113.orientation`; review `rip113.orientation.evidence` |
| std::setw | Format a diagnostic table with setw and left/right alignment; demonstrate that field width is consumed by the next applicable formatted insertion. | `rip113.s002`; review `rip113.s002.evidence` |
| std::setprecision | Print a floating-point position under default, fixed, and scientific modes; distinguish significant-digit precision from digits after the decimal point. | `rip113.s003`; review `rip113.s003.evidence` |
| std::setfill | Use setfill with a width to align signed coordinates; show the fill character persists while width is reset after the field. | `rip113.s004`; review `rip113.s004.evidence` |
| std::setiosflags | Apply basefield and floatfield masks, then reset selected flags; compare the output before and after without confusing stream formatting with wire encoding. | `rip113.s005`; review `rip113.s005.evidence` |

**Source correction / qualification:** Stream formatting is stateful. setw sets width for the next applicable formatted insertion and is commonly reset by that operation; precision meaning depends on floatfield. Never serialize protocol bytes through locale-sensitive iostream formatting.

## Chapter 114: std::map

Source: `cplusplus.pdf`, printed pages 625–633; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

map and multimap maintain sorted keys according to a comparator; map has at most one comparator-equivalent key, while multimap preserves equivalent-key entries. operator[] inserts on a miss, so lookup-only paths should use find or at. For unordered_map, lookup is average constant-time with linear worst case. A comparator must be a strict weak ordering. The PDF’s initializer-list comma explanation is wrong: commas separate initializer-list elements; the comma operator does not make the left duplicate overwrite the right.

Teaching stage: `20a`. Stage application links: `32`.

**Server connection:** Ordered maps are useful when the server needs deterministic key traversal; unordered maps suit exact-key indexes. The lab compares player/session and chunk-coordinate indexes under their actual ordering and duplicate requirements.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Remarks | Contrast map and multimap ordering, uniqueness, comparator equivalence, and operation complexity; correct the source claim that comma expressions overwrite duplicate initializer entries. | `rip114.s001`; review `rip114.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip114.orientation`; review `rip114.orientation.evidence` |
| Accessing elements | Use find/contains-equivalent C++20 lookup and at for read-only access; show that operator[] inserts a missing key and value-initializes the mapped value. | `rip114.s003`; review `rip114.s003.evidence` |
| Initializing a std::map or std::multimap | Initialize map and multimap from brace pairs with duplicate keys; observe that map keeps one equivalent key and multimap keeps both, without relying on an unspecified winner. | `rip114.s004`; review `rip114.s004.evidence` |
| Deleting elements | Erase by iterator, key, and range; record the returned iterator behavior and distinguish one-key erasure from all equivalent keys. | `rip114.s005`; review `rip114.s005.evidence` |
| Inserting elements | Insert and try_emplace packet counts without default construction; compare insertion with assignment for an existing key. | `rip114.s006`; review `rip114.s006.evidence` |
| Iterating over std::map or std::multimap | Iterate forward and reverse through an ordered registry and state the ordering invariant supplied by the comparator. | `rip114.s007`; review `rip114.s007.evidence` |
| Searching in std::map or in std::multimap | Use lower_bound, upper_bound, and equal_range to query all player records under an equivalent key. | `rip114.s008`; review `rip114.s008.evidence` |
| Checking number of elements | Check size, empty, and count for map versus multimap; distinguish logarithmic lookup from constant-time size reporting. | `rip114.s009`; review `rip114.s009.evidence` |
| Types of Maps | Choose ordered, multi-key, and hashed maps for three server queries; state ordering, duplicate, and complexity requirements for each. | `rip114.s010`; review `rip114.s010.evidence` |
| Regular Map | Use std::map as a sorted unique-key player registry; test replacement and logarithmic lookup semantics. | `rip114.s011`; review `rip114.s011.evidence` |
| Multi-Map | Use std::multimap to retain repeated event values under one key; enumerate and erase the full equivalent-key range. | `rip114.s012`; review `rip114.s012.evidence` |
| Hash-Map (Unordered Map) | Use std::unordered_map for an exact-key cache; test equality/hash consistency and document average versus worst-case lookup. | `rip114.s013`; review `rip114.s013.evidence` |
| Creating std::map with user-defined types as key | Build a map keyed by a coordinate struct with an explicit lexicographic comparator and verify equivalent coordinates. | `rip114.s014`; review `rip114.s014.evidence` |
| Strict Weak Ordering | Analyze a <= comparator as a counterexample on raw values only; do not instantiate std::map, sort, or another ordered algorithm with a comparator that violates strict weak ordering. Then test the repaired comparator on finite triples. | `rip114.s015`; review `rip114.s015.evidence` |

**Source correction / qualification:** The PDF claim that comma expressions make the right initializer overwrite the left is false: the comma operator is not the separator behavior of a braced initializer list. Duplicate-key map initialization must not assume which equivalent entry survives. map comparator equivalence is !comp(a,b)&&!comp(b,a); unordered lookup is average constant time with linear worst case.

## Chapter 115: std::optional

Source: `cplusplus.pdf`, printed pages 634–637; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

optional<T> represents either no T or an engaged T. It is useful when absence is a normal result, such as a missing cache entry. It is not a rich error type: add an error channel if callers must distinguish several failure reasons. Test engagement before dereferencing; value() reports an empty state by exception. value_or evaluates its fallback expression eagerly.

Teaching stage: `17`. Stage application links: `26`.

**Server connection:** Optional results model ordinary absence in lookups such as “player not found” or “no cached chunk.” Parser errors with distinct causes should retain an explicit error channel.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip115.orientation`; review `rip115.orientation.evidence` |
| Introduction | Model a failed block lookup as optional<BlockState>; show that an engaged air block differs from absence. | `rip115.s002`; review `rip115.s002.evidence` |
| Other approaches to optional | Compare optional with pointer, sentinel, and pair<bool,T> for a chunk lookup; state which forms express ownership and which need an out-of-band convention. | `rip115.s003`; review `rip115.s003.evidence` |
| Optional vs Pointer | Use optional for a non-owning cache lookup without confusing nullptr with an engaged null pointer; document pointee lifetime. | `rip115.s004`; review `rip115.s004.evidence` |
| Optional vs Sentinel | Choose a sentinel only where the value domain excludes it; test the boundary value to show when the convention breaks. | `rip115.s005`; review `rip115.s005.evidence` |
| Optional vs std::pair<bool, T> | Replace pair<bool,Block> with optional<Block>; simplify construction and inspect the cost/clarity tradeoff. | `rip115.s006`; review `rip115.s006.evidence` |
| Using optionals to represent the absence of a value | Return nullopt for an absent player and a value for a present player; ensure value initialization does not invent a player. | `rip115.s007`; review `rip115.s007.evidence` |
| Using optionals to represent the failure of a function | Return optional<Result> from a parse operation and distinguish “no result” from an exceptional system failure. | `rip115.s008`; review `rip115.s008.evidence` |
| optional as return value | Implement a chunk lookup API returning optional<T>; test hit, miss, and propagation through a caller. | `rip115.s009`; review `rip115.s009.evidence` |
| value_or | Use value_or for a display default, then demonstrate that its fallback expression is evaluated eagerly and that it returns a value. | `rip115.s010`; review `rip115.s010.evidence` |

**Source correction / qualification:** std::optional is C++17 and represents presence, not a full error channel. value() can throw; dereference requires engagement. value_or evaluates its argument eagerly and returns a value.

## Chapter 116: std::pair

Source: `cplusplus.pdf`, printed pages 638–639; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

pair<A,B> is a compact product of two values, with first and second members and lexicographic comparison. It is suitable for local transport of two related results; if the pair has domain meaning, a named type makes the interface clearer. In C++20, comparison follows the component comparisons available to the pair.

Teaching stage: `20a`. Stage application links: none.

**Server connection:** Pairs are useful in local algorithms for coordinates and key/value transport, but stable server interfaces promote recurring concepts to named types such as ChunkPos.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip116.orientation`; review `rip116.orientation.evidence` |
| Creating a Pair and accessing the elements | Create a pair of chunk coordinates and access both fields; use structured bindings only as a local convenience, not as a named domain type replacement. | `rip116.s002`; review `rip116.s002.evidence` |
| Compare operators | Compare pairs lexicographically and test that the first differing component decides ordering; use a C++20 ordering test when component types support it. | `rip116.s003`; review `rip116.s003.evidence` |

**Source correction / qualification:** The section-specific work above treats the examples as illustrations and checks their stated preconditions.

## Chapter 117: std::set and std::multiset

Source: `cplusplus.pdf`, printed pages 640–646; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

set and multiset are ordered associative containers. set stores at most one comparator-equivalent key; multiset retains duplicates. Their iterators expose keys as const because changing an ordered key in place could break the tree invariant. Use find/bounds for lookup, and use unordered containers when ordering is not needed and hash semantics suit the workload.

Teaching stage: `32a`. Stage application links: none.

**Server connection:** Use sets for unique sorted identifiers and multisets only where repeated keys have a defined meaning. The lab compares these guarantees with player ranking and event collections.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain ordered unique set versus duplicate-preserving multiset and comparator-defined equivalence. | `rip117.s001`; review `rip117.s001.evidence` |
| Remarks | Choose set, multiset, or unordered_set for a block registry; state order, duplicate, and hash requirements. | `rip117.s002`; review `rip117.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip117.orientation`; review `rip117.orientation.evidence` |
| Inserting values in a set | Insert duplicate player UUID strings into set and multiset; verify uniqueness versus multiplicity. | `rip117.s004`; review `rip117.s004.evidence` |
| Inserting values in a multiset | Insert repeated event ticks into a multiset and use equal_range to enumerate all matches. | `rip117.s005`; review `rip117.s005.evidence` |
| Changing the default sort of a set | Change the ordering of a coordinate set with an explicit comparator while keeping the comparator a strict weak ordering. | `rip117.s006`; review `rip117.s006.evidence` |
| Default sort | Use the default order for numeric chunk coordinates and verify sorted traversal. | `rip117.s007`; review `rip117.s007.evidence` |
| Custom sort | Create a callable comparator type and prove its ordering is independent of insertion order. | `rip117.s008`; review `rip117.s008.evidence` |
| Lambda sort | Use a stateless lambda comparator where the set type can name it; test equivalent keys. | `rip117.s009`; review `rip117.s009.evidence` |
| Other sort options | Compare comparator structs, function pointers, and lambda closure types; explain which can carry runtime state. | `rip117.s010`; review `rip117.s010.evidence` |
| Searching values in set and multiset | Use find, lower_bound, and equal_range for ordered sets and contrast the available operations with unordered lookup. | `rip117.s011`; review `rip117.s011.evidence` |
| Deleting values from a set | Erase one iterator, one key, and an equal-key range; verify the distinct effects on a multiset. | `rip117.s012`; review `rip117.s012.evidence` |

**Source correction / qualification:** set/multiset uniqueness is based on comparator equivalence, not operator==. Comparator must impose a strict weak ordering.

## Chapter 118: std::string

Source: `cplusplus.pdf`, printed pages 647–663; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

std::string owns a sequence of char code units. In a UTF-8 application those units are bytes, so size(), indexing, substr(), and lexicographic comparison operate on bytes rather than Unicode grapheme clusters. string_view provides a borrowed read-only view: its backing storage must remain alive and unchanged for as long as the view is used. Validate UTF-8 at boundaries; conversion and normalization are explicit tasks.

Teaching stage: `08`. Stage application links: `14a`, `59a`.

**Server connection:** The protocol has bounded strings for names, hosts, chat, and status text. Its parser validates lengths and UTF-8 before retaining text; string_view is a borrowed parsing view and must not escape the owner’s lifetime.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain that std::string stores char code units (often UTF-8 bytes by application convention), not Unicode characters; compare size in bytes with decoded scalar count. | `rip118.s001`; review `rip118.s001.evidence` |
| Syntax | Identify the string aliases and constructors used by the codec; state which operations preserve embedded NUL bytes. | `rip118.s002`; review `rip118.s002.evidence` |
| Remarks | Contrast owning string with string_view borrowing and record the invalidation/lifetime boundary for a view into a mutable string. | `rip118.s003`; review `rip118.s003.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip118.orientation`; review `rip118.orientation.evidence` |
| Splitting | Split a bounded command line while preserving empty fields and rejecting overlong input; avoid modifying storage through a borrowed view. | `rip118.s005`; review `rip118.s005.evidence` |
| String replacement | Replace a selected command token by position and handle npos/range boundaries explicitly. | `rip118.s006`; review `rip118.s006.evidence` |
| Replace by position | Replace a byte range only after validating the range and show how a Unicode multibyte sequence can make byte positions unsuitable as character positions. | `rip118.s007`; review `rip118.s007.evidence` |
| Replace occurrences of a string with another string | Replace every occurrence using a progress-safe loop; test empty search text so the loop cannot stall. | `rip118.s008`; review `rip118.s008.evidence` |
| Concatenation | Concatenate protocol diagnostic text while reserving capacity once; compare with repeated growth in a small timing exercise. | `rip118.s009`; review `rip118.s009.evidence` |
| Accessing a character | Access one character byte and separately decode UTF-8 for a user-visible character; do not conflate the two. | `rip118.s010`; review `rip118.s010.evidence` |
| operator[](n) | Use operator[] only under a proven index invariant and document the out-of-range precondition. | `rip118.s011`; review `rip118.s011.evidence` |
| at(n) | Use at() for a boundary-checked diagnostic path and handle out_of_range deliberately. | `rip118.s012`; review `rip118.s012.evidence` |
| front() | Guard front() with a nonempty condition; test empty input without invoking its precondition. | `rip118.s013`; review `rip118.s013.evidence` |
| back() | Guard back() with a nonempty condition and test a one-byte string. | `rip118.s014`; review `rip118.s014.evidence` |
| Tokenize | Tokenize a command with quoted text in a state machine; compare with simple delimiter splitting and explain the lost quoting semantics. | `rip118.s015`; review `rip118.s015.evidence` |
| Conversion to (const) char* | Pass c_str() to a C API and test embedded NUL truncation; record which mutations invalidate the pointer. | `rip118.s016`; review `rip118.s016.evidence` |
| Finding character(s) in a string | Find a byte and a substring, handling npos; test case sensitivity and repeated matches. | `rip118.s017`; review `rip118.s017.evidence` |
| Trimming characters at start/end | Trim only a specified ASCII whitespace set; explain why locale/Unicode whitespace needs a different decoder. | `rip118.s018`; review `rip118.s018.evidence` |
| Lexicographical comparison | Compare UTF-8 byte strings lexicographically and explain why byte ordering is not locale collation. | `rip118.s019`; review `rip118.s019.evidence` |
| Conversion to std::wstring | Convert to wchar_t only with a specified encoding conversion; do not assume wchar_t width or encoding is portable. | `rip118.s020`; review `rip118.s020.evidence` |
| Using the std::string_view class | Pass string_view to a read-only packet parser; test that a view cannot outlive or survive mutation of its backing buffer. | `rip118.s021`; review `rip118.s021.evidence` |
| Looping through each character | Iterate bytes for wire parsing and decoded code points for player-visible text; verify both loops have explicit bounds. | `rip118.s022`; review `rip118.s022.evidence` |
| Conversion to integers/floating point types | Parse a decimal field with from_chars and require full consumption; compare stoi partial parsing and exception behavior. | `rip118.s023`; review `rip118.s023.evidence` |
| Converting between character encodings | Validate UTF-8 before accepting chat text; reject overlong, surrogate, truncated, and out-of-range sequences rather than relying on locale conversion. | `rip118.s024`; review `rip118.s024.evidence` |
| Checking if a string is a prefix of another | Check a prefix with starts_with and handle empty prefix; distinguish byte prefix from Unicode-normalized prefix. | `rip118.s025`; review `rip118.s025.evidence` |
| Converting to std::string | Construct an owning string from a view with explicit length; test non-NUL-terminated backing storage. | `rip118.s026`; review `rip118.s026.evidence` |

**Source correction / qualification:** std::string counts char code units, usually bytes, not Unicode characters. string_view borrows. wchar_t encoding/width is platform-dependent; C-string APIs stop at embedded NUL. codecvt facilities described in the source are deprecated since C++17.

## Chapter 119: std::variant

Source: `cplusplus.pdf`, printed pages 664–666; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

variant<Ts...> is a discriminated union: it owns one active alternative and tracks which one. Use get_if/holds_alternative for checked inspection or visit for exhaustive dispatch. It can become valueless_by_exception in some exceptional transitions, so visitors and APIs should account for that state where relevant. It replaces raw-union lifetime bookkeeping for a closed set of alternatives.

Teaching stage: `33`. Stage application links: none.

**Server connection:** Model a closed set of block-edit outcomes with variant and visitor dispatch in the companion lab; server packet/state handling separately uses explicit protocol state machines.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Remarks | Explain variant as a type-safe discriminated union; distinguish it from a raw union and note valueless_by_exception. | `rip119.s001`; review `rip119.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip119.orientation`; review `rip119.orientation.evidence` |
| Basic std::variant use | Model a block edit result as variant<Applied,Rejected>; visit each alternative and ensure every state has a handler. | `rip119.s003`; review `rip119.s003.evidence` |
| Create pseudo-method pointers | Replace a pseudo-method-pointer design with std::visit and an overload set; explain why a variant is closed over its alternatives. | `rip119.s004`; review `rip119.s004.evidence` |
| Constructing a `std::variant` | Construct variants with an explicit alternative when conversion is ambiguous; test get, get_if, holds_alternative, and bad access. | `rip119.s005`; review `rip119.s005.evidence` |

**Source correction / qualification:** std::variant is a C++17 discriminated union and can be valueless_by_exception. Use visitation for closed alternatives; pseudo-method pointers in the source are a dispatch illustration, not a runtime method system.

## Chapter 120: std::vector

Source: `cplusplus.pdf`, printed pages 667–690; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

vector is a contiguous dynamically sized sequence, with size separate from capacity. Appending is amortized constant time, but a reallocation invalidates all pointers/references/iterators to elements. Insertion and erasure can invalidate elements at or after the changed position even without reallocation. vector<bool> may use proxy references rather than bool objects. Bounds, invalidation, and empty cases must be explicit.

Teaching stage: `20a`. Stage application links: `32a`.

**Server connection:** Vectors model contiguous chunk palettes, packet buffers, and player collections in the project. The lab ties each operation to a concrete invalidation rule so stale references cannot survive a reallocation.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain vector contiguous storage, size/capacity, and the vector<bool> proxy exception; choose it for a variable-sized chunk index. | `rip120.s001`; review `rip120.s001.evidence` |
| Remarks | Inspect initializer-list construction and its const-element copying; compare with reserve plus emplace_back for move-only payloads. | `rip120.s002`; review `rip120.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip120.orientation`; review `rip120.orientation.evidence` |
| Initializing a std::vector | Initialize an empty and populated vector with reserve/emplace; verify element count and construction behavior. | `rip120.s004`; review `rip120.s004.evidence` |
| Inserting Elements | Insert at end and middle; record iterator/reference invalidation when capacity changes and when elements shift. | `rip120.s005`; review `rip120.s005.evidence` |
| Iterating Over std::vector | Iterate with range-for, iterator, and index forms; choose one whose bounds are explicit. | `rip120.s006`; review `rip120.s006.evidence` |
| Iterating in the Forward Direction | Walk forward and preserve stable order while collecting selected player IDs. | `rip120.s007`; review `rip120.s007.evidence` |
| Iterating in the Reverse Direction | Walk backward safely when erasing; avoid unsigned underflow at the beginning. | `rip120.s008`; review `rip120.s008.evidence` |
| Enforcing const elements | Expose const access to a block snapshot and show that const vector<T> differs from vector<const T>. | `rip120.s009`; review `rip120.s009.evidence` |
| A Note on Efficiency | Compare repeated growth with a justified reserve; measure allocations rather than assuming reserve always improves a tiny input. | `rip120.s010`; review `rip120.s010.evidence` |
| Accessing Elements | Use at for an untrusted index and operator[] only after a verified range check. | `rip120.s011`; review `rip120.s011.evidence` |
| Index-based access: | Check index against size before operator[]; test zero, last, size, and maximum unsigned inputs. | `rip120.s012`; review `rip120.s012.evidence` |
| Iterators: | Erase through an iterator returned by erase and never reuse the invalidated iterator. | `rip120.s013`; review `rip120.s013.evidence` |
| Using std::vector as a C array | Pass data() to a C-style read-only API with size; handle the empty-vector pointer and lifetime contract. | `rip120.s014`; review `rip120.s014.evidence` |
| Iterator/Pointer Invalidation | Keep an iterator across push_back with and without reallocation and demonstrate exactly when it becomes invalid. | `rip120.s015`; review `rip120.s015.evidence` |
| Deleting Elements | Remove selected blocks without skipping neighbors; use erase-remove or C++20 std::erase_if where appropriate. | `rip120.s016`; review `rip120.s016.evidence` |
| Deleting the last element: | pop_back only after a nonempty check and distinguish removing the last element from returning it. | `rip120.s017`; review `rip120.s017.evidence` |
| Deleting all elements: | clear elements and verify capacity may remain allocated. | `rip120.s018`; review `rip120.s018.evidence` |
| Deleting element by index: | Erase an index only after bounds validation; preserve the returned successor iterator. | `rip120.s019`; review `rip120.s019.evidence` |
| Deleting all elements in a range: | Erase a half-open range and test empty, full, and suffix ranges. | `rip120.s020`; review `rip120.s020.evidence` |
| Deleting elements by value: | Remove all matching values with C++20 std::erase and verify the returned removed count. | `rip120.s021`; review `rip120.s021.evidence` |
| Deleting elements by condition: | Remove values by predicate with erase_if and test a predicate matching none and all. | `rip120.s022`; review `rip120.s022.evidence` |
| Deleting elements by lambda, without creating additional predicate function | Use an inline predicate for block filtering and ensure captured state lifetime covers the algorithm call. | `rip120.s023`; review `rip120.s023.evidence` |
| Deleting elements by condition from a loop: | Erase in a forward loop using the returned iterator rather than incrementing an invalid one. | `rip120.s024`; review `rip120.s024.evidence` |
| Deleting elements by condition from a reverse loop: | Erase in reverse traversal without invalidating the next reverse iterator; test first and last positions. | `rip120.s025`; review `rip120.s025.evidence` |
| Finding an Element in std::vector | Use find_if for the first matching entity and handle end without dereference. | `rip120.s026`; review `rip120.s026.evidence` |
| Converting an array to std::vector | Construct vector from array iterators and preserve exact element count. | `rip120.s027`; review `rip120.s027.evidence` |
| vector: The Exception To So Many, So Many Rules | The Exception To So Many, So Many Rules” from RIP Tutorial chapter 120: Explain vector<bool> proxy references and test why taking bool& from an element is not portable. | `rip120.s028`; review `rip120.s028.evidence` |
| Vector size and capacity | Log size and capacity before and after reserve, append, resize, clear, and shrink_to_fit; treat shrink as nonbinding. | `rip120.s029`; review `rip120.s029.evidence` |
| Concatenating Vectors | Append one vector to another using range insertion; handle self-append safely or reject it explicitly. | `rip120.s030`; review `rip120.s030.evidence` |
| Reducing the Capacity of a Vector | Request reduced capacity with shrink_to_fit and report only observed behavior, not a guarantee. | `rip120.s031`; review `rip120.s031.evidence` |
| Using a Sorted Vector for Fast Element Lookup | Sort a small immutable lookup table and use lower_bound; compare its O(log n) search with a linear scan at tiny sizes. | `rip120.s032`; review `rip120.s032.evidence` |
| Functions Returning Large Vectors | Return a populated vector by value and inspect move/elision behavior without adding a redundant std::move to a local return. | `rip120.s033`; review `rip120.s033.evidence` |
| Find max and min Element and Respective Index in a Vector | Find min/max and their indices while defining tie behavior and empty-range behavior. | `rip120.s034`; review `rip120.s034.evidence` |
| Matrices Using Vectors | Flatten a small row-major matrix into vector storage; test index = row*columns+column and reject ragged input. | `rip120.s035`; review `rip120.s035.evidence` |

**Source correction / qualification:** vector<bool> is a proxy specialization. Reallocation invalidates all element references/pointers/iterators; insert/erase can invalidate from the modification point. reserve/shrink_to_fit details do not guarantee a particular capacity, and shrink_to_fit is nonbinding.

## Chapter 121: Storage class specifiers

Source: `cplusplus.pdf`, printed pages 691–694; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

The chapter’s “storage class” grouping is historical and mixes separate properties. Storage duration describes lifetime; linkage describes whether declarations denote the same entity; type deduction is a separate rule. Modern auto is a placeholder type, not the old storage-class use. register is no longer a storage-class specifier. static and extern meanings depend on declaration context.

Teaching stage: `03`. Stage application links: `65b`.

**Server connection:** Configuration, static registries, and translation-unit declarations exercise storage duration/linkage distinctions. Do not infer thread safety from static storage or mutable members.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Classify storage duration, linkage, and type separately; explain why “storage class specifier” is a historical umbrella. | `rip121.s001`; review `rip121.s001.evidence` |
| Remarks | Identify obsolete source-era descriptions and state current C++20 rules before using them. | `rip121.s002`; review `rip121.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip121.orientation`; review `rip121.orientation.evidence` |
| mutable | Use mutable for a logically-const cache guarded by synchronization; show that mutable does not make concurrent writes safe. | `rip121.s004`; review `rip121.s004.evidence` |
| register | Compile a legacy register example in modern mode and explain that register is obsolete/removed as a storage-class specifier in C++17. | `rip121.s005`; review `rip121.s005.evidence` |
| static | Compare static local initialization, static data members, and namespace-scope internal linkage; state lifetime and initialization boundaries. | `rip121.s006`; review `rip121.s006.evidence` |
| auto | Distinguish the C++11 auto placeholder from its older storage-class meaning; compile a deduction example and reject obsolete source wording. | `rip121.s007`; review `rip121.s007.evidence` |
| extern | Use extern declarations across two translation units and diagnose both a missing definition and duplicate definitions. | `rip121.s008`; review `rip121.s008.evidence` |

**Source correction / qualification:** register is no longer a storage-class specifier in C++17. auto changed from a storage-class specifier to a placeholder type in C++11. Storage duration, linkage, and type are different properties; mutable does not provide synchronization.

## Chapter 122: Stream manipulators

Source: `cplusplus.pdf`, printed pages 695–705; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

Input/output manipulators are small stream operations that alter formatting or extraction behavior. Stream flags can leak between log statements if a helper changes them, so restore state or use a local stream when an API promises isolation. Stream parsing also has fail/eof state. Never use formatted stream output as a binary protocol encoder.

Teaching stage: `59a`. Stage application links: none.

**Server connection:** Structured logs and inspection output can use manipulators; protocol framing and world-save encoding remain explicit binary formats. Parsing user text also needs stream-state checks.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain manipulators as stream operations/configuration and separate human-readable diagnostics from binary packet serialization. | `rip122.s001`; review `rip122.s001.evidence` |
| Remarks | Identify the stateful stream flags and width rules that affect later insertions; restore state at API boundaries when required. | `rip122.s002`; review `rip122.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip122.orientation`; review `rip122.orientation.evidence` |
| Stream manipulators | Implement a small custom manipulator that emits a labeled coordinate and composes with an output stream. | `rip122.s004`; review `rip122.s004.evidence` |
| Output stream manipulators | Format a player table with base, precision, fill, and alignment manipulators; prove the next record is unaffected by one-shot width. | `rip122.s005`; review `rip122.s005.evidence` |
| Input stream manipulators | Parse whitespace-delimited input with skipws/noskipws and a quoted command case; check fail/eof state rather than assuming extraction succeeded. | `rip122.s006`; review `rip122.s006.evidence` |

**Source correction / qualification:** The section-specific work above treats the examples as illustrations and checks their stated preconditions.

## Chapter 123: Templates

Source: `cplusplus.pdf`, printed pages 706–720; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

Templates provide compile-time polymorphism and reusable type-level structure. Function and class templates are instantiated from arguments; partial specialization is available for class and variable templates, not function templates. Forwarding requires a deduced T&& parameter and std::forward. Definitions generally must be visible where implicit instantiation occurs; explicit instantiation can centralize code generation but requires careful declarations and ODR discipline.

Teaching stage: `39`. Stage application links: `40a`, `43`, `44`.

**Server connection:** Generic codecs and bounded containers are natural template applications. Tests should expose deduction and specialization boundaries while preserving the protocol’s concrete field ordering.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain templates as compile-time parameterized declarations and distinguish instantiation from runtime dispatch. | `rip123.s001`; review `rip123.s001.evidence` |
| Syntax | Read a function and class template declaration, identify each parameter kind, and place template definitions where instantiation can see them. | `rip123.s002`; review `rip123.s002.evidence` |
| Remarks | Contrast explicit specialization, overload, and partial specialization; mark PDF-era syntax and claims that changed with later standards. | `rip123.s003`; review `rip123.s003.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip123.orientation`; review `rip123.orientation.evidence` |
| Function Templates | Write a function template for checked coordinate packing and test deduction, explicit arguments, and a type that should be rejected. | `rip123.s005`; review `rip123.s005.evidence` |
| Argument forwarding | Forward an argument through a wrapper with T&& and std::forward; test lvalue/rvalue overload selection and avoid forwarding twice. | `rip123.s006`; review `rip123.s006.evidence` |
| Basic Class Template | Implement a class template for a bounded ring buffer and test two element types with distinct lifetimes. | `rip123.s007`; review `rip123.s007.evidence` |
| Template Specialization | Specialize a codec for one protocol type only when the generic implementation cannot express its invariant; test overload-resolution selection. | `rip123.s008`; review `rip123.s008.evidence` |
| Partial template specialization | Partially specialize a traits class for pointer and array categories; explain why function templates cannot be partially specialized. | `rip123.s009`; review `rip123.s009.evidence` |
| Default template parameter value | Give a default template argument for a reusable queue and override it at one call site. | `rip123.s010`; review `rip123.s010.evidence` |
| Alias template | Create an alias template for a packet callback and compare it with a using alias for one concrete type. | `rip123.s011`; review `rip123.s011.evidence` |
| Template template parameters | Pass a template-template parameter for a container and test the actual template parameter shape expected by the target standard. | `rip123.s012`; review `rip123.s012.evidence` |
| Declaring non-type template arguments with auto | Use an auto non-type template parameter with a structural C++20 value; compile a C++17 version to show the language-version boundary. | `rip123.s013`; review `rip123.s013.evidence` |
| Empty custom deleter for unique_ptr | Use an empty custom deleter for a resource handle; measure sizeof only as implementation evidence and do not promise empty-base optimization. | `rip123.s014`; review `rip123.s014.evidence` |
| Non-type template parameter | Use integral, pointer, and C++20 structural non-type parameters legally; provide a rejected case for a non-structural class value. | `rip123.s015`; review `rip123.s015.evidence` |
| Variadic template data structures | Build a variadic type_list and an indexed tuple-like record; test zero, one, and several types. | `rip123.s016`; review `rip123.s016.evidence` |
| Explicit instantiation | Explicitly instantiate a common codec in one translation unit with extern template declarations elsewhere; inspect link symbols and avoid ODR violations. | `rip123.s017`; review `rip123.s017.evidence` |

**Source correction / qualification:** The source predates C++20 structural class non-type template parameters and current template rules. Partial specialization applies to class and variable templates, not function templates. Empty-base optimization and unique_ptr size are not guaranteed layout facts.

## Chapter 124: The ISO C++ Standard

Source: `cplusplus.pdf`, printed pages 721–727; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

This chapter is a historical survey. ISO publishes standards, while committee working drafts and proposals are different documents. C++98, C++03, C++11, C++14, C++17, C++20, and C++23 are completed editions; this PDF’s claims about C++20 being only a draft are time-relative and now outdated. Standard publication does not imply a particular compiler/library implements every feature. Verify language and library support independently.

Teaching stage: `65b`. Stage application links: `65a`.

**Server connection:** The main server target is C++20. Stage 65a isolates C++23 material; support checks distinguish compiler syntax support from standard-library implementation support.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Explain the role of ISO standards and committee drafts; distinguish a working draft from a published International Standard. | `rip124.s001`; review `rip124.s001.evidence` |
| Remarks | Correct the PDF’s time-relative claims: C++20 and C++23 are published standards; compiler support is a separate, version-specific question. | `rip124.s002`; review `rip124.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip124.orientation`; review `rip124.orientation.evidence` |
| Current Working Drafts | Locate a committee working draft and a published standard record; report the document status and date rather than calling both “the standard”. | `rip124.s004`; review `rip124.s004.evidence` |
| C++11 | Build a concise C++11 feature map for move semantics, lambdas, constexpr, threading, and library additions; label features accurately. | `rip124.s005`; review `rip124.s005.evidence` |
| Language Extensions | Group C++11 additions into language and library changes and identify which need compiler versus library support. | `rip124.s006`; review `rip124.s006.evidence` |
| General Features | Classify C++11 general features such as initializer lists, range-for, nullptr, and scoped enums; write one server-side implication each. | `rip124.s007`; review `rip124.s007.evidence` |
| Classes | Explain C++11 special-member changes and initialization changes with a compile case; separate wording change from new library functionality. | `rip124.s008`; review `rip124.s008.evidence` |
| Other Types | Compare enum class, nullptr, and fixed-underlying enums with older alternatives and their safety differences. | `rip124.s009`; review `rip124.s009.evidence` |
| Templates | Trace variadic templates, type traits, and alias templates to a concise generic codec example. | `rip124.s010`; review `rip124.s010.evidence` |
| Concurrency | Use a C++11 thread or mutex example and identify synchronization and lifetime preconditions. | `rip124.s011`; review `rip124.s011.evidence` |
| Miscellaneous Language Features | Classify selected C++11 miscellaneous changes such as noexcept, override, and Unicode literal forms; note encoding limitations. | `rip124.s012`; review `rip124.s012.evidence` |
| Library Extensions | Inventory C++11 library additions relevant to containers, smart pointers, tuples, and concurrency. | `rip124.s013`; review `rip124.s013.evidence` |
| General | Distinguish library-wide additions from one container or algorithm addition; use standard feature-test/support evidence. | `rip124.s014`; review `rip124.s014.evidence` |
| Containers and Algorithms | Compare C++11 container/algorithm additions and choose one appropriate to a bounded server workload. | `rip124.s015`; review `rip124.s015.evidence` |
| Concurrency | Compare C++11 synchronization primitives by protected invariant; do not infer fairness from the standard interface. | `rip124.s016`; review `rip124.s016.evidence` |
| C++14 | Map C++14 language/library features such as generic lambdas, variable templates, make_unique, and relaxed constexpr. | `rip124.s017`; review `rip124.s017.evidence` |
| Language Extensions | Compile one C++14 language extension with -std=c++11 and -std=c++14; preserve the diagnostic as evidence. | `rip124.s018`; review `rip124.s018.evidence` |
| Library Extensions | Compile one C++14 library extension and report compiler/library support separately from language mode. | `rip124.s019`; review `rip124.s019.evidence` |
| Deprecated / Removed | Identify deprecated or removed facilities in the source-era table; verify exact deprecation/removal version before repeating each claim. | `rip124.s020`; review `rip124.s020.evidence` |
| C++17 | Explain C++17 milestones using structured bindings, if constexpr, filesystem, optional, variant, and string_view with their library/language split. | `rip124.s021`; review `rip124.s021.evidence` |
| Language Extensions | Classify C++17 language additions and provide one small compile/run experiment for each selected item. | `rip124.s022`; review `rip124.s022.evidence` |
| Library Extensions | Classify C++17 library additions and distinguish standardized interface from implementation availability. | `rip124.s023`; review `rip124.s023.evidence` |
| C++03 | Compare C++03 corrections with C++98 and avoid describing defect reports as a wholly new language revision. | `rip124.s024`; review `rip124.s024.evidence` |
| Language Extensions | Review a C++03 language change and explain whether it altered source compatibility or clarified behavior. | `rip124.s025`; review `rip124.s025.evidence` |
| C++98 | Explain the C++98 standardization milestone and name a small library/language facility it introduced. | `rip124.s026`; review `rip124.s026.evidence` |
| Language Extensions (in respect to C89/C90) | Compare selected C++98 features against C90/C89 only where the source claims that relationship; avoid treating C as a subset with identical semantics. | `rip124.s027`; review `rip124.s027.evidence` |
| Library Extensions | Identify C++98 library additions and contrast them with the C library surface without assuming implementation internals. | `rip124.s028`; review `rip124.s028.evidence` |
| C++20 | Use a C++20 feature map for concepts, ranges, modules, coroutines, calendar/time-zone support, and library additions; mark availability honestly. | `rip124.s029`; review `rip124.s029.evidence` |
| Language Extensions | Compile a C++20 language feature with a compiler support probe and preserve accepted/rejected evidence. | `rip124.s030`; review `rip124.s030.evidence` |
| Library Extensions | Compile a C++20 library feature separately and report missing library support as unsupported, not as language failure. | `rip124.s031`; review `rip124.s031.evidence` |

**Source correction / qualification:** The source is time-relative: C++20 and C++23 are now published standards; working drafts are not published standards, and compiler/library support is a separate question. Treat its feature lists as historical snapshots, not a current status table.

## Chapter 125: The Rule of Three, Five, And Zero

Source: `cplusplus.pdf`, printed pages 728–733; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

Rule of Three/Five/Zero are design heuristics for resource-owning types. The Rule of Zero is usually best: compose standard ownership types and let their special members work. If a type directly manages a resource, make copy and move behavior deliberate. A defaulted move can be unavailable or have effects different from the author’s intent; noexcept influences some container relocation choices but is not a substitute for correct invariants.

Teaching stage: `15a`. Stage application links: none.

**Server connection:** The network peer owns sockets and buffers, the simulation owns session/world state, and worker jobs use immutable snapshots. The Rule of Zero lab applies to these ownership boundaries.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip125.orientation`; review `rip125.orientation.evidence` |
| Rule of Five | Implement a move-only owning buffer with destructor, copy operations, and move operations; test moved-from validity and noexcept relocation behavior. | `rip125.s002`; review `rip125.s002.evidence` |
| Rule of Zero | Refactor a player/session aggregate so standard members manage resources and no custom special members are needed (Rule of Zero). | `rip125.s003`; review `rip125.s003.evidence` |
| Rule of Three | Repair a raw owning pointer type that violates copy safety; either implement all copy/move/destruction semantics or prohibit copying and delegate ownership. | `rip125.s004`; review `rip125.s004.evidence` |
| Self-assignment Protection | Test self-copy assignment and self-move assignment against a documented class invariant; compare copy-and-swap with direct resource reuse. | `rip125.s005`; review `rip125.s005.evidence` |

**Source correction / qualification:** Rule of Three/Five/Zero are design heuristics, not language requirements. Declaring some special members affects implicit generation; noexcept can affect container relocation strategy but does not make an unsafe ownership model correct.

## Chapter 126: The This Pointer

Source: `cplusplus.pdf`, printed pages 734–742; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

In a non-static member function, this names the current object through a pointer expression. A const-qualified member function observes the object as const through this; ref-qualified members can select behavior based on whether the object is an lvalue or rvalue. Prefer parameter/member names that communicate intent; this-> is useful for dependent-base lookup and deliberate disambiguation.

Teaching stage: `13`. Stage application links: none.

**Server connection:** Session and world APIs use const-correct members and ref-qualified views to prevent borrowing from temporary objects. The companion class exercises isolate lookup and overload rules.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Remarks | Correct the source’s imprecise “keyword” description: this is the implicit object parameter expression in non-static member functions, not a library feature. | `rip126.s001`; review `rip126.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip126.orientation`; review `rip126.orientation.evidence` |
| this Pointer | Inspect the type/value category of this in const and non-const members; explain that the object pointer remains an implementation-language expression, not a user-declared parameter. | `rip126.s003`; review `rip126.s003.evidence` |
| Using the this Pointer to Access Member Data | Use this-> to disambiguate a member in a templated derived class and test dependent-base lookup separately. | `rip126.s004`; review `rip126.s004.evidence` |
| Using the this Pointer to Differentiate Between Member Data and Parameters | Rename colliding constructor parameters or use this->member deliberately; test that initialization targets the member and not the parameter. | `rip126.s005`; review `rip126.s005.evidence` |
| this Pointer CV-Qualifiers | Use const member functions and ref-qualified overloads to constrain a view accessor; test lvalue, const-lvalue, and rvalue calls. | `rip126.s006`; review `rip126.s006.evidence` |
| this Pointer Ref-Qualifiers | Provide &- and &&-qualified accessors for a value-owning object and delete unsafe rvalue borrowing; test overload resolution. | `rip126.s007`; review `rip126.s007.evidence` |

**Source correction / qualification:** this is an expression naming the current object in a non-static member function, not a library keyword/API. Its type is pointer-to-const in a const member; constructor virtual dispatch and member initialization order require separate treatment.

## Chapter 127: Thread synchronization structures

Source: `cplusplus.pdf`, printed pages 743–745; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

Synchronization protects invariants, not individual lines. shared_mutex can allow readers to share access while a writer is exclusive, but the standard does not promise fairness. call_once coordinates one-time initialization and retries if the active invocation exits by exception. condition_variable_any works with a broader lock interface than condition_variable; waits still require a predicate loop for spurious wakeups and state changes.

Teaching stage: `48`. Stage application links: `54`.

**Server connection:** Simulation and worker synchronization must protect shared invariants. Shared reads, one-time registry initialization, and queue predicates each use different synchronization contracts.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Introduction | Compare exclusive and shared reader/writer locking; define which data is immutable under shared access and avoid assuming fairness. | `rip127.s001`; review `rip127.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip127.orientation`; review `rip127.orientation.evidence` |
| std::shared_lock | Use shared_lock for concurrent immutable world reads and unique_lock for updates; test writer exclusion and reader sharing without assuming a scheduling order. | `rip127.s003`; review `rip127.s003.evidence` |
| std::call_once, std::once_flag | Initialize a static registry with call_once; test a throwing initializer retry and explain once_flag lifetime and noncopyability. | `rip127.s004`; review `rip127.s004.evidence` |
| Object locking for efficient access. | Benchmark a shared-mutex read-heavy cache against a plain mutex with a fixed workload; report contention and do not claim locking is inherently faster. | `rip127.s005`; review `rip127.s005.evidence` |
| std::condition_variable_any, std::cv_status | Wait on condition_variable_any with a predicate and a stop condition; inject a spurious notification and handle timeout status without treating notification as the predicate. | `rip127.s006`; review `rip127.s006.evidence` |

**Source correction / qualification:** No standard fairness guarantee follows from shared_mutex or condition variables. condition_variable_any accepts a broader lock interface; always wait on a predicate because wakeups can be spurious. call_once may retry after an exception.

## Chapter 128: Threading

Source: `cplusplus.pdf`, printed pages 746–757; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

A std::thread represents a joinable execution until joined or detached. Its destructor terminates if it is still joinable; RAII shutdown should join workers on every exit path. Futures carry results or exceptions, and std::async’s default policy may defer work. A bounded pool needs explicit queue capacity, close behavior, cancellation/drain policy, and result ownership. Reference wrappers do not extend the referenced object’s lifetime.

Teaching stage: `47`. Stage application links: `49`, `54`.

**Server connection:** The instructor server’s simulation, network, and bounded worker threads provide concrete join/shutdown cases. The lab replaces timing assumptions with gates and queue-close tests.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Syntax | Identify std::thread construction, move, join, and detach contracts; write down ownership transfer and shutdown behavior. | `rip128.s001`; review `rip128.s001.evidence` |
| Parameters | Explain thread argument decay/copying and the role of reference_wrapper; ensure any referenced object outlives the thread. | `rip128.s002`; review `rip128.s002.evidence` |
| Remarks | Launch a worker that processes immutable chunk jobs and join it during all normal shutdown paths. | `rip128.s003`; review `rip128.s003.evidence` |
| Examples | Use current_thread::get_id/yield/sleep_for only for diagnostics or scheduling hints; tests must not depend on a sleep duration. | `rip128.s004`; review `rip128.s004.evidence` |
| Thread operations | Compare promise/future result delivery with directly managed threads; show what exception get() transports. | `rip128.s005`; review `rip128.s005.evidence` |
| Passing a reference to a thread | Pass a reference with std::ref to a worker and prove lifetime with a joining scope guard. | `rip128.s006`; review `rip128.s006.evidence` |
| Creating a std::thread | Construct a thread with a callable and arguments; test callable exception containment and cleanup. | `rip128.s007`; review `rip128.s007.evidence` |
| Operations on the current thread | Report thread identity and yield behavior while keeping correctness independent of a particular scheduler. | `rip128.s008`; review `rip128.s008.evidence` |
| Using std::async instead of std::thread | Launch async with explicit launch::async and deferred policies; demonstrate why the default policy can defer execution. | `rip128.s009`; review `rip128.s009.evidence` |
| Asynchronously calling a function | Collect an asynchronous serialization result through future::get and propagate worker exceptions to simulation. | `rip128.s010`; review `rip128.s010.evidence` |
| Common Pitfalls | Create and repair joinable-thread destruction, reference lifetime, and unsynchronized shared-write bugs under sanitizer checks. | `rip128.s011`; review `rip128.s011.evidence` |
| Ensuring a thread is always joined | Use an RAII joining wrapper so early return and exception still join; verify destructor order. | `rip128.s012`; review `rip128.s012.evidence` |
| Reassigning thread objects | Attempt move assignment into a joinable std::thread in an isolated expected-termination test; replace it with explicit join or ownership transfer. | `rip128.s013`; review `rip128.s013.evidence` |
| Basic Synchronization | Protect one shared invariant with a mutex; use ThreadSanitizer where supported and state the limits of a clean run. | `rip128.s014`; review `rip128.s014.evidence` |
| Using Condition Variables | Wait with a predicate in a condition-variable loop; test shutdown wakeup and queue-empty races deterministically. | `rip128.s015`; review `rip128.s015.evidence` |
| Create a simple thread pool | Build a bounded pool with task/result queues, explicit close semantics, futures, saturation behavior, and a deterministic join test. | `rip128.s016`; review `rip128.s016.evidence` |
| Thread-local storage | Use thread_local for per-worker scratch storage and show that it is not shared session state. | `rip128.s017`; review `rip128.s017.evidence` |

**Source correction / qualification:** A joinable std::thread destroyed or overwritten by move assignment terminates the process. std::async without a policy may defer; a future from async can block on destruction. std::ref carries a reference wrapper, not lifetime ownership.

## Chapter 129: Trailing return type

Source: `cplusplus.pdf`, printed pages 758–759; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

A trailing return type (`auto f(args) -> R`) is useful when R depends on parameter names or a nested dependent type. It is also available on lambdas. C++14 added return-type deduction for many lambdas, but an explicit type can still document or constrain the interface. The syntax is standard C++11, not a compiler-specific trick.

Teaching stage: `39`. Stage application links: none.

**Server connection:** Trailing returns clarify dependent codec result types and nested traits. They are a readable alternative when a return expression depends on function parameters.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Syntax | Parse the trailing-return syntax and explain why it is useful when a return type depends on parameter names or nested lookup. | `rip129.s001`; review `rip129.s001.evidence` |
| Remarks | Compare prefix auto with trailing return and state that both are standard forms; choose one for a dependent expression. | `rip129.s002`; review `rip129.s002.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip129.orientation`; review `rip129.orientation.evidence` |
| Avoid qualifying a nested type name | Write a member template returning a dependent nested type with auto -> typename; verify lookup and typename placement. | `rip129.s004`; review `rip129.s004.evidence` |
| Lambda expressions | Give a lambda an explicit trailing return when branches need a common result; compare with C++14 return type deduction. | `rip129.s005`; review `rip129.s005.evidence` |

**Source correction / qualification:** Trailing-return syntax is standard since C++11 and remains useful for dependent/nested return types and lambdas; C++14 also added return-type deduction for many lambdas.

## Chapter 130: type deduction

Source: `cplusplus.pdf`, printed pages 760–763; exact PDF pages and body hashes are in `course_data/authored/riptutorial-111-130.json`.

Template deduction compares parameter patterns with argument types; references, cv-qualification, arrays, and forwarding references affect the result. `auto` deduction follows related but distinct rules, while `decltype(auto)` preserves the exact expression type. Since C++17’s N3922 change, `auto x{1}` deduces int, but `auto x = {1}` deduces initializer_list<int>. “Forwarding reference” is the current term for a deduced T&& parameter.

Teaching stage: `40a`. Stage application links: `65b`.

**Server connection:** CTAD and forwarding rules apply to packet buffers, codec wrappers, and factories. Compile-only accepted/rejected probes isolate exact deductions without making the live protocol depend on deduction.

| Source section | Focused required work | Evidence IDs |
|---|---|---|
| Remarks | Explain the source-era N3922 change and the current C++17 brace-deduction rule; distinguish auto x{v} from auto x = {v}. | `rip130.s001`; review `rip130.s001.evidence` |
| Examples | Read the chapter map and identify its scope, source-era examples, and one claim that must be checked against C++20 before applying it. | `rip130.orientation`; review `rip130.orientation.evidence` |
| Template parameter deduction for constructors | Use a deduction guide for a bounded queue constructed from a pointer and length; test CTAD success and an intentionally ambiguous case. | `rip130.s003`; review `rip130.s003.evidence` |
| Template Type Deduction | Deduce function-template arguments for value, lvalue-reference, const-reference, and forwarding-reference parameters; show reference collapsing explicitly. | `rip130.s004`; review `rip130.s004.evidence` |
| Auto Type Deduction | Compare auto and decltype(auto) return/variable deduction, including parentheses and braced initializer lists; compile expected accepted and rejected cases. | `rip130.s005`; review `rip130.s005.evidence` |

**Source correction / qualification:** N3922 changed direct-list auto deduction in C++17: auto x{1} deduces int while auto x = {1} deduces initializer_list<int>. “Universal reference” is historical terminology; use forwarding reference for deduced T&&.

## Small original examples

The examples below illustrate the course explanations; they are not complete server solutions.

A callback boundary makes ownership visible:

```cpp
using PacketCallback = std::function<void(PacketView)>;
void dispatch(PacketCallback const& callback, PacketView packet) {
    if (callback) callback(packet);
}
```

A lookup can express absence without a sentinel:

```cpp
std::optional<BlockState> find_block(Chunk const& chunk, LocalPos p);
if (auto state = find_block(chunk, p)) {
    render(*state);
}
```

An exhaustive closed-set dispatch uses visitation:

```cpp
using EditResult = std::variant<Applied, Rejected>;
std::visit(overloaded{
    [](Applied const& x) { report(x.position); },
    [](Rejected const& x) { report_error(x.reason); }
}, result);
```

The project’s separate network and persistence codecs use explicit bytes and lengths. Do not substitute `iomanip` or formatted stream operators for their wire representation.
