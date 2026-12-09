#!/usr/bin/env python3
"""Independent stdlib wire checks for the current instructor server surface."""
import argparse
import json
import math
import os
import pathlib
import socket
import select
import struct
import subprocess
import tempfile
import time
import zlib

SUPPORTED_STAGES = {"07", "08", "09", "10", "11", "12", "25", "26", "27", "28", "29", "30", "31", "59", "60"}


def vi(n):
    out = bytearray()
    while True:
        b = n & 0x7f
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def string(s):
    b = s.encode()
    return vi(len(b)) + b


def packet(payload):
    return vi(len(payload)) + payload


def recv_varint(sock):
    val = shift = 0
    while shift < 35:
        b = sock.recv(1)
        if not b:
            raise AssertionError("peer closed before VarInt")
        val |= (b[0] & 0x7f) << shift
        if not b[0] & 0x80:
            return val
        shift += 7
    raise AssertionError("overlong VarInt")


def recv_exact(sock, n):
    out = bytearray()
    while len(out) < n:
        b = sock.recv(n - len(out))
        if not b:
            raise AssertionError("peer closed in packet")
        out.extend(b)
    return bytes(out)


def recv_packet(sock, compression_threshold=None, include_compression=False):
    n = recv_varint(sock)
    if n > 2 * 1024 * 1024:
        raise AssertionError(f"unreasonable frame size {n}")
    body = recv_exact(sock, n)
    compressed = False
    if compression_threshold is not None:
        declared, at = read_varint(body, 0)
        compressed_data = body[at:]
        if declared == 0:
            assert len(compressed_data) < compression_threshold, "uncompressed packet exceeds negotiated threshold"
            body = compressed_data
        else:
            assert declared >= compression_threshold, "compressed packet is below negotiated threshold"
            body = zlib.decompress(compressed_data)
            assert len(body) == declared, "decompressed size must match envelope"
            compressed = True
    at = 0
    pid = shift = 0
    while shift < 35:
        b = body[at]
        at += 1
        pid |= (b & 127) << shift
        if not b & 128:
            result = (pid, body[at:])
            return result + (compressed,) if include_compression else result
        shift += 7
    raise AssertionError("overlong packet id")


def read_string(data, at=0):
    n = shift = 0
    while shift < 35:
        b = data[at]
        at += 1
        n |= (b & 127) << shift
        if not b & 128:
            break
        shift += 7
    return data[at:at+n].decode(), at+n


def read_varint(data, at=0):
    value = shift = 0
    while shift < 35:
        byte = data[at]
        at += 1
        value |= (byte & 0x7f) << shift
        if not byte & 0x80:
            return value, at
        shift += 7
    raise AssertionError("overlong VarInt")


def do_status(sock, host, port, fragmented=False, address=None):
    address = host if address is None else address
    handshake = bytes([0]) + vi(340) + string(address) + port.to_bytes(2, "big") + vi(1)
    request = packet(bytes([0]))
    ping_value = 0x1234567890ABCDEF
    ping = packet(bytes([1]) + struct.pack(">q", ping_value))
    payload = packet(handshake) + request + ping
    if fragmented:
        for boundary in (1, 2, 5, 9, len(payload)):
            if not payload:
                break
            sock.sendall(payload[:boundary])
            payload = payload[boundary:]
            time.sleep(.01)
    else:
        sock.sendall(payload)
    packet_id, response = recv_packet(sock)
    assert packet_id == 0, f"status request returns packet 0, got {packet_id}"
    raw, at = read_string(response)
    assert at == len(response), "status response string has no trailing bytes"
    status = json.loads(raw)
    assert status.get("version", {}).get("protocol") == 340, "status advertises protocol 340"
    packet_id, echo = recv_packet(sock)
    assert packet_id == 1 and echo == struct.pack(">q", ping_value), "ping is echoed byte-for-byte"


def check_invalid_utf8(host, port):
    sock = socket.create_connection((host, port), timeout=2)
    sock.settimeout(2)
    malformed = b"bad-\xc0\xaf-host"
    handshake = bytes([0]) + vi(340) + vi(len(malformed)) + malformed + port.to_bytes(2, "big") + vi(1)
    sock.sendall(packet(handshake))
    closed = sock.recv(1) == b""
    sock.close()
    assert closed, "malformed UTF-8 in handshake host is rejected"


def compressed_packet(payload, threshold):
    if threshold is None:
        return packet(payload)
    if len(payload) >= threshold:
        encoded = vi(len(payload)) + zlib.compress(payload)
    else:
        encoded = b"\0" + payload
    return packet(encoded)


def begin_login(sock, host, port, name, require_compression=False):
    handshake = bytes([0]) + vi(340) + string(host) + port.to_bytes(2, "big") + vi(2)
    sock.sendall(packet(handshake) + packet(bytes([0]) + string(name)))
    pid, success = recv_packet(sock)
    threshold = None
    if pid == 3:
        threshold, end = read_varint(success)
        assert end == len(success) and threshold == 256, "server must negotiate threshold 256"
        pid, success = recv_packet(sock, threshold)
    assert not require_compression or threshold == 256, "stage 59 requires compression negotiation"
    assert pid == 2, f"expected Login Success, got packet {pid}"
    uuid, at = read_string(success)
    login_name, at = read_string(success, at)
    assert uuid and login_name == name and at == len(success), "Login Success carries the requested offline player name"
    seen = set()
    while seen != {0x23, 0x46, 0x2c, 0x2f}:
        pid, payload = recv_packet(sock, threshold)
        if pid == 0x23:
            assert len(payload) >= 13 and payload[4] & 0x07 == 1, "Join Game uses creative mode"
            seen.add(pid)
        elif pid == 0x46:
            assert payload == bytes.fromhex("00000000fc000000"), "protocol-340 spawn Position is (0,63,0)"
            seen.add(pid)
        elif pid == 0x2c:
            assert len(payload) == 9 and payload[0] & 0x0c == 0x0c, "creative flight abilities are enabled"
            seen.add(pid)
        elif pid == 0x2f:
            assert len(payload) >= 34, "spawn has complete position/rotation/flags/teleport fields"
            xyz = struct.unpack(">ddd", payload[:24])
            yaw, pitch = struct.unpack(">ff", payload[24:32])
            assert all(math.isfinite(v) for v in (*xyz, yaw, pitch)), "spawn values are finite"
            assert abs(xyz[0] - .5) <= 1 and 63 <= xyz[1] <= 65 and abs(xyz[2] - .5) <= 1, "default spawn is above the documented surface"
            assert payload[32] == 0, "default spawn coordinates are absolute"
            teleport_id, end = read_varint(payload, 33)
            assert end == len(payload), "spawn has no trailing fields"
            sock.sendall(compressed_packet(bytes([0x00]) + vi(teleport_id), threshold))
            seen.add(pid)
    return threshold


def drain_to_packet(sock, threshold, target_id):
    while True:
        pid, payload = recv_packet(sock, threshold)
        if pid == target_id:
            return payload


def position_pack(x, y, z):
    # Frozen protocol-340 bitfield order is x:26, y:12, z:26.
    return (((x & 0x3ffffff) << 38) | ((y & 0xfff) << 26) | (z & 0x3ffffff)).to_bytes(8, "big")


def block_change(payload):
    packed = int.from_bytes(payload[:8], "big")
    x = packed >> 38
    y = (packed >> 26) & 0xfff
    z = packed & 0x3ffffff
    if x & (1 << 25):
        x -= 1 << 26
    if z & (1 << 25):
        z -= 1 << 26
    if y & (1 << 11):
        y -= 1 << 12
    state, end = read_varint(payload, 8)
    return (x, y, z), state, end == len(payload)


def verify_chunk_block(payload, block_x, block_y, block_z, expected_state):
    assert len(payload) >= 14
    chunk_x, chunk_z = struct.unpack(">ii", payload[:8])
    assert (chunk_x, chunk_z) == (block_x // 16, block_z // 16)
    at = 9  # chunk coordinates and ground-up-continuous byte
    mask, at = read_varint(payload, at)
    length, at = read_varint(payload, at)
    data_end = at + length
    section_y = block_y // 16
    if not mask & (1 << section_y):
        assert expected_state == 0, "non-air persisted block requires its section bit"
        return
    local_index = (block_x & 15) + (block_z & 15) * 16 + (block_y & 15) * 256
    for current_y in range(16):
        if not mask & (1 << current_y):
            continue
        bits = payload[at]
        at += 1
        palette = None
        if bits < 9:
            count, at = read_varint(payload, at)
            palette = []
            for _ in range(count):
                state, at = read_varint(payload, at)
                palette.append(state)
        long_count, at = read_varint(payload, at)
        words = [int.from_bytes(payload[at + i * 8:at + (i + 1) * 8], "big") for i in range(long_count)]
        at += long_count * 8
        if current_y == section_y:
            bit = local_index * bits
            word, offset = divmod(bit, 64)
            value = words[word] >> offset
            if offset + bits > 64:
                value |= words[word + 1] << (64 - offset)
            value &= (1 << bits) - 1
            state = value if palette is None else palette[value]
            assert state == expected_state, f"restart chunk contains state {state}, expected {expected_state}"
            assert at + 4096 <= data_end, "chunk section retains block and sky light arrays"
            return
        at += 4096
    raise AssertionError("target section missing from chunk data")


def packet_for_block_place(x, y, z, hand=0):
    return bytes([0x1f]) + position_pack(x, y, z) + vi(1) + vi(hand) + struct.pack(">fff", .5, 1.0, .5)


def creative_slot(slot, item, count=1, damage=0, nbt=b"\x00"):
    return bytes([0x1b]) + struct.pack(">hhBh", slot, item, count, damage) + nbt


def seek_block_change(sock, threshold, target, state):
    while True:
        packet_id, payload = recv_packet(sock, threshold)
        if packet_id == 0x0b:
            location, actual_state, exact = block_change(payload)
            assert exact, "Block Change packet has no trailing bytes"
            if location == target:
                assert actual_state == state, f"block change reports state {actual_state}, expected {state}"
                return


def move_player(sock, threshold, x, y=63.0, z=0.5):
    movement = bytes([0x0d]) + struct.pack(">dddB", x, y, z, 1)
    sock.sendall(compressed_packet(movement, threshold))


def collect_chunk_transitions(sock, threshold, packet_id, count):
    observed = []
    while len(observed) < count:
        actual_id, payload = recv_packet(sock, threshold)
        if actual_id == 0x2e:  # Initial Player Info can follow synchronous chunks.
            continue
        if actual_id != packet_id:
            raise AssertionError(
                f"expected transition packet 0x{packet_id:02x}, got 0x{actual_id:02x}"
            )
        assert len(payload) >= 8, "chunk transition includes x and z coordinates"
        observed.append(struct.unpack(">ii", payload[:8]))
    return observed


def assert_login_rejected(sock):
    """Admission can close directly, or negotiate compression before disconnect."""
    if sock.recv(1, socket.MSG_PEEK) == b"":
        return
    packet_id, payload = recv_packet(sock)
    if packet_id == 0x03:
        threshold, end = read_varint(payload)
        assert end == len(payload) and 0 <= threshold <= 2**21, "bounded compression negotiation"
        if sock.recv(1, socket.MSG_PEEK) == b"":
            return
        packet_id, payload = recv_packet(sock, threshold)
    assert packet_id == 0x00, "player cap must reject before Login Success"
    reason, end = read_string(payload)
    assert end == len(payload) and isinstance(json.loads(reason), dict), "valid login disconnect component"
    assert sock.recv(1) == b"", "rejected login closes its connection"


def chat_text(payload):
    raw, at = read_string(payload)
    assert at + 1 == len(payload), "Chat Message packet contains exactly one position byte"
    return json.loads(raw).get("text", "")


def close_server(proc):
    if proc.poll() is None:
        proc.terminate()
    try:
        _, stderr = proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        _, stderr = proc.communicate()
        raise TimeoutError("server shutdown exceeded five seconds")
    message = stderr.decode(errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"server exited {proc.returncode}: {message}")
    sanitizer_markers = ("ERROR: AddressSanitizer", "AddressSanitizer:DEADLYSIGNAL", "runtime error:", "WARNING: ThreadSanitizer", "ThreadSanitizer:", "LeakSanitizer")
    if any(marker in message for marker in sanitizer_markers):
        raise RuntimeError(f"server stderr contains a sanitizer report: {message}")


def launch_server(args, world):
    proc = subprocess.Popen([args.server, "--host", args.host, "--port", str(args.port), "--world", world], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(100):
        try:
            sock = socket.create_connection((args.host, args.port), timeout=.25)
            return proc, sock
        except OSError:
            if proc.poll() is not None:
                _, stderr = proc.communicate()
                raise RuntimeError(stderr.decode(errors="replace"))
            time.sleep(.05)
    close_server(proc)
    raise TimeoutError("restarted server did not accept connections")


def restart_server(args, world):
    proc, sock = launch_server(args, world)
    sock.close()
    return proc


def run_project_step(sock, args):
    sock.settimeout(2)
    if args.stage == "10":
        # A TCP connect can complete while waiting in the kernel's listen
        # backlog. Seeing EOF after a half-close requires a session handler.
        with sock:
            sock.shutdown(socket.SHUT_WR)
            assert sock.recv(1) == b"", "server closes after the client sends EOF"
        with socket.create_connection((args.host, args.port), timeout=2) as next_peer:
            next_peer.shutdown(socket.SHUT_WR)
            assert next_peer.recv(1) == b"", "server accepts another client without restarting"
        return ["handle-client-eof", "accept-another-client", "clean-shutdown"]

    def handshake(version):
        return packet(bytes([0]) + vi(version) + string(args.host) + args.port.to_bytes(2, "big") + vi(1))

    with sock:
        sock.sendall(handshake(339))
        assert sock.recv(1) == b"", "server closes on unsupported protocol 339"
    with socket.create_connection((args.host, args.port), timeout=2) as malformed:
        malformed.sendall(packet(bytes([0]) + vi(340) + string(args.host)))
        assert malformed.recv(1) == b"", "server closes on a truncated handshake payload"
    with socket.create_connection((args.host, args.port), timeout=2) as supported:
        supported.sendall(handshake(340))
        supported.settimeout(.25)
        try:
            response = supported.recv(1)
        except TimeoutError:
            pass  # A valid handshake leaves the connection open for the next packet.
        else:
            assert response != b"", "server closes a valid protocol 340 handshake"
            raise AssertionError("server replied before the client sent a status request")
    return ["reject-unsupported-protocol-version", "reject-truncated-handshake", "keep-valid-session-open"]


def run_wire_case(sock, args, world, proc_ref):
    sock.settimeout(8)
    if args.stage == "60":
        sock.sendall(bytes([0x80, 0x80, 0x80, 0x80, 0x10]))
        assert sock.recv(1) == b"", "server closes on an overlong frame VarInt"
        sock.close()
        for _ in range(12):
            churn = socket.create_connection((args.host, args.port), timeout=2)
            do_status(churn, args.host, args.port)
            churn.close()
        slow = socket.create_connection((args.host, args.port), timeout=2)
        login = bytes([0]) + vi(340) + string(args.host) + args.port.to_bytes(2, "big") + vi(2)
        slow.sendall(packet(login) + packet(bytes([0]) + string("SlowReader")))
        responsive = socket.create_connection((args.host, args.port), timeout=2)
        do_status(responsive, args.host, args.port)
        responsive.close()
        slow.close()
        return ["reject-overlong-frame-varint", "connection-churn", "slow-reader-keeps-event-loop-responsive"]
    if args.stage in {"25", "26", "59"}:
        threshold = begin_login(sock, args.host, args.port, "BlocksmithA",
                                require_compression=args.stage == "59")
        checks = ["protocol-340-login-success", "join-game"]
        if threshold is not None:
            checks.append("compression-negotiation-256")
        if args.stage == "26":
            chunks = 0
            while chunks < 81:
                packet_id, _ = recv_packet(sock, threshold)
                chunks += packet_id == 0x20
            move_player(sock, threshold, 2.5)
            move_player(sock, threshold, 16.5)
            unloaded = collect_chunk_transitions(sock, threshold, 0x1d, 9)
            assert set(unloaded) == {(-4, z) for z in range(-4, 5)}, "eastward move unloads the clipped western edge"
            move_player(sock, threshold, 0.5)
            reloaded = collect_chunk_transitions(sock, threshold, 0x20, 9)
            assert set(reloaded) == {(-4, z) for z in range(-4, 5)}, "return move reloads exactly the visible western edge"
            move_player(sock, threshold, -0.25)
            negative_edge = collect_chunk_transitions(sock, threshold, 0x1d, 9)
            assert set(negative_edge) == {(4, z) for z in range(-4, 5)}, "negative sub-block position floors to chunk -1 and unloads east edge"
            move_player(sock, threshold, 0.5)
            reloaded_east = collect_chunk_transitions(sock, threshold, 0x20, 9)
            assert set(reloaded_east) == {(4, z) for z in range(-4, 5)}, "return from negative chunk reloads exactly the eastern edge"
            checks += ["81-chunk-9x9-world-stream", "same-center-move-does-not-change-interest-set", "cross-border-unloads-nine-clipped-chunks", "return-reloads-nine-chunks", "negative-floor-chunk-transition"]
        elif args.stage == "59":
            while True:
                packet_id, _, compressed = recv_packet(sock, threshold, include_compression=True)
                if packet_id == 0x20 and compressed:
                    break
            checks.append("compressed-chunk-after-threshold")
        return checks
    if args.stage == "27":
        threshold = begin_login(sock, args.host, args.port, "BlocksmithMove")
        chunks = 0
        while chunks < 81:
            packet_id, _ = recv_packet(sock, threshold)
            chunks += packet_id == 0x20
        movement = bytes([0x0d]) + struct.pack(">dddB", 12.25, 70.0, -9.5, 1)
        sock.sendall(compressed_packet(movement, threshold))
        invalid = bytes([0x0d]) + struct.pack(">dddB", float("nan"), 70.0, -9.5, 1)
        sock.sendall(compressed_packet(invalid, threshold))
        probe = socket.create_connection((args.host, args.port), timeout=2)
        probe.settimeout(2)
        try:
            do_status(probe, args.host, args.port)
        finally:
            probe.close()
        # The offline production-handler probe verifies the unchanged player
        # snapshot; the wire check observes responsiveness, not a drop/close policy.
        return ["single-client-movement-input", "responsive-after-invalid-movement"]
    if args.stage == "28":
        first = sock
        first_threshold = begin_login(first, args.host, args.port, "BlocksmithA")
        second = socket.create_connection((args.host, args.port), timeout=2)
        second.settimeout(8)
        second_threshold = begin_login(second, args.host, args.port, "BlocksmithB")
        entity_spawn = drain_to_packet(second, second_threshold, 0x05)
        entity_id, _ = read_varint(entity_spawn)
        first_spawn = drain_to_packet(first, first_threshold, 0x05)
        first_seen_id, _ = read_varint(first_spawn)
        assert first_seen_id != entity_id, "different players have different entity IDs"
        checks = ["two-independent-logins", "mutual-player-spawn"]
        if args.stage == "28":
            movement = bytes([0x0d]) + struct.pack(">dddB", 12.25, 70.0, -9.5, 1)
            first.sendall(compressed_packet(movement, first_threshold))
            while True:
                packet_id, payload = recv_packet(second, second_threshold)
                if packet_id == 0x4c:
                    replicated_id, at = read_varint(payload)
                    coords = struct.unpack(">ddd", payload[at:at + 24])
                    assert replicated_id == entity_id, "movement keeps the stable entity ID"
                    assert coords == (12.25, 70.0, -9.5), f"unexpected replicated position: {coords}"
                    break
            checks.append("movement-replicates-to-second-client")
            if not args.project_step:
                first.sendall(compressed_packet(bytes([0x02]) + string("/stats"), first_threshold))
                while True:
                    packet_id, payload = recv_packet(first, first_threshold)
                    if packet_id == 0x0f and "Stats:" in chat_text(payload):
                        assert "joins=2" in chat_text(payload) and "moves=1" in chat_text(payload), "stats report accepted logins and movement"
                        break
                checks.append("stats-snapshot-counts-accepted-movement")
        first.close()
        second.close()
        return checks
    if args.stage in {"29", "31"}:
        name = "BlocksmithSave" if args.stage == "31" else "BlocksmithA"
        threshold = begin_login(sock, args.host, args.port, name)
        sock.sendall(compressed_packet(bytes([0x1a]) + struct.pack(">h", 0), threshold))
        sock.sendall(compressed_packet(creative_slot(36, 20), threshold))
        target = (2, 65, 2) if args.stage == "31" else (0, 63, 0)
        sock.sendall(compressed_packet(packet_for_block_place(target[0], target[1] - 1, target[2]), threshold))
        seek_block_change(sock, threshold, target, 320)
        if args.stage == "29":
            dig = bytes([0x14]) + vi(2) + position_pack(*target) + b"\x01"
            sock.sendall(compressed_packet(dig, threshold))
            seek_block_change(sock, threshold, target, 0)
            sock.sendall(compressed_packet(creative_slot(36, 6), threshold))
            rejected_target = (1, 63, 0)
            sock.sendall(compressed_packet(packet_for_block_place(1, 62, 0), threshold))
            sock.settimeout(.35)
            try:
                while True:
                    packet_id, payload = recv_packet(sock, threshold)
                    if packet_id == 0x0b:
                        location, _, _ = block_change(payload)
                        assert location != rejected_target, "unsupported item cannot edit the world"
            except socket.timeout:
                pass
            sock.close()
            return ["creative-item-place", "authoritative-break", "unsupported-item-rejected"]
        sock.sendall(compressed_packet(bytes([0x02]) + string("/save"), threshold))
        while True:
            packet_id, payload = recv_packet(sock, threshold)
            if packet_id == 0x0f and "World saved" in chat_text(payload):
                break
        sock.close()
        close_server(proc_ref[0])
        proc_ref[0] = None
        restarted_proc, restarted = launch_server(args, world)
        proc_ref[0] = restarted_proc
        restarted.settimeout(8)
        restart_threshold = begin_login(restarted, args.host, args.port, "BlocksmithReload")
        while True:
            packet_id, payload = recv_packet(restarted, restart_threshold)
            if packet_id == 0x20 and len(payload) >= 9 and struct.unpack(">ii", payload[:8]) == (0, 0):
                verify_chunk_block(payload, *target, 320)
                break
        restarted.close()
        return ["creative-edit", "explicit-save-acknowledged", "edit-survives-restart-and-chunk-stream"]
    if args.stage == "30":
        first = sock
        first_threshold = begin_login(first, args.host, args.port, "BlocksmithA")
        second = socket.create_connection((args.host, args.port), timeout=2)
        second.settimeout(8)
        second_threshold = begin_login(second, args.host, args.port, "BlocksmithB")
        drain_to_packet(second, second_threshold, 0x05)
        overflow = socket.create_connection((args.host, args.port), timeout=2)
        overflow.settimeout(4)
        login_handshake = bytes([0]) + vi(340) + string(args.host) + args.port.to_bytes(2, "big") + vi(2)
        overflow.sendall(packet(login_handshake) + packet(bytes([0]) + string("BlocksmithC")))
        assert_login_rejected(overflow)
        overflow.close()
        first.sendall(compressed_packet(bytes([0x02]) + string("hello Blocksmith"), first_threshold))
        while True:
            packet_id, payload = recv_packet(second, second_threshold)
            if packet_id == 0x0f:
                assert "<BlocksmithA> hello Blocksmith" in chat_text(payload), "chat reaches the second client"
                break
        multiline = "line one\nline two\tend"
        first.sendall(compressed_packet(bytes([0x02]) + string(multiline), first_threshold))
        expected_multiline = "<BlocksmithA> " + multiline
        for recipient, threshold in ((first, first_threshold), (second, second_threshold)):
            while True:
                packet_id, payload = recv_packet(recipient, threshold)
                if packet_id == 0x0f and chat_text(payload) == expected_multiline:
                    break
        first.sendall(compressed_packet(bytes([0x02]) + string("/setblock 1 65 1 4"), first_threshold))
        seek_block_change(first, first_threshold, (1, 65, 1), 64)
        seek_block_change(second, second_threshold, (1, 65, 1), 64)
        while True:
            packet_id, payload = recv_packet(first, first_threshold)
            if packet_id == 0x0f and "Block changed" in chat_text(payload):
                break
        first.sendall(compressed_packet(bytes([0x02]) + string("/pos"), first_threshold))
        while True:
            packet_id, payload = recv_packet(first, first_threshold)
            if packet_id == 0x0f and "Position:" in chat_text(payload):
                break
        checks = ["two-client-chat-broadcast", "configured-player-cap", "json-escaped-newline-tab-preserved-for-both-clients",
                  "peer-sees-authoritative-setblock", "setblock-command-update", "position-command-response"]
        if not args.project_step:
            first.sendall(compressed_packet(bytes([0x02]) + string("/stats"), first_threshold))
            while True:
                packet_id, payload = recv_packet(first, first_threshold)
                if packet_id == 0x0f and "Stats:" in chat_text(payload):
                    text = chat_text(payload)
                    assert "joins=2" in text and "online=2" in text and "edits=1" in text and "chats=5" in text, f"unexpected server statistics: {text}"
                    break
            checks.append("stats-count-joins-edits-and-chat-packets")
        second.close()
        first.close()
        return checks
    if args.stage == "11":
        bad = socket.create_connection((args.host, args.port), timeout=2)
        invalid = bytes([0]) + vi(339) + string(args.host) + args.port.to_bytes(2, "big") + vi(1)
        bad.sendall(packet(invalid))
        assert bad.recv(1) == b"", "server rejects unsupported protocol version 339"
        bad.close()
    do_status(sock, args.host, args.port, fragmented=args.stage == "09",
              address="blocksmith-µ.local" if args.stage == "08" else None)
    if args.stage == "08":
        check_invalid_utf8(args.host, args.port)
    checks = ["varint-roundtrip-on-wire", "tcp-loopback-accept", "handshake-state-transition", "status-json-and-ping-pong"]
    if args.stage == "08":
        checks += ["valid-utf8-handshake-host", "reject-malformed-utf8"]
    if args.stage == "09":
        checks += ["fragmented-handshake", "coalesced-request-and-ping"]
    if args.stage == "11":
        checks.append("reject-unsupported-protocol-version")
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=str(pathlib.Path(__file__).resolve().parent.parent / "build" / "blocksmith-server"))
    ap.add_argument("--stage", default="12")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--project-step", action="store_true", help="check the stage without features introduced later")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=25565)
    args = ap.parse_args()
    if args.project_step and args.stage not in {"10", "11", "28", "30"}:
        ap.error("--project-step is available for stages 10, 11, 28, and 30")
    if args.stage not in SUPPORTED_STAGES:
        print(json.dumps({"status": "missing", "cases": [{"name": "stage-contract", "status": "missing", "reason": "no independent wire contract is implemented for this stage"}]}, sort_keys=True))
        return 1
    if not os.path.exists(args.server):
        print(json.dumps({"status": "missing", "cases": [{"name": "server-binary", "status": "missing", "reason": f"server executable missing: {args.server}"}], "stage": args.stage}, sort_keys=True))
        return 1
    try:
        with socket.socket() as probe:
            probe.bind((args.host, 0))
            if args.port == 25565:
                args.port = probe.getsockname()[1]
    except PermissionError as exc:
        print(json.dumps({"status": "unsupported", "cases": [{"name": "loopback-socket", "status": "unsupported", "reason": f"sandbox denied socket access: {exc}"}], "stage": args.stage}, sort_keys=True))
        return 1
    world = tempfile.TemporaryDirectory(prefix="blocksmith-wire-world-")
    proc_ref = [None]
    result = {"status": "failed", "cases": [], "stage": args.stage, "server": args.server}
    try:
        proc_ref[0], sock = launch_server(args, world.name)
        checks = (run_project_step(sock, args) if args.project_step and args.stage in {"10", "11"}
                  else run_wire_case(sock, args, world.name, proc_ref))
        result = {"status": "passed", "cases": [{"name": name, "status": "passed"} for name in checks], "stage": args.stage, "server": args.server}
    except Exception as exc:
        contract = {"25": "login-wire", "26": "chunk-stream-wire", "27": "movement-input-wire", "28": "movement-replication-wire", "29": "creative-edit-wire", "30": "chat-command-wire", "31": "persistence-restart-wire", "59": "compression-wire", "60": "malformed-load-wire"}.get(args.stage, "status-ping-wire")
        if args.project_step and args.stage in {"10", "11"}:
            contract = "tcp-listener" if args.stage == "10" else "handshake-validation"
        result = {"status": "failed", "cases": [{"name": contract, "status": "failed", "reason": str(exc)}], "stage": args.stage, "server": args.server}
    finally:
        if proc_ref[0] is not None:
            try:
                close_server(proc_ref[0])
            except Exception as exc:
                result = {"status": "failed", "cases": [{"name": "server-shutdown", "status": "failed", "reason": str(exc)}], "stage": args.stage, "server": args.server}
        world.cleanup()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
