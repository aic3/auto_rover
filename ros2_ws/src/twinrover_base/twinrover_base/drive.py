"""Velocity commands to wheel speeds, on the Pi (ADR 0011).

The same rules as the Unity drive twin, so the rover and the sim turn alike:
StaleCommandFilter and SkidSteer in unity/Packages/com.twinrover.sim/Runtime/Core/Drive.
"""

import math

NS = 1_000_000_000
# A stamp this far in the future means the clocks disagree (ADR 0007).
FUTURE_TOLERANCE_S = 0.1
# Proposed in ADR 0007 until iteration 1 measures it as drive.cmd_max_age_s.
DEFAULT_MAX_AGE_S = 0.3

USE, USE_ZERO_STAMP, DROP_TOO_OLD, DROP_FROM_FUTURE = "use", "use_zero_stamp", "drop_too_old", "drop_from_future"


def check_age(stamp_ns, now_ns, max_age_s=DEFAULT_MAX_AGE_S):
    """The ADR 0007 verdict for a command stamped stamp_ns, received at now_ns. Whole nanoseconds, as in Unity."""
    if not 0 < max_age_s <= 3600:
        raise ValueError(f"max_age_s must be in (0, 3600] s, got {max_age_s}")
    if stamp_ns == 0:
        return USE_ZERO_STAMP
    age = now_ns - stamp_ns
    if age > round(max_age_s * NS):
        return DROP_TOO_OLD
    if age < -round(FUTURE_TOLERANCE_S * NS):
        return DROP_FROM_FUTURE
    return USE


def usable(verdict):
    return verdict in (USE, USE_ZERO_STAMP)


class SkidSteer:
    """Body twist to left and right wheel rim speeds, with the profile's limits."""

    def __init__(self, track, wheel_radius, max_speed, max_yaw_rate, max_wheel_speed):
        for name, value in (("track", track), ("wheel_radius", wheel_radius), ("max_speed", max_speed),
                            ("max_yaw_rate", max_yaw_rate), ("max_wheel_speed", max_wheel_speed)):
            if not (math.isfinite(value) and value > 0):
                raise ValueError(f"{name} must be a finite number above 0, got {value}")
        self.track, self.wheel_radius = track, wheel_radius
        self.max_speed, self.max_yaw_rate, self.max_wheel_speed = max_speed, max_yaw_rate, max_wheel_speed

    @classmethod
    def from_profile(cls, profile):
        g, d = profile["geometry"], profile["drive"]
        return cls(g["track"], g["wheel_radius"], d["max_speed"], d["max_yaw_rate"], d["max_wheel_speed"])

    def from_sticks(self, forward, turn):
        """(linear, angular) for the transmitter's sticks, each -1 to 1, or a stop if either isn't a number."""
        if not (math.isfinite(forward) and math.isfinite(turn)):
            return 0.0, 0.0
        return max(-1.0, min(1.0, forward)) * self.max_speed, max(-1.0, min(1.0, turn)) * self.max_yaw_rate

    def to_wheels(self, linear, angular):
        """(left, right) rim speeds in m/s. A NaN or infinite part stops the rover.

        A command that asks one wheel for more than max_wheel_speed slows both
        by the same factor, so a turn keeps its radius.
        """
        if not (math.isfinite(linear) and math.isfinite(angular)):
            return 0.0, 0.0
        v = max(-self.max_speed, min(self.max_speed, linear))
        w = max(-self.max_yaw_rate, min(self.max_yaw_rate, angular))
        left, right = v - w * self.track / 2, v + w * self.track / 2
        fastest = max(abs(left), abs(right))
        if fastest <= self.max_wheel_speed:
            return left, right
        scale = self.max_wheel_speed / fastest
        return left * scale, right * scale

    def wheel_rates(self, linear, angular):
        """(left, right) wheel speeds in rad/s, which the ESP32's PID tracks."""
        left, right = self.to_wheels(linear, angular)
        return left / self.wheel_radius, right / self.wheel_radius
