"""The firmware's frames against twinrover_base's protocol.py, both ways.

Each side has its own tests against docs/base-protocol.md. These check that
the C and the Python agree byte for byte, so the ESP32 and the Pi can't
drift apart.
"""

import random
import subprocess

import pytest

from twinrover_base import link, protocol


def tool(host_build, *args):
    return subprocess.run([str(host_build / "frame_tool"), *args], check=True, capture_output=True, text=True).stdout


def test_every_frame_the_esp32_sends_reads_on_the_pi(host_build):
    frames = dict(line.split() for line in tool(host_build, "samples").splitlines())
    base = link.Base()
    decoded = {}
    for name, hex_frame in frames.items():
        wire = bytes.fromhex(hex_frame)
        assert wire.endswith(b"\x00") and b"\x00" not in wire[:-1]
        decoded[name] = protocol.decode(wire[:-1])
        assert base.feed(wire[:-1])[1], name
    assert decoded["WHEEL_STATE"] == (protocol.WHEEL_STATE, 1, pytest.approx((0.5, -1.0, 3.0, -3.1, 1.0, 2.5, -3.0, 12.75)))
    assert decoded["BATTERY"] == (protocol.BATTERY, 7, (11.5, -1.25))
    assert decoded["IMU"] == (protocol.IMU, 65535, pytest.approx((0, 0, 0.70710677, 0.70710677, 0.1, -0.2, 0.3, 0, 0.5, 9.81)))
    assert decoded["STATUS"] == (protocol.STATUS, 0, (protocol.BUMPER_LEFT | protocol.E_STOP_RC,))
    assert decoded["FIRMWARE"][:2] == (protocol.FIRMWARE, 300)
    assert protocol.firmware_text(decoded["FIRMWARE"][2]) == "0.1.2 (1a2b3c4d+) on twinrover_v1_rA"
    assert decoded["HEALTH"] == (protocol.HEALTH, 12, (protocol.STALLED, 0x5, 0x4, protocol.NO_BATTERY, 700, 3))
    assert decoded["RC"] == (protocol.RC, 13, (1, 0.5, -0.25))
    # And the same bytes as Python writes for the same values.
    assert bytes.fromhex(frames["BATTERY"]) == protocol.encode(protocol.BATTERY, 7, 11.5, -1.25)
    assert bytes.fromhex(frames["STATUS"]) == protocol.encode(protocol.STATUS, 0, 0x09)
    assert bytes.fromhex(frames["FIRMWARE"]) == protocol.encode(protocol.FIRMWARE, 300, 0, 1, 2, b"1a2b3c4d+", b"twinrover_v1_rA")


def test_the_reasons_are_the_same_on_both_ends(host_build):
    assert tuple(tool(host_build, "reasons").splitlines()) == protocol.REASONS


@pytest.mark.parametrize("left, right, seq", [(0.0, 0.0, 0), (3.25, -3.25, 1), (13.0, 12.5, 65535), (-0.001, 1e-6, 4242)])
def test_the_esp32_reads_the_pis_wheel_commands(host_build, left, right, seq):
    base = link.Base()
    base.seq = seq
    frame = base.wheel_command(left, right)[:-1]
    kind, got_seq, got_left, got_right = tool(host_build, "decode", frame.hex()).split()
    assert (int(kind), int(got_seq)) == (protocol.WHEEL_CMD, seq)
    assert (float(got_left), float(got_right)) == pytest.approx((left, right), rel=1e-6, abs=1e-9)


def test_both_ends_refuse_the_same_broken_frames(host_build):
    good = protocol.encode(protocol.WHEEL_CMD, 9, 1.0, 2.0)[:-1]
    raw = protocol.cobs_decode(good)
    broken = {
        "bad CRC": protocol.cobs_encode(raw[:-1] + bytes([raw[-1] ^ 1])),
        "other protocol version": protocol.cobs_encode(b"\x02" + raw[1:-2] + protocol.CRC.pack(protocol.crc16(b"\x02" + raw[1:-2]))),
        "unknown type": protocol.cobs_encode(b"\x01\x42" + raw[2:-2] + protocol.CRC.pack(protocol.crc16(b"\x01\x42" + raw[2:-2]))),
        "wrong body size": protocol.cobs_encode(raw[:-3] + protocol.CRC.pack(protocol.crc16(raw[:-3]))),
        "too short": protocol.cobs_encode(b"\x01\x81"),
        "bad COBS": bytes([0x09, 0x01, 0x02]),
    }
    for name, frame in broken.items():
        assert tool(host_build, "decode", frame.hex()).strip() == f"error {name}"
        with pytest.raises(protocol.FrameError):
            protocol.decode(frame)


def test_cobs_and_the_crc_match_on_random_data(host_build):
    rng = random.Random(20261214)
    for length in [0, 1, 253, 254, 255, 508, 600] + [rng.randrange(1, 700) for _ in range(30)]:
        data = bytes(rng.choice([0, rng.randrange(1, 256)]) for _ in range(length))
        assert bytes.fromhex(tool(host_build, "cobs", data.hex()).strip()) == protocol.cobs_encode(data)
        assert int(tool(host_build, "crc", data.hex())) == protocol.crc16(data)


def test_both_splitters_cut_a_stream_the_same_way(host_build):
    rng = random.Random(7)
    stream = b"".join([
        b"\x00\x00", protocol.encode(protocol.WHEEL_CMD, 1, 1.0, 1.0), b"\x11" * 300, b"\x00",
        bytes(rng.randrange(256) for _ in range(500)), protocol.encode(protocol.STATUS, 2, 1),
    ])
    out = tool(host_build, "split", stream.hex()).split()
    splitter = protocol.Splitter()
    assert out[:-2] == [frame.hex() for frame in splitter.feed(stream)]
    assert out[-2:] == ["overflows", str(splitter.overflows)]
