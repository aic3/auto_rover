"""When to shut the Pi down because the battery is empty, with no ROS.

The pack's protection board cuts everything at once when it's empty, and a Pi
that loses power while it writes can damage its SD card. So we shut down
before that, but late enough that a person can still drive the rover home
(deploy/pi/README.md).
"""

import pathlib

# The ESP32 reads the pack twice a second. After this long without a reading
# the times start over, so an old one can't shut the Pi down.
GAP_S = 5.0


class ShutdownTimer:
    """True once the pack has been critical for critical_s, or too empty to drive for empty_s."""

    def __init__(self, critical_s=300.0, empty_s=30.0):
        if not (critical_s > 0 and empty_s > 0):
            raise ValueError(f"both times must be above 0 s, got {critical_s} and {empty_s}")
        self.limits = (critical_s, empty_s)
        self.since = [None, None]
        self.at = None

    def update(self, now_s, critical, empty):
        """Call it for each good battery reading. Times are seconds on a clock that only moves forward."""
        if self.at is not None and now_s - self.at > GAP_S:
            self.since = [None, None]
        self.at = now_s
        for i, state in enumerate((critical, empty)):
            if not state:
                self.since[i] = None
            elif self.since[i] is None:
                self.since[i] = now_s
        return any(since is not None and now_s - since >= limit for since, limit in zip(self.since, self.limits))


def request(path):
    """Ask twinrover-poweroff.path for a shutdown. False if this machine isn't set up for it, such as a PC."""
    target = pathlib.Path(path)
    try:
        target.touch()
    except OSError:   # no such folder, or it belongs to another user
        return False
    return True
