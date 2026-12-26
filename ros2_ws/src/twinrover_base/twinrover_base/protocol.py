"""The wire protocol between the ESP32 and twinrover_base (ADR 0011).

Every frame is the same on serial and on UDP:

    COBS( version u8 | type u8 | seq u16 | body | crc16 u16 ) 0x00

Numbers are little-endian. The CRC is CRC-16/CCITT-FALSE (poly 0x1021, init
0xFFFF) over everything before it. COBS removes every zero byte from the
frame, so a single 0x00 ends it, and a reader that starts mid-stream finds
the next frame at the next zero. On UDP each datagram holds one or more whole
frames. docs/base-protocol.md is the reference for the firmware.
"""

import struct

VERSION = 1

# ESP32 to Pi.
WHEEL_STATE = 0x01   # 4 x f32 position (rad), 4 x f32 velocity (rad/s), in WHEEL_JOINTS order
BATTERY = 0x02       # f32 voltage (V), f32 current (A, negative while discharging)
IMU = 0x03           # f32 quaternion x, y, z, w, then 3 x f32 angular velocity (rad/s), 3 x f32 specific force (m/s^2)
STATUS = 0x04        # u8 flags, STATUS_* below
FIRMWARE = 0x05      # u8 major, minor, patch, then 12 bytes commit and 16 bytes board, ASCII padded with zeros
HEALTH = 0x06        # u8 reason (REASONS), u8 stalled wheels, u8 wheels that gave up, u8 missing sensors, u16 stalls, u16 sensor restarts
RC = 0x07            # u8 on, f32 forward, f32 turn (-1 to 1, forward and left positive): the transmitter's sticks
# Pi to ESP32.
WHEEL_CMD = 0x81     # f32 left, f32 right wheel speed (rad/s, forward positive)

# STATUS flags. A reader ignores bits it doesn't know.
BUMPER_LEFT = 0x01
BUMPER_RIGHT = 0x02
E_STOP_BUTTON = 0x04
E_STOP_RC = 0x08
BUMPERS = BUMPER_LEFT | BUMPER_RIGHT
E_STOPS = E_STOP_BUTTON | E_STOP_RC

# HEALTH's reason: why the wheels are stopped, or that they aren't. The
# firmware's safety_reason_name() has the same list (firmware/test/test_frames.py).
REASONS = (
    "driving",
    "no wheel command yet",
    "wheel commands stopped",
    "e-stop button",
    "RC e-stop or RC link lost",
    "e-stop cleared, waiting for the wheel commands to stop",
    "battery nearly empty",
    "a wheel stalled",
)
DRIVING, NO_COMMAND, STALE_COMMAND, STOP_BUTTON, STOP_RC, WAIT_FOR_QUIET, LOW_BATTERY, STALLED = range(len(REASONS))
# HEALTH's missing sensors.
NO_IMU = 0x01
NO_BATTERY = 0x02

WHEEL_JOINTS = ("front_left_wheel_joint", "front_right_wheel_joint", "rear_left_wheel_joint", "rear_right_wheel_joint")

BODIES = {
    WHEEL_STATE: struct.Struct("<8f"),
    BATTERY: struct.Struct("<2f"),
    IMU: struct.Struct("<10f"),
    STATUS: struct.Struct("<B"),
    FIRMWARE: struct.Struct("<3B12s16s"),
    HEALTH: struct.Struct("<4B2H"),
    RC: struct.Struct("<B2f"),
    WHEEL_CMD: struct.Struct("<2f"),
}
HEADER = struct.Struct("<BBH")
CRC = struct.Struct("<H")
# The longest frame we accept before COBS, so a stream with no zero can't grow without bound.
MAX_FRAME = 256


class FrameError(ValueError):
    pass


def firmware_text(values):
    """The FIRMWARE frame's values as one line, like "0.1.0 (1a2b3c4d) on twinrover_v1_rA"."""
    major, minor, patch, commit, board = values
    text = lambda raw: raw.split(b"\0", 1)[0].decode("ascii", "replace")  # noqa: E731
    return f"{major}.{minor}.{patch} ({text(commit) or 'unknown commit'}) on {text(board) or 'unknown board'}"


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return crc


def cobs_encode(data):
    out = bytearray()
    block = bytearray()
    for byte in data:
        if byte == 0:
            out.append(len(block) + 1)
            out += block
            block.clear()
        else:
            block.append(byte)
            if len(block) == 254:
                out.append(255)
                out += block
                block.clear()
    out.append(len(block) + 1)
    out += block
    return bytes(out)


def cobs_decode(data):
    out = bytearray()
    i = 0
    while i < len(data):
        code = data[i]
        if code == 0:
            raise FrameError("zero byte inside a COBS frame")
        block = data[i + 1:i + code]
        if len(block) != code - 1:
            raise FrameError("COBS block runs past the end of the frame")
        if 0 in block:
            raise FrameError("zero byte inside a COBS frame")
        out += block
        i += code
        # A block shorter than 254 bytes stands for a zero after it, except the last.
        if code != 255 and i < len(data):
            out.append(0)
    return bytes(out)


def encode(kind, seq, *values):
    """One frame, ready to write, ending in its 0x00."""
    body = BODIES[kind].pack(*values)
    payload = HEADER.pack(VERSION, kind, seq & 0xFFFF) + body
    return cobs_encode(payload + CRC.pack(crc16(payload))) + b"\x00"


def decode(frame):
    """(type, seq, values) from one frame without its trailing 0x00. Raises FrameError."""
    data = cobs_decode(frame)
    if len(data) < HEADER.size + CRC.size:
        raise FrameError(f"frame of {len(data)} bytes is too short")
    payload, (crc,) = data[:-CRC.size], CRC.unpack(data[-CRC.size:])
    if crc16(payload) != crc:
        raise FrameError("bad CRC")
    version, kind, seq = HEADER.unpack(payload[:HEADER.size])
    if version != VERSION:
        raise FrameError(f"protocol version {version}, we speak {VERSION}")
    body = payload[HEADER.size:]
    if kind not in BODIES:
        raise FrameError(f"unknown frame type 0x{kind:02x}")
    if len(body) != BODIES[kind].size:
        raise FrameError(f"type 0x{kind:02x} body is {len(body)} bytes, expected {BODIES[kind].size}")
    return kind, seq, BODIES[kind].unpack(body)


class Splitter:
    """Cuts a byte stream into frames at each 0x00, for serial reads that split or join frames."""

    def __init__(self, max_frame=MAX_FRAME):
        self.buffer = bytearray()
        self.max_encoded = max_frame + max_frame // 254 + 2
        self.overflows = 0
        self.skipping = False

    def feed(self, data):
        """The whole frames that data completes, without their 0x00. Empty frames are skipped."""
        frames = []
        for byte in data:
            if byte == 0:
                if self.buffer and not self.skipping:
                    frames.append(bytes(self.buffer))
                self.buffer.clear()
                self.skipping = False
            elif self.skipping:
                continue
            elif len(self.buffer) >= self.max_encoded:
                # No zero for too long: drop it all up to the next zero.
                self.buffer.clear()
                self.skipping = True
                self.overflows += 1
            else:
                self.buffer.append(byte)
        return frames


class SeqCounter:
    """Counts frames lost between two seq numbers, which wrap at 65536."""

    # More than this many missing, 20 s at 50 Hz, is more likely a restarted
    # sender than lost frames, so we don't count it.
    MAX_GAP = 1000

    def __init__(self):
        self.last = None
        self.lost = 0

    def see(self, seq):
        if self.last is not None:
            gap = (seq - self.last - 1) & 0xFFFF
            if gap <= self.MAX_GAP:
                self.lost += gap
        self.last = seq
