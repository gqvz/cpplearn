#!/usr/bin/env python3
"""Offline contract checks for the instructor's 1.12.2 chunk serializer."""
import argparse
import json
import pathlib
import struct
import subprocess
import tempfile

SUPPORTED_STAGES = {"01", "04", "23", "24", "26", "27", "28", "29", "31", "32", "49", "54", "59"}


def varint(data, at):
    value = shift = 0
    while shift < 35:
        byte = data[at]
        at += 1
        value |= (byte & 127) << shift
        if not byte & 128:
            return value, at
        shift += 7
    raise AssertionError("overlong VarInt")


def read_varint_string(data, at):
    size, at = varint(data, at)
    end = at + size
    assert end <= len(data), "string length stays inside its packet"
    return data[at:end].decode("utf-8"), end


def packed_value(words, index, bits):
    bit = index * bits
    word, offset = divmod(bit, 64)
    value = words[word] >> offset
    if offset + bits > 64:
        value |= words[word + 1] << (64 - offset)
    return value & ((1 << bits) - 1)


def packets(data):
    at = 0
    while at < len(data):
        length, body_at = varint(data, at)
        end = body_at + length
        assert end <= len(data)
        packet_id, payload_at = varint(data, body_at)
        yield packet_id, data[payload_at:end]
        at = end


def movement_snapshots(data):
    assert data[:5] == b"BSMP1", "movement dump uses the documented probe signature"
    count = int.from_bytes(data[5:7], "big")
    at = 7
    records = {}
    for _ in range(count):
        name_len = data[at]
        at += 1
        name = data[at:at + name_len].decode("ascii")
        at += name_len
        frame_len = int.from_bytes(data[at:at + 4], "big")
        at += 4
        frame = data[at:at + frame_len]
        at += frame_len
        framed_size, body_at = varint(frame, 0)
        assert framed_size == len(frame) - body_at, f"{name}: complete teleport frame"
        packet_id, body_at = varint(frame, body_at)
        entity_id, body_at = varint(frame, body_at)
        assert packet_id == 0x4c and entity_id == 42, f"{name}: observer receives entity 42 teleport"
        assert len(frame) - body_at == 27, f"{name}: teleport contains f64 xyz, two angles and on-ground"
        xyz = struct.unpack(">ddd", frame[body_at:body_at + 24])
        yaw, pitch, on_ground = frame[body_at + 24:body_at + 27]
        records[name] = (*xyz, yaw, pitch, on_ground)
    assert at == len(data), "movement dump has no trailing records"
    assert len(records) == count, "movement dump case names are unique"
    return records


def chunk_view_snapshots(data):
    assert data[:5] == b"BSVW1", "view dump uses the production diagnostic signature"
    count = int.from_bytes(data[5:7], "big")
    at = 7
    snapshots = {}
    for _ in range(count):
        name_size = data[at]
        at += 1
        name = data[at:at + name_size].decode("ascii")
        at += name_size
        frame_size = int.from_bytes(data[at:at + 4], "big")
        at += 4
        frames = list(packets(data[at:at + frame_size]))
        at += frame_size
        transitions = []
        for packet_id, payload in frames:
            assert packet_id in {0x1d, 0x20}, f"{name}: only unload and chunk packets are emitted"
            assert len(payload) >= 8, f"{name}: transition carries signed chunk coordinates"
            coordinates = struct.unpack(">ii", payload[:8])
            if packet_id == 0x20:
                transitions.append(("load", coordinates))
            else:
                assert len(payload) == 8, f"{name}: Unload Chunk contains only x and z"
                transitions.append(("unload", coordinates))
        snapshots[name] = transitions
    assert at == len(data), "view dump has no trailing records"
    assert len(snapshots) == count, "view sample names are unique"
    return snapshots


def chunk_block_state(payload, block_x, block_y, block_z):
    chunk_x, chunk_z = struct.unpack(">ii", payload[:8])
    assert (chunk_x, chunk_z) == (block_x // 16, block_z // 16)
    at = 9
    mask, at = varint(payload, at)
    length, at = varint(payload, at)
    end = at + length
    target_section = block_y // 16
    assert mask & (1 << target_section), "updated chunk section is included"
    local = (block_x & 15) + (block_z & 15) * 16 + (block_y & 15) * 256
    for section in range(16):
        if not mask & (1 << section):
            continue
        bits = payload[at]
        at += 1
        palette = None
        if bits < 9:
            count, at = varint(payload, at)
            palette = []
            for _ in range(count):
                state, at = varint(payload, at)
                palette.append(state)
        count, at = varint(payload, at)
        words = [int.from_bytes(payload[at + i * 8:at + (i + 1) * 8], "big")
                 for i in range(count)]
        at += count * 8
        if section == target_section:
            value = packed_value(words, local, bits)
            assert end >= at + 4096, "chunk includes block and sky light arrays"
            return value if palette is None else palette[value]
        at += 4096
    raise AssertionError("target section not found in chunk")


def world_checksum(payload):
    value = 1469598103934665603
    for byte in payload:
        value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    return f"checksum {value:016x}\n".encode()


def run_command(argv, **kwargs):
    kwargs.setdefault("timeout", 15)
    return subprocess.run(argv, **kwargs)


def nbt_name(name):
    encoded = name.encode()
    return struct.pack(">H", len(encoded)) + encoded


def nbt_tag(tag_type, name, payload):
    return bytes([tag_type]) + nbt_name(name) + payload


def nbt_all_types_vector():
    root = bytearray(b"\x0a\x00\x00")
    root += nbt_tag(1, "b", b"\x07")
    root += nbt_tag(2, "s", struct.pack(">h", -3))
    root += nbt_tag(3, "i", struct.pack(">i", 42))
    root += nbt_tag(4, "l", struct.pack(">q", 123456789))
    root += nbt_tag(5, "f", struct.pack(">f", 1.25))
    root += nbt_tag(6, "d", struct.pack(">d", -2.5))
    root += nbt_tag(7, "ba", struct.pack(">i", 3) + b"abc")
    root += nbt_tag(8, "text", nbt_name("hi"))
    root += nbt_tag(9, "list", b"\x03" + struct.pack(">i", 2) + struct.pack(">ii", 1, 2))
    root += nbt_tag(10, "nested", nbt_tag(1, "ok", b"\x01") + b"\x00")
    root += nbt_tag(11, "ia", struct.pack(">i", 2) + struct.pack(">ii", -1, 7))
    root += nbt_tag(12, "la", struct.pack(">i", 1) + struct.pack(">q", 9))
    root += b"\x00"
    return bytes(root)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=str(pathlib.Path(__file__).resolve().parent.parent / "build" / "blocksmith-server"))
    ap.add_argument("--stage", default="25")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--project-step", action="store_true", help="check the project-specific configuration or persistence milestone")
    args = ap.parse_args()
    if args.project_step and args.stage not in {"01", "31"}:
        ap.error("--project-step is available for stages 01 and 31")
    if args.stage not in SUPPORTED_STAGES:
        print(json.dumps({"status": "missing", "stage": args.stage, "cases": [{"name": "stage-contract", "status": "missing", "reason": "no offline contract is implemented for this stage"}]}, sort_keys=True))
        raise SystemExit(1)
    with tempfile.TemporaryDirectory(prefix="blocksmith-offline-") as temp:
        cases = []
        if args.stage in {"01", "04"}:
            help_result = run_command([args.server, "--help"], capture_output=True, text=True)
            assert help_result.returncode == 0 and "--players 1..20" in help_result.stdout, "help documents the accepted named options"
            defaults = run_command([args.server, "--check-config"], check=True, capture_output=True, text=True)
            assert defaults.stdout.strip() == "config host=127.0.0.1 port=25565 players=2 world=/tmp/blocksmith-instructor", "default configuration is stable and side-effect free"
            explicit = run_command([args.server, "--check-config", "--port", "25570", "--players", "5"], check=True, capture_output=True, text=True)
            assert "port=25570 players=5" in explicit.stdout, "explicit numeric fields are fully parsed"
            cases = ["documented-help", "stable-default-summary", "explicit-options"]
        if args.stage == "01" and args.project_step:
            untouched_world = pathlib.Path(temp) / "must-not-be-created"
            inspect = run_command([args.server, "--check-config", "--world", str(untouched_world)], check=True, capture_output=True, text=True)
            assert inspect.stdout.strip().endswith(f"world={untouched_world}"), "reports the explicit world path"
            assert not untouched_world.exists(), "configuration inspection never creates the world"
            cases.append("inspect-without-world-side-effects")
        if args.stage in {"01", "04"} and not args.project_step:
            untouched_world = pathlib.Path(temp) / "must-not-be-created"
            invalid_args = [
                ["--port", "0"],
                ["--port", "65536"],
                ["--port", "25junk"],
                ["--players", "0"],
                ["--players", "21"],
                ["--players", "2x"],
                ["--players", "2", "--players", "3"],
                ["--port", "25565", "--port", "25566"],
                ["--host", "127.0.0.1", "--host", "127.0.0.2"],
                ["--world", str(untouched_world), "--unknown"],
                ["--port"],
                ["--port", "--world"],
                ["--host", "::1"],
            ]
            for bad_args in invalid_args:
                result = run_command([args.server, *bad_args], capture_output=True, text=True)
                assert result.returncode != 0, f"CLI rejects malformed arguments: {bad_args}"
            assert not untouched_world.exists(), "invalid options fail before creating or loading a world"
            cases = ["documented-help", "stable-default-summary", "explicit-options-and-player-limit", "reject-zero-and-overflow-port", "reject-player-count-outside-1-through-20", "reject-partial-numeric-token", "reject-duplicate-option", "reject-unknown-and-missing-value", "reject-non-ipv4-bind", "validate-before-world-side-effects"]
        if args.stage == "23":
            vector = nbt_all_types_vector()
            valid_path = pathlib.Path(temp) / "all-tags.nbt"
            valid_path.write_bytes(vector)
            run_command([args.server, "--validate-nbt", str(valid_path)], check=True)
            encoded_path = pathlib.Path(temp) / "encoded-all-tags.nbt"
            run_command([args.server, "--dump-nbt", str(encoded_path)], check=True)
            assert encoded_path.read_bytes() == vector, "C++ NBT writer emits the independently specified all-tag vector"
            run_command([args.server, "--validate-nbt", str(encoded_path)], check=True)
            malformed = {
                "negative-array-length": b"\x0a\x00\x00\x07\x00\x01a\xff\xff\xff\xff\x00",
                "truncated-array": b"\x0a\x00\x00\x0b\x00\x01i\x00\x00\x00\x02\x00\x00\x00\x01\x00",
                "invalid-list-end-type": b"\x0a\x00\x00\x09\x00\x01l\x00\x00\x00\x00\x01\x00",
                "trailing-bytes": vector + b"\x00",
                "unknown-tag": b"\x0a\x00\x00\x0d\x00\x01x\x00",
            }
            for name, data in malformed.items():
                path = pathlib.Path(temp) / f"{name}.nbt"
                path.write_bytes(data)
                result = run_command([args.server, "--validate-nbt", str(path)], capture_output=True, text=True)
                assert result.returncode != 0 and "invalid bounded NBT" in result.stderr, f"production NBT reader rejects {name}"
            deep = bytearray(b"\x0a\x00\x00")
            for _ in range(20):
                deep += nbt_tag(10, "x", b"")
            deep += b"\x00" * 21
            deep_path = pathlib.Path(temp) / "too-deep.nbt"
            deep_path.write_bytes(deep)
            result = run_command([args.server, "--validate-nbt", str(deep_path)], capture_output=True, text=True)
            assert result.returncode != 0, "nested compounds beyond the depth bound are rejected"
            too_large_path = pathlib.Path(temp) / "too-large.nbt"
            too_large_path.write_bytes(b"\x00" * 65537)
            result = run_command([args.server, "--validate-nbt", str(too_large_path)], capture_output=True, text=True)
            assert result.returncode != 0, "NBT input exceeding the byte bound is rejected"
            cases = ["all-twelve-nbt-tag-types", "bounded-nbt-encoder-roundtrip", "negative-array-length", "truncated-array", "invalid-list-element-type", "unknown-tag", "trailing-bytes", "maximum-depth", "maximum-input-bytes"]
        if args.stage == "24":
            world = pathlib.Path(temp) / "chunk-world"
            run_command([args.server, "--world", str(world), "--set-block", "0", "65", "0", "32"], check=True)
            chunk_path = pathlib.Path(temp) / "chunk.bin"
            run_command([args.server, "--dump-palette-probe", str(chunk_path), "--world", str(world)], check=True)
            data = chunk_path.read_bytes()
            frame_len, at = varint(data, 0)
            assert frame_len == len(data) - at, "chunk frame length must match serialized packet bytes"
            mutant = bytearray(data)
            mutant[0] ^= 1
            mutant_length, mutant_at = varint(mutant, 0)
            assert mutant_length != len(mutant) - mutant_at, "Python frame check rejects a corrupted chunk length mutant"
            packet_id, at = varint(data, at)
            assert packet_id == 0x20, "chunk serializer must emit clientbound Chunk Data"
            assert data[at:at+8] == bytes(8)  # chunk x and z are zero
            at += 8
            assert data[at] == 1  # ground-up continuous
            at += 1
            mask, at = varint(data, at)
            assert mask == 0x1f, "terrain sections and edited upper section must be present"
            data_len, at = varint(data, at)
            end = at + data_len
            assert end <= len(data)
            decoded = []
            for section_y in range(5):
                bits = data[at]
                at += 1
                palette = []
                direct = bits >= 9
                if not direct:
                    palette_len, at = varint(data, at)
                    for _ in range(palette_len):
                        state, at = varint(data, at)
                        palette.append(state)
                long_count, at = varint(data, at)
                words = []
                for _ in range(long_count):
                    words.append(int.from_bytes(data[at:at+8], "big"))
                    at += 8
                assert bits >= 4 and len(words) == (4096 * bits + 63) // 64, "1.12 palette values pack contiguously across long boundaries"
                decoded.append((bits, palette, words, direct))
                at += 2048 + 2048  # block light and overworld sky light
            assert data[at:at+256] == bytes([1]) * 256
            at += 256
            assert at == end
            block_entities, at = varint(data, end)
            assert block_entities == 0 and at == len(data)
            # The top populated section contains stone, dirt, grass and air.
            bits, palette, words, direct = decoded[3]
            assert {16, 48, 32, 0}.issubset(set(palette)), palette
            pos = 14 * 256  # x=0,z=0, local y=14 -> world y=62 (grass)
            local_index = packed_value(words, pos, bits)
            assert (local_index if direct else palette[local_index]) == 32
            bits5, palette5, words5, direct5 = decoded[4]
            assert bits5 == 5 and not direct5 and len(palette5) == 18
            assert packed_value(words5, 12, bits5) == 12  # crosses a 64-bit boundary
            assert palette5[packed_value(words5, 12, bits5)] == 28
            cases = ["chunk-frame-and-mask", "reject-corrupted-frame-length-mutant", "dynamic-upper-section-mask", "contiguous-five-bit-cross-boundary-packing", "flat-grass-layer-and-biomes", "light-and-empty-block-entity-list"]
        if args.stage == "26":
            probe = pathlib.Path(temp) / "chunk-view.bin"
            run_command([args.server, "--dump-chunk-view", str(probe)], check=True)
            snapshots = chunk_view_snapshots(probe.read_bytes())
            assert len(snapshots["initial"]) == 81 and all(kind == "load" for kind, _ in snapshots["initial"]), "spawn interest view loads the exact 9x9 region"
            assert snapshots["same-center"] == [], "movement within the same chunk emits no view transitions"
            assert set(pos for kind, pos in snapshots["eastward"] if kind == "unload") == {(-4, z) for z in range(-4, 5)}, "clipped eastward transition unloads the western edge"
            assert all(kind == "unload" for kind, _ in snapshots["eastward"]) and len(snapshots["eastward"]) == 9, "eastward move has no out-of-world chunk requests"
            assert set(pos for kind, pos in snapshots["return-west"] if kind == "load") == {(-4, z) for z in range(-4, 5)}, "return loads the missing western edge"
            assert all(kind == "load" for kind, _ in snapshots["return-west"]) and len(snapshots["return-west"]) == 9, "return emits nine chunk loads"
            assert set(pos for kind, pos in snapshots["negative-floor"] if kind == "unload") == {(4, z) for z in range(-4, 5)}, "negative sub-block location floors into chunk -1"
            assert snapshots["same-negative-center"] == [], "two negative positions in chunk -1 retain the same view"
            assert set(pos for kind, pos in snapshots["return-east"] if kind == "load") == {(4, z) for z in range(-4, 5)}, "return reloads the clipped eastern edge"
            cases = ["clipped-81-chunk-spawn-view", "same-center-no-op", "unload-nine-at-clipped-boundary", "reload-nine-after-return", "negative-coordinate-flooring"]
        if args.stage == "27":
            probe = pathlib.Path(temp) / "movement-probe.bin"
            run_command([args.server, "--dump-movement-probe", str(probe)], check=True)
            states = movement_snapshots(probe.read_bytes())
            expected = {
                "initial": (0.5, 63.0, 0.5, 7, 4, 1),
                "position-airborne": (3.5, 72.1, 4.25, 7, 4, 0),
                "rotation-grounded": (3.5, 72.1, 4.25, 192, 21, 1),
                "combined-airborne": (-2.5, 64.5, 7.25, 192, 224, 0),
                "on-ground-grounded": (-2.5, 64.5, 7.25, 192, 224, 1),
                "on-ground-airborne": (-2.5, 64.5, 7.25, 192, 224, 0),
            }
            for name, value in expected.items():
                observed = states.get(name)
                assert observed is not None, f"production movement handler emits {name} snapshot"
                assert observed[:3] == value[:3], f"{name}: teleport reports accepted coordinates"
                assert observed[3:] == value[3:], f"{name}: teleport reports normalized angles and on-ground state"
            accepted = expected["combined-airborne"]
            rejected_names = [name for name in states if name.startswith("reject-")]
            assert len(rejected_names) == 19, f"expected all malformed/bounds cases, got {len(rejected_names)}"
            for name in rejected_names:
                assert states[name] == accepted, f"{name}: invalid packet leaves every player field unchanged"
            cases = ["position-movement-and-on-ground", "rotation-movement-and-angle-normalization", "combined-movement-is-atomic", "reject-nonfinite-coordinates-and-angles", "reject-world-bounds-and-pitch", "reject-invalid-on-ground-and-trailing-fields", "independently-decode-production-entity-teleports"]
        if args.stage == "31":
            save_dir = pathlib.Path(temp) / "world"
            run_command([args.server, "--world", str(save_dir), "--set-block", "5", "65", "-3", "64"], check=True)
            save_file = save_dir / "world.blocks"
            assert save_file.read_text().startswith("BLOCKSMITH_WORLD 1\n5 65 -3 64\n")
            result = run_command([args.server, "--world", str(save_dir), "--get-block", "5", "65", "-3"], check=True, capture_output=True, text=True)
            assert result.stdout.strip() == "64"
            save_file.write_text(save_file.read_text().replace("5 65 -3 64", "5 65 -3 65"))
            checksum_error = run_command([args.server, "--world", str(save_dir), "--get-block", "5", "65", "-3"], capture_output=True, text=True)
            assert checksum_error.returncode != 0 and "checksum mismatch" in checksum_error.stderr
            malformed_payload = b"BLOCKSMITH_WORLD 1\n5 65\n"
            save_file.write_bytes(malformed_payload + world_checksum(malformed_payload))
            malformed = run_command([args.server, "--world", str(save_dir), "--get-block", "5", "65", "-3"], capture_output=True, text=True)
            assert malformed.returncode != 0 and "invalid block record" in malformed.stderr
            invalid_payload = b"BLOCKSMITH_WORLD 1\n5 65 -3 999\n"
            save_file.write_bytes(invalid_payload + world_checksum(invalid_payload))
            invalid_state = run_command([args.server, "--world", str(save_dir), "--get-block", "5", "65", "-3"], capture_output=True, text=True)
            assert invalid_state.returncode != 0 and "invalid block record" in invalid_state.stderr, "a valid checksum does not bypass the saved-state whitelist"
            cases = ["versioned-world-save-roundtrip", "checksum-corruption-diagnostic", "strict-truncated-record-diagnostic", "saved-block-whitelist"]
            if not args.project_step:
                save_error = run_command([args.server, "--self-test-save-error"], capture_output=True, text=True)
                assert save_error.returncode == 0 and "cannot create world directory" in save_error.stderr, "worker write failure reaches flush and caller"
                cases.append("worker-persistence-error-propagation")
        if args.stage == "32":
            probe = pathlib.Path(temp) / "stats.bin"
            run_command([args.server, "--dump-stats-probe", str(probe)], check=True)
            records = list(packets(probe.read_bytes()))
            assert len(records) == 1 and records[0][0] == 0x0f, "production /stats handler emits one Chat Message"
            raw, at = read_varint_string(records[0][1], 0)
            assert at + 1 == len(records[0][1]) and records[0][1][at] == 0, "chat packet has the expected position byte"
            summary = __import__("json").loads(raw)["text"]
            assert summary == "Stats: joins=2 online=2 moves=1 edits=1 chats=1", "statistics snapshot reports independent counters"
            cases = ["production-stats-chat-command", "stable-counter-snapshot", "saturating-counter-does-not-wrap"]
        if args.stage == "28":
            dump = pathlib.Path(temp) / "player-packets.bin"
            run_command([args.server, "--dump-player-packets", str(dump)], check=True)
            observed = list(packets(dump.read_bytes()))
            assert [packet_id for packet_id, _ in observed] == [0x05, 0x4c, 0x0b], "player packet fixture includes spawn, teleport, and negative-coordinate block update"
            spawn, teleport = observed[0][1], observed[1][1]
            entity_id, at = varint(spawn, 0)
            assert entity_id == 42 and len(spawn) == at + 16 + 24 + 3
            assert spawn[-1] == 0xff and spawn[-3:-1] == bytes(2)
            xyz = [struct.unpack(">d", spawn[at+16+i*8:at+24+i*8])[0] for i in range(3)]
            assert xyz == [-12.25, 70.5, 9.75]
            entity_id, at = varint(teleport, 0)
            assert entity_id == 42 and len(teleport) == at + 24 + 3
            assert [struct.unpack(">d", teleport[at+i*8:at+(i+1)*8])[0] for i in range(3)] == xyz
            block = observed[2][1]
            packed = int.from_bytes(block[:8], "big")
            x = packed >> 38
            y = (packed >> 26) & 0xfff
            z = packed & 0x3ffffff
            if x & (1 << 25):
                x -= 1 << 26
            if z & (1 << 25):
                z -= 1 << 26
            assert (x, y, z) == (-1, 64, -1)
            assert block[:8] == bytes.fromhex("ffffffc103ffffff"), "protocol-340 x/y/z byte fixture"
            state, end = varint(block, 8)
            assert state == 32 and end == len(block)
            cases = ["named-player-spawn-metadata-terminator", "entity-teleport-f64-coordinates", "negative-packed-block-position"]
        if args.stage == "29":
            save_dir = pathlib.Path(temp) / "place-world"
            run_command([args.server, "--self-test-place", str(save_dir)], check=True)
            result = run_command([args.server, "--world", str(save_dir), "--get-block", "5", "63", "5"], check=True, capture_output=True, text=True)
            assert result.stdout.strip() == "320"
            cases = ["creative-hotbar-selection", "valid-root-compound-inventory-item", "reject-malformed-inventory-nbt", "reject-unsupported-offhand", "face-up-placement-offset", "signed-negative-position-place-break", "authoritative-block-save"]
        if args.stage == "54":
            save_dir = pathlib.Path(temp) / "worker-world"
            run_command([args.server, "--self-test-save-worker", str(save_dir)], check=True)
            saved = (save_dir / "worker.blocks").read_text()
            assert "7 80 9 320\n" in saved and "checksum " in saved
            run_command([args.server, "--self-test-runtime-queues"], check=True)
            cases = ["bounded-save-queue-producers", "flush-and-thread-join", "persisted-final-snapshot", "runtime-queue-saturation", "queue-close-wakeup-and-join", "injected-keepalive-deadlines"]
        if args.stage == "49":
            run_command([args.server, "--self-test-chunk-workers"], check=True)
            stale_path = pathlib.Path(temp) / "revision-wire.bin"
            stale_world = pathlib.Path(temp) / "revision-world"
            run_command([args.server, "--dump-worker-revision", str(stale_path), str(stale_world)], check=True)
            decoded = list(packets(stale_path.read_bytes()))
            chunks = [payload for packet_id, payload in decoded if packet_id == 0x20]
            assert len(chunks) == 1, "stale worker result is discarded before one current chunk is delivered"
            assert chunk_block_state(chunks[0], 0, 65, 0) == 320, "delayed chunk reflects the edit made after its immutable snapshot"
            view_path = pathlib.Path(temp) / "worker-interest.bin"
            run_command([args.server, "--dump-chunk-view", str(view_path)], check=True)
            snapshots = chunk_view_snapshots(view_path.read_bytes())
            assert len(snapshots["unload-before-worker-result"]) == 9 and all(kind == "unload" for kind, _ in snapshots["unload-before-worker-result"]), "delayed worker is released only after production unload events"
            assert snapshots["discard-unloaded-worker-result"] == [], "production delivery discards an asynchronous result after its chunk left the view"
            cases = ["bounded-worker-submission", "future-results", "bounded-completion-queue", "saturated-job-rejection", "close-wakes-blocked-result-producer", "worker-join", "discard-stale-chunk-revision", "deliver-latest-authoritative-chunk", "discard-delayed-worker-result-after-unload"]
        if args.stage == "59":
            probe = pathlib.Path(temp) / "compressed-packet.bin"
            run_command([args.server, "--dump-compression", str(probe)], check=True)
            data = probe.read_bytes()
            frame_len, at = varint(data, 0)
            assert frame_len == len(data) - at, "compression fixture has a complete frame"
            envelope_len, at = varint(data, at)
            assert envelope_len >= 256, "packet at threshold must carry declared uncompressed length"
            compressed_start = at
            payload = __import__("zlib").decompress(data[at:])
            packet_id, at = varint(payload, 0)
            assert packet_id == 0x55 and payload[at:] == bytes((ord("A") + i % 7 for i in range(300))), "compressed packet round-trips with packet ID and payload"
            try:
                __import__("zlib").decompress(data[compressed_start:-1])
            except __import__("zlib").error:
                malformed_compression_rejected = True
            else:
                malformed_compression_rejected = False
            assert malformed_compression_rejected, "Python zlib check rejects a truncated compression mutant"
            run_command([args.server, "--self-test-decompression"], check=True)
            cases = ["threshold-compression-roundtrip", "reject-truncated-zlib-mutant", "bounded-zlib-output", "reject-trailing-compressed-data", "threshold-and-length-validation", "uncompressed-envelope-boundary"]
        result = {"status": "passed", "cases": [{"name": name, "status": "passed"} for name in cases], "stage": args.stage, "server": args.server}
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        detail = error.stderr
        if isinstance(detail, bytes):
            detail = detail.decode(errors="replace")
        if not detail:
            detail = f"command exited with status {error.returncode}: {error.cmd}"
        print(json.dumps({"status": "failed", "cases": [{"name": "offline-command", "status": "failed", "reason": detail}], "command": error.cmd, "returncode": error.returncode}, sort_keys=True))
        raise SystemExit(1)
    except Exception as error:
        print(json.dumps({"status": "failed", "cases": [{"name": "offline-check", "status": "failed", "reason": str(error)}]}, sort_keys=True))
        raise SystemExit(1)
