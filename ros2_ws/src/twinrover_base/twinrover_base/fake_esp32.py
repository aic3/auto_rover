"""A stand-in ESP32 on UDP, for the bringup smoke test and the tests here.

    python3 -m twinrover_base.fake_esp32 --port 8888 --seconds 60

It sends WHEEL_STATE, BATTERY, IMU, STATUS and HEALTH frames to the Pi's port at
--rate_hz: the wheels turning at 1 rad/s, the pack at 11.4 V, the IMU level
and still, no bumper or e-stop, and a stalled front left wheel in HEALTH. It sends its FIRMWARE frame first and
every 100 steps, as the real one does every 5 s. With --sticks it sends RC
frames too. It prints one line for each WHEEL_CMD
that comes back, so a test can see the commands arrive.
"""

import argparse
import socket
import sys
import time

from twinrover_base import protocol

VOLTAGE_V = 11.4    # 3.8 V a cell, 60 % on the proposed curve
CURRENT_A = -0.8    # discharging
WHEEL_RATE = 1.0    # rad/s
GRAVITY = 9.81      # m/s^2, the specific force a level IMU at rest reads on z
FIRMWARE = (0, 0, 0, b"fake", b"fake_esp32")
FIRMWARE_EVERY = 100   # steps
HEALTH = (protocol.STALLED, 0x1, 0, 0, 1, 0)   # the front left wheel, its first stall


class FakeEsp32:
    def __init__(self, host="127.0.0.1", port=8888, sticks=None):
        self.pi = (host, port)
        self.sticks = sticks
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.setblocking(False)
        self.seq = 0
        self.angle = 0.0
        self.steps = 0

    def send(self, kind, *values):
        self.sock.sendto(protocol.encode(kind, self.seq, *values), self.pi)
        self.seq = (self.seq + 1) & 0xFFFF

    def step(self, dt):
        if self.steps % FIRMWARE_EVERY == 0:
            self.send(protocol.FIRMWARE, *FIRMWARE)
        self.steps += 1
        self.angle += WHEEL_RATE * dt
        self.send(protocol.WHEEL_STATE, *[self.angle] * 4, *[WHEEL_RATE] * 4)
        self.send(protocol.BATTERY, VOLTAGE_V, CURRENT_A)
        self.send(protocol.IMU, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, GRAVITY)
        self.send(protocol.STATUS, 0)
        self.send(protocol.HEALTH, *HEALTH)
        if self.sticks:
            self.send(protocol.RC, 1, *self.sticks)

    def commands(self):
        """[(seq, left, right)] for every WHEEL_CMD waiting."""
        out = []
        while True:
            try:
                data, _ = self.sock.recvfrom(2048)
            except (BlockingIOError, ConnectionRefusedError):
                # Linux reports an earlier send to a closed port on the next call.
                return out
            for frame in protocol.Splitter().feed(data + b"\x00"):
                try:
                    kind, seq, values = protocol.decode(frame)
                except protocol.FrameError:
                    continue
                if kind == protocol.WHEEL_CMD:
                    out.append((seq, *values))

    def close(self):
        self.sock.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8888)
    parser.add_argument("--rate_hz", type=float, default=20.0)
    parser.add_argument("--seconds", type=float, default=120.0)
    parser.add_argument("--sticks", type=float, nargs=2, metavar=("FORWARD", "TURN"), help="also send RC frames with these")
    args = parser.parse_args(argv)
    fake = FakeEsp32(args.host, args.port, args.sticks)
    dt, end = 1.0 / args.rate_hz, time.monotonic() + args.seconds
    try:
        while time.monotonic() < end:
            try:
                fake.step(dt)
            except ConnectionRefusedError:
                pass   # nobody listening yet
            for seq, left, right in fake.commands():
                print(f"WHEEL_CMD seq={seq} left={left:.3f} right={right:.3f}", flush=True)
            time.sleep(dt)
    except KeyboardInterrupt:
        pass
    finally:
        fake.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
