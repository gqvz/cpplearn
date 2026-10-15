# Real-client acceptance record

**Verdict: observed for the listed scenarios.** On 2026-10-07, two official
vanilla Minecraft Java 1.12.2 clients ran in isolated Xvfb with Mesa llvmpipe
against the final instructor server.

The clients joined and mutually rendered each other, exchanged chat, and
reported live `/stats` state. Client A flew to approximately y=72.6, crossed a
chunk boundary at z=19.03, and its cached chunk count changed from 81 to 72.
Client B saw a glass block loaded from the saved world, broke it through the
Minecraft UI, then placed it again at `(0, 63, 7)`. The saved block state
changed from air (`0`) to glass (`320`), and the server shut down on SIGTERM
with exit code 0.

The accepted source SHA-256 is
`f2889bfaa0e52024445280eba14f218d7a7878f917c7ccb616374ebd65746fb0`; the
server binary SHA-256 is
`5fb0da37cce03dadeac356b0d5388e322744efb0063b3e26b58b26e7e4e4d20c`.
The machine-readable receipt and selected screenshots/state records are in
`client-evidence/final-source/` inside the separate instructor archive.

The saved negative-coordinate y=200 record was verified by save and
serialization checks, but this run did not inspect it visually. The final
source loaded a world that had been saved in an earlier restart-specific phase;
that earlier chronology is retained separately and is not represented as a
fresh final-source restart test. This is a scoped acceptance result, not proof
that every client scenario in the course has been completed.
