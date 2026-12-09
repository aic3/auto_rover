"""The tilt guard's rule: lock out autonomous driving while the rover leans too far.

A 2D lidar can't see slopes (design.md, "Indoor and outdoor"), so the IMU's
roll and pitch are the rover's only warning that it's driving up a bank or
tipping over a curb. scripts/tilt_guard runs this on imu/data and publishes
tilt_lock, a twist_mux lock that blocks Nav2, voice and the policy, but not
teleop, so a person can still drive the rover back to level ground.

Kept apart from the node so the rule and its tests don't need ROS.
"""

import math


def tilt_deg(x, y, z, w):
    """How far the rover's up axis leans from vertical, in degrees, from an orientation quaternion.

    It's roll and pitch together, so a lean of 15° to the side and 15° forward
    reads about 21°, not 15°. Yaw doesn't count. The quaternion needn't be
    normalized.
    """
    norm = x * x + y * y + z * z + w * w
    if not norm > 0 or not math.isfinite(norm):
        raise ValueError(f"not an orientation: ({x}, {y}, {z}, {w})")
    # The world z component of the body's z axis.
    up = 1.0 - 2.0 * (x * x + y * y) / norm
    return math.degrees(math.acos(max(-1.0, min(1.0, up))))


class TiltLatch:
    """Locks above max_deg, and unlocks once the tilt has stayed below clear_deg for clear_hold_s.

    It also locks while the IMU is silent for more than imu_timeout_s, before
    its first reading, and while imu/data arrives without an orientation,
    because then it can't tell. Times are seconds on any clock that only
    moves forward.
    """

    def __init__(self, max_deg, clear_deg, clear_hold_s, imu_timeout_s):
        if not 0 < clear_deg < max_deg < 90:
            raise ValueError(f"need 0 < clear_deg < max_deg < 90, got clear {clear_deg}, max {max_deg}")
        if clear_hold_s < 0 or not imu_timeout_s > 0:
            raise ValueError(f"need clear_hold_s >= 0 and imu_timeout_s > 0, got {clear_hold_s}, {imu_timeout_s}")
        self.max_deg, self.clear_deg = max_deg, clear_deg
        self.clear_hold_s, self.imu_timeout_s = clear_hold_s, imu_timeout_s
        self.tilted = False
        self.last_reading = None
        self.below_since = None
        self.last_tilt = None
        self.no_orientation_at = None

    def no_orientation(self, now):
        """Note a message at `now` that had no orientation (an all-zero quaternion)."""
        self.no_orientation_at = now

    def reading(self, tilt, now):
        """Take one tilt reading, in degrees, at time `now`."""
        self.last_reading, self.last_tilt = now, tilt
        self.no_orientation_at = None
        if tilt > self.max_deg:
            self.tilted, self.below_since = True, None
        elif self.tilted:
            if tilt < self.clear_deg:
                if self.below_since is None:
                    self.below_since = now
                if now - self.below_since >= self.clear_hold_s:
                    self.tilted, self.below_since = False, None
            else:
                self.below_since = None

    def status(self, now):
        """(kind, reason) for why driving is locked at `now`, or (None, None) when it isn't.

        The kind is one of "no_orientation", "waiting", "silent" or "tilted".
        It stays the same while the reason's numbers change, so the node can
        log each change of kind once.
        """
        if self.no_orientation_at is not None and now - self.no_orientation_at <= self.imu_timeout_s:
            return "no_orientation", "imu/data has no orientation"
        if self.last_reading is None:
            return "waiting", "no IMU reading yet"
        if now - self.last_reading > self.imu_timeout_s:
            return "silent", f"no IMU reading for {now - self.last_reading:.1f} s"
        if self.tilted:
            return "tilted", f"tilted {self.last_tilt:.1f} deg, over {self.max_deg:g}"
        return None, None

    def reason(self, now):
        """Why driving is locked at `now`, or None when it isn't."""
        return self.status(now)[1]

    def locked(self, now):
        return self.reason(now) is not None
