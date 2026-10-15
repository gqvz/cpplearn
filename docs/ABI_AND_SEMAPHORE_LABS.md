# Required historical and platform investigations

## Stage 64: language linkage and C interfaces

Read RIP Tutorial chapter 61, all sections, printed 348–349 / PDF 391–392.
Language linkage affects function declarations and externally linked names;
implementation details include symbol spelling and calling convention.
`extern "C"` and `extern "C++"` are supported, and specifications can nest.
Braces around a linkage specification do not create a scope. Class member
functions retain C++ linkage. These declarations do not make arbitrary C++
types a portable C ABI. [C++20 draft, language linkage](https://timsong-cpp.github.io/cppwp/n4861/dcl.link).

The server can call zlib's C interface while keeping C++ ownership internally.
A public C interface should specify exact field types, lengths, ownership,
failure status, and the compiler/platform ABI it supports. Do not pass
`std::string`, exceptions, references, or owning C++ objects across that boundary.

Complete the existing `64.c_abi_static` and `64.c_abi_shared` investigations.
Their header must compile as C11 and C++20, with a conditional `__cplusplus`
guard around C linkage declarations. Compile the caller as C, compile the
implementation as C++, and link/run both library variants. Use `nm` to explain
which symbol the caller references and which the library defines. In a separate
controlled variant, remove the linkage declaration and explain the actual
linker error; never predict one universal crash. This is **64.linkage** evidence.

For **64.signals**, inspect the server's shutdown handler and event loop.
Keep the handler's work minimal; logging, allocation, mutex locking, exception
handling, and cleanup belong in normal execution. Document the selected Linux
signal API, restart/interruption policy, and synchronization between the handler
and loop. The PDF's explanation that a handler is directly called by the kernel
does not define a portable C++ calling convention contract. Use the API's
declared handler type. [C++20 draft, signal safety](https://timsong-cpp.github.io/cppwp/n4861/support.signal).

Submit a test where SIGTERM interrupts an idle server and where it arrives with
accepted save work pending. Verify clean process exit, persisted changes, and
joined workers. If the host denies signals/sockets, retain the error and provide
the required API analysis; unsupported execution is not a pass.

Conceptual hint: language linkage is distinct from object lifetime and ownership.
Structural hint: isolate a small POD interface in one dual-language header.
Pseudocode hint: validate lengths; call the C entry point; interpret its status;
manage ownership and exceptions inside the C++ implementation.

## Stage 52: permits and finite worker shutdown

Read RIP Tutorial chapter 98, all sections, printed 540–541 / PDF 583–584.
Its claim that C++ has no semaphore is historical: C++20 provides
`std::counting_semaphore` and `std::binary_semaphore`. Acquisition consumes a
permit; release adds permits and synchronizes with acquisition observing them.
Counts must respect the semaphore's maximum. Nonblocking acquisition can fail
spuriously, so one unsuccessful attempt does not prove the count was zero.
[C++20 draft, semaphores](https://timsong-cpp.github.io/cppwp/n4861/thread.sema).

Use two permits to cap simultaneous chunk-generation leases. The semaphore
limits concurrency; it does not own a chunk or protect arbitrary world mutation.
Return a permit through RAII when a job succeeds, throws, or is cancelled after
acquisition. The simulation thread still owns world changes.

Complete **52.permits** through `52.semaphore`: record peak active leases, total
completed jobs, one injected exception, and return of every acquired permit.
Use a finite workload and join every worker. Add a bound check before a release
that would exceed the maximum; do not execute the precondition violation.

For **52.legacy_semaphore**, implement the PDF's intended C++11 approach with a
mutex, a nonnegative count, and a condition-variable predicate. Replace its
infinite worker loops with a finite schedule and a close state that wakes all
waiters. Demonstrate release before wait, waiting with no permit, spurious
notification with no added permit, and close while a waiter is blocked. Explain
why the mutex must protect both the predicate and count, and why a notification
is not itself a stored permit. Compare the custom close operation with the
standard semaphore, which has no queue-close API.

For **52.deadlock**, draw the wait dependencies of two jobs holding one resource
while waiting for each other. Repair the acquisition order or reduce the held
resources, then run the finite repaired schedule. Review the original schedule
without requiring it to hang. Neither the PDF's worker example nor the standard
semaphore promises FIFO scheduling or immunity from starvation.

Conceptual hint: count available work/resources, not notification events.
Structural hint: define the predicate, bounds, and shutdown policy before the
worker loop. Pseudocode hint: wait for a permit or close; acquire under the lock;
do bounded work; release exactly once; close, wake waiters, and join.
