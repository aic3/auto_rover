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

    It also locks while the IMU is silent for more than imu_timeout_s, and
    before its first reading, because then it can't tell. Times are seconds
    on any clock that only moves forward.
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

    def reading(self, tilt, now):
        """Take one tilt reading, in degrees, at time `now`."""
        self.last_reading, self.last_tilt = now, tilt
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

    def reason(self, now):
        """Why driving is locked at `now`, or None when it isn't."""
        if self.last_reading is None:
            return "no IMU reading yet"
        if now - self.last_reading > self.imu_timeout_s:
            return f"no IMU reading for {now - self.last_reading:.1f} s"
        if self.tilted:
            return f"tilted {self.last_tilt:.1f} deg, over {self.max_deg:g}"
        return None

    def locked(self, now):
        return self.reason(now) is not None
