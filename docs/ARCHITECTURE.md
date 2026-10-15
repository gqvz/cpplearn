# Server ownership progression

Stages 07–12 begin with blocking socket operations. A session owns its socket
and framing state; byte codecs and packet parsing remain independently testable.
Status/ping is the first externally observable milestone. Offline login and
bounded terrain come next; multiplayer adds authoritative movement and edits.

Stages 47–54 introduce the following ownership boundaries. These are interface
requirements, not an implementation to copy.

```mermaid
flowchart LR
    C[Java clients] <-->|Protocol 340 TCP| N[Network owner: sockets, framing, partial writes]
    N -->|Owning events; bounded queue| S[Simulation owner: sessions, players, world mutations]
    S -->|Owning outbound packets; bounded queue| N
    S -->|Immutable chunk snapshots; bounded jobs| W[Chunk workers]
    W -->|Results and revisions; bounded completions| S
    S -->|Immutable save snapshots; bounded jobs| P[Persistence worker]
    P -->|Write completion or error| S
```

The simulation accepts or rejects complete candidate movement/edit events before
changing authoritative state. It decides which clipped chunk view each player
needs. A chunk result carries the revision of its snapshot; an obsolete result
cannot overwrite a newer accepted edit. A completion for a chunk outside the
receiver's current view is discarded. Futures communicate job completion and
exceptions; they do not transfer permission to mutate simulation state.

A save acknowledgement follows the actual write result. Version/checksum and
record validation complete before restored data changes the world. Temporary
file replacement protects the prior complete save from an unsuccessful write;
the required report distinguishes this guarantee from power-loss durability.

Shutdown is a lifecycle boundary: stop accepting work, close queues to wake
waiters, resolve the documented drain/cancellation policy, release sockets,
complete the final save, and join every started thread. The queue, injected
keepalive clock, worker-saturation, and shutdown checks exercise these policies.
Sanitizer availability alone is insufficient; retain workload receipts.

The independent Python clients validate bytes and observable behavior. Two real
Java clients establish rendering and gameplay observations. Companion C++ labs
exercise language rules, while learner explanations establish transfer and
design reasoning. These evidence categories remain separate in `course progress`.
