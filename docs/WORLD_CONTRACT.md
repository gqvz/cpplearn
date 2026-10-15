# Bounded creative world

The required default region contains exactly nine chunk columns in each axis:
chunk coordinates **-4 through +4**, inclusive. A chunk is 16×16 blocks, so the
block-coordinate intervals are **-64 <= x,z < 80**, and **0 <= y < 256**.
Spawn near (0.5, 64, 0.5), above a grass surface at y=62. Keep all coordinate
conversion formulas consistent, especially negative block coordinates. Integer
division truncates toward zero; chunk mapping needs floor division.

The default terrain uses bedrock, stone, dirt, grass, and air. The minimum
placement whitelist is stone (ID 1), dirt (3), cobblestone (4), oak planks (5),
and glass (20), with metadata 0. Their protocol-340 block states are `id << 4`.
Breaking sets an editable block to air. Document any protected terrain and keep
the protection behavior consistent between clients and commands. Unsupported
items/metadata must not silently become an arbitrary supported block.

Use protocol-340 Position packing: X occupies the high26 bits, Y the middle12, and Z the low26. Check against the frozen schema and independent byte fixtures, rather than roundtrip agreement alone.

Track creative inventory actions and held-slot selection in session state;
validate slot, item count, damage, and bounded NBT. Apply block placement using
the selected hand's held item, direction, and authoritative target coordinate.
Direction offsets are down -y, up +y, north -z, south +z, west -x, east +x.
Reject world-boundary violations before mutating or saving. Commands and client
packets use the same authoritative mutation path.

Section masks must include edited blocks above the initially populated lower
sections. A persistent edit at y=65 or y=200 must survive both restart and chunk
serialization; storing the record alone is insufficient. For 1.12.2, palette
indices form a continuous packed bit stream and can cross 64-bit words. Do not
use the later-version padded packing scheme. Use a palette requiring five bits
in a serialization test so this difference is observable.

Persist a versioned custom format with explicit corruption diagnostics,
validated coordinates/whitelist, bounded counts, and safe replacement of the
last valid save. Worker jobs carry snapshots and return versioned results;
only the simulation owner commits world/player mutations. Network code owns
sockets and framing. Define overflow/backpressure behavior for every bounded
queue and output buffer, and join all threads on shutdown.
