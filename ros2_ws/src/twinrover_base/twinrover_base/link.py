"""The ESP32 link: frames in and out over serial or UDP, with no ROS (ADR 0011).

    link = open_link("udp", port=8888)       # the ESP32 sends to the Pi's port 8888
    link = open_link("serial", device="/dev/ttyACM0", baud=921600)
    link = open_link("serial")               # find_device()

UDP binds the port and talks to the first address that sends it a good
frame, so the ESP32's address needn't be configured. It keeps that address
until it has been silent for hold_s, then takes the next one, so an ESP32
that restarts on a new port is found again and a second sender can't take
over a live link. Serial needs pyserial, which we
import only when you ask for serial.
"""

import os
import socket

from twinrover_base import protocol

TRANSPORTS = ("serial", "udp")
FIXED_DEVICE = "/dev/twinrover-esp32"   # the name deploy/pi's udev rule gives it
DEFAULT_DEVICE = "/dev/ttyACM0"   # the ESP32-S3's USB serial on a machine without that rule
DEFAULT_BAUD = 921600
DEFAULT_PORT = 8888


def find_device():
    """The ESP32's serial device: the fixed name if this machine has it, /dev/ttyACM0 if not."""
    return FIXED_DEVICE if os.path.exists(FIXED_DEVICE) else DEFAULT_DEVICE


class UdpLink:
    def __init__(self, port=DEFAULT_PORT, host="0.0.0.0", hold_s=1.0):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.sock.bind((host, port))
        self.hold_s = hold_s
        self.peer = None
        self.peer_heard_s = None

    @property
    def address(self):
        return self.sock.getsockname()

    def read(self):
        """[(frame, source)] for every whole frame waiting, without their 0x00."""
        out = []
        while True:
            try:
                data, source = self.sock.recvfrom(2048)
            except BlockingIOError:
                return out
            # A datagram holds whole frames, so no frame carries over to the next one.
            out += [(frame, source) for frame in protocol.Splitter().feed(data + b"\x00")]

    def accepts(self, source, now_s):
        """True if a frame from source should be read: it's the peer, or there's none, or the peer went quiet."""
        return self.peer is None or source == self.peer or now_s - self.peer_heard_s > self.hold_s

    def answer(self, source, now_s):
        """Call after a good frame from source. True if source is a new peer."""
        new = source != self.peer
        self.peer, self.peer_heard_s = source, now_s
        return new

    def write(self, data):
        """False if no ESP32 has sent a good frame yet, so there's nowhere to send."""
        if self.peer is None:
            return False
        self.sock.sendto(data, self.peer)
        return True

    def close(self):
        self.sock.close()


class SerialLink:
    def __init__(self, device="", baud=DEFAULT_BAUD):
        import serial   # python3-serial, only needed for this transport

        self.port = serial.Serial(device or find_device(), baud, timeout=0, write_timeout=0)
        self.splitter = protocol.Splitter()

    def read(self):
        waiting = self.port.in_waiting
        return [(frame, None) for frame in self.splitter.feed(self.port.read(waiting) if waiting else b"")]

    def accepts(self, source, now_s):
        return True

    def answer(self, source, now_s):
        return False

    def write(self, data):
        self.port.write(data)
        return True

    def close(self):
        self.port.close()


def open_link(transport, device="", baud=DEFAULT_BAUD, port=DEFAULT_PORT, hold_s=1.0):
    if transport == "udp":
        return UdpLink(port, hold_s=hold_s)
    if transport == "serial":
        return SerialLink(device, baud)
    raise ValueError(f"transport must be one of {TRANSPORTS}, got {transport!r}")


def restarted(new_peer, last_frame_s, now_s, timeout_s):
    """True if a good frame at now_s should start the ESP32's counts over.

    That's a new UDP address, or a frame after timeout_s of silence: an ESP32
    that restarts on the same port, or on serial, comes back after a gap.
    """
    return new_peer or (last_frame_s is not None and now_s - last_frame_s > timeout_s)


class Base:
    """The rover side of the link: decodes the ESP32's frames and encodes wheel commands.

    feed() turns frames into ("wheels", positions, velocities, lost), ("battery",
    voltage, current), ("imu", quaternion, angular velocity, specific force),
    ("status", bumper, e_stop), ("firmware", text) and ("health", reason,
    stalled, gave up, missing, stalls, sensor restarts) and ("rc", on,
    forward, turn) events. lost is how
    many frames of any type the seq numbers say went missing since the last
    WHEEL_STATE. Bad frames are counted, never raised, since a noisy cable shouldn't stop the node.
    """

    def __init__(self):
        self.seq = 0
        self.received = 0
        self.bad = 0
        self.last_error = None
        self.counter = protocol.SeqCounter()
        self.lost_at_wheels = 0

    def restart(self):
        """Start the seq count over, as after the ESP32 restarts."""
        self.counter = protocol.SeqCounter()
        self.lost_at_wheels = 0

    def feed(self, frame):
        """(event or None, good) for one frame."""
        try:
            kind, seq, values = protocol.decode(frame)
        except protocol.FrameError as error:
            self.bad += 1
            self.last_error = str(error)
            return None, False
        self.received += 1
        self.counter.see(seq)
        if kind == protocol.WHEEL_STATE:
            lost, self.lost_at_wheels = self.counter.lost - self.lost_at_wheels, self.counter.lost
            return ("wheels", list(values[:4]), list(values[4:]), lost), True
        if kind == protocol.BATTERY:
            return ("battery", values[0], values[1]), True
        if kind == protocol.IMU:
            return ("imu", values[:4], values[4:7], values[7:]), True
        if kind == protocol.STATUS:
            flags = values[0]
            return ("status", bool(flags & protocol.BUMPERS), bool(flags & protocol.E_STOPS)), True
        if kind == protocol.FIRMWARE:
            return ("firmware", protocol.firmware_text(values)), True
        if kind == protocol.HEALTH:
            return ("health", *values), True
        if kind == protocol.RC:
            return ("rc", bool(values[0]), values[1], values[2]), True
        # A Pi-to-ESP32 type coming back means a loop or a mixed-up cable.
        self.bad += 1
        self.last_error = f"frame type 0x{kind:02x} only goes to the ESP32"
        return None, False

    def wheel_command(self, left_rad_s, right_rad_s):
        frame = protocol.encode(protocol.WHEEL_CMD, self.seq, left_rad_s, right_rad_s)
        self.seq = (self.seq + 1) & 0xFFFF
        return frame
