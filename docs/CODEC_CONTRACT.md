# Stages 07–09: typed checks

The companion text exercises are supplemented by `tests/protocol_unit.cpp`.
Implement the declarations in `learner/include/blocksmith/codec.hpp` in
`learner/src/codec.cpp`. CMake links this source into the main server and the
unit runner; the tests therefore exercise the same implementation used by the
project. `course test 07`, `08`, and `09` run the applicable group automatically.

VarInts operate on 32-bit bit patterns, including five-byte negative numbers.
Return `incomplete` for a proper truncated prefix and `invalid` for five
continuation bytes or nonzero payload bits above bit 31 in the fifth byte.
Report the exact bytes consumed by a complete result and leave following packet
bytes unconsumed. Do not require minimal encoding lengths unless a separate
documented validation policy asks for them. Shift unsigned values and convert
the resulting bit pattern without signed overflow.

Strings have a VarInt byte count followed by UTF-8 bytes. This course's decoder
validates UTF-8, rejects overlong encodings and surrogate code points, and limits
the result by Java UTF-16 code units. An astral code point counts as two units.
An empty string fits a zero limit. Reject a declared size beyond the byte cap
before allocating. A proper partial payload is incomplete. Preserve embedded
NUL bytes in owned strings; never treat packet text as a C string. More specific
packet fields may impose smaller limits than the generic string codec.

Frames have a positive VarInt payload length. The payload contains the packet
ID followed by its fields. `FrameParser::feed` may receive any partition of a
stream, including an empty span, multiple frames, or a partial trailing frame.
Emit complete frames in order. Reject negative, zero, overlong, and over-limit
lengths with `std::runtime_error`; do not allocate an attacker-declared length
first. The default maximum is 2 MiB. A caller closes the connection after a
parser error. Bound buffered data while processing a large coalesced input
incrementally. Compression adds an inner uncompressed-length field at stage 59
and does not change these outer framing contracts.

The checks contain independent byte vectors, invalid UTF-8, signed boundaries,
every split point of a coalesced pair of packets, and invalid frame lengths.
They verify a useful subset of the codec contract. The course authoring audit
still requires reference-solution calibration and additional malformed/load
tests; running the unfinished scaffold should fail with a useful message.
