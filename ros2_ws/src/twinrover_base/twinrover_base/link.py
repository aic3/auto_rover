"""The ESP32 link: frames in and out over serial or UDP, with no ROS (ADR 0011).

    link = open_link("udp", port=8888)       # the ESP32 sends to the Pi's port 8888
    link = open_link("serial", device="/dev/ttyACM0", baud=921600)

UDP binds the port and answers whichever address sent the last good frame,
so the ESP32's address needn't be configured. Serial needs pyserial, which we
import only when you ask for serial.
"""

import socket

from twinrover_base import protocol

TRANSPORTS = ("serial", "udp")
DEFAULT_DEVICE = "/dev/ttyACM0"   # the ESP32-S3's USB serial on the Pi
DEFAULT_BAUD = 921600
DEFAULT_PORT = 8888


class UdpLink:
    def __init__(self, port=DEFAULT_PORT, host="0.0.0.0"):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.sock.bind((host, port))
        self.peer = None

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

    def answer(self, source):
        """Send to source from now on. Called after a frame from it decodes."""
        self.peer = source

    def write(self, data):
        """False if no ESP32 has sent a good frame yet, so there's nowhere to send."""
        if self.peer is None:
            return False
        self.sock.sendto(data, self.peer)
        return True

    def close(self):
        self.sock.close()


class SerialLink:
    def __init__(self, device=DEFAULT_DEVICE, baud=DEFAULT_BAUD):
        import serial   # python3-serial, only needed for this transport

        self.port = serial.Serial(device, baud, timeout=0, write_timeout=0)
        self.splitter = protocol.Splitter()

    def read(self):
        waiting = self.port.in_waiting
        return [(frame, None) for frame in self.splitter.feed(self.port.read(waiting) if waiting else b"")]

    def answer(self, source):
        pass

    def write(self, data):
        self.port.write(data)
        return True

    def close(self):
        self.port.close()


def open_link(transport, device=DEFAULT_DEVICE, baud=DEFAULT_BAUD, port=DEFAULT_PORT):
    if transport == "udp":
        return UdpLink(port)
    if transport == "serial":
        return SerialLink(device, baud)
    raise ValueError(f"transport must be one of {TRANSPORTS}, got {transport!r}")


class Base:
    """The rover side of the link: decodes the ESP32's frames and encodes wheel commands.

    feed() turns frames into ("wheels", positions, velocities) and ("battery",
    voltage, current) events. Bad frames are counted, never raised, since a
    noisy cable shouldn't stop the node.
    """

    def __init__(self):
        self.seq = 0
        self.received = 0
        self.bad = 0
        self.last_error = None
        self.counter = protocol.SeqCounter()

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
            return ("wheels", list(values[:4]), list(values[4:])), True
        if kind == protocol.BATTERY:
            return ("battery", values[0], values[1]), True
        # A Pi-to-ESP32 type coming back means a loop or a mixed-up cable.
        self.bad += 1
        self.last_error = f"frame type 0x{kind:02x} only goes to the ESP32"
        return None, False

    def wheel_command(self, left_rad_s, right_rad_s):
        frame = protocol.encode(protocol.WHEEL_CMD, self.seq, left_rad_s, right_rad_s)
        self.seq = (self.seq + 1) & 0xFFFF
        return frame
