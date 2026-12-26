"""When to shut the Pi down because the battery is empty, with no ROS.

The pack's protection board cuts everything at once when it's empty, and a Pi
that loses power while it writes can damage its SD card. So we shut down
before that, but late enough that a person can still drive the rover home
(deploy/pi/README.md).
"""

import pathlib


class ShutdownTimer:
    """True once the pack has been critical for critical_s, or the ESP32 has stopped the wheels for low voltage for empty_s."""

    def __init__(self, critical_s=300.0, empty_s=30.0):
        if not (critical_s > 0 and empty_s > 0):
            raise ValueError(f"both times must be above 0 s, got {critical_s} and {empty_s}")
        self.limits = {"critical": critical_s, "empty": empty_s}
        self.since = {"critical": None, "empty": None}

    def update(self, now_s, critical=None, empty=None):
        """Take what's known now. None leaves that part as it was. Times are seconds on a clock that only moves forward."""
        for name, state in (("critical", critical), ("empty", empty)):
            if state is False:
                self.since[name] = None
            elif state and self.since[name] is None:
                self.since[name] = now_s
        return any(since is not None and now_s - since >= self.limits[name] for name, since in self.since.items())


def request(path):
    """Ask twinrover-poweroff.path for a shutdown. False if this machine isn't set up for it, such as a PC."""
    target = pathlib.Path(path)
    if not target.parent.is_dir():
        return False
    target.touch()
    return True
