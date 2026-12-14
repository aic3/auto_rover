"""wheel/odom from the ESP32's wheel angles and speeds (ADR 0011).

The same model as the Unity encoder twin (WheelOdometry.cs in
unity/Packages/com.twinrover.sim/Runtime/Core/Drive): each side moves the
mean of its two wheels, and the pose integrates that at the heading halfway
through the step. The pose uses each angle's change since the last frame,
wrapped to [-pi, pi], so it needs no time step and a late frame over Wi-Fi
doesn't bend it. The twist comes from the wheel speeds the ESP32 measures.

Skid-steer wheels slip sideways in a turn, so the yaw rate from the
geometric track runs high (issue 112). The EKF reads only the forward speed
and takes the yaw rate from the IMU. Iteration 1 measures the effective
track. The covariances are the Unity twin's proposed ones.
"""

import math

# Standard deviations the EKF is told, proposed: m/s, rad/s, m and rad (EncoderSettings in Unity).
SPEED_STD, YAW_RATE_STD, POSITION_STD, YAW_STD = 0.03, 0.1, 0.1, 0.2
# The variance of a value the wheels don't measure, so nothing reads it as known.
UNKNOWN = 1e3


def diagonal(x, y, yaw):
    """A row-major 6x6 over x, y, z, roll, pitch, yaw. A std of 0 means not measured."""
    stds = (x, y, 0, 0, 0, yaw)
    cov = [0.0] * 36
    for i, std in enumerate(stds):
        cov[i * 7] = std * std if std > 0 else UNKNOWN
    return cov


POSE_COVARIANCE = diagonal(POSITION_STD, POSITION_STD, YAW_STD)
TWIST_COVARIANCE = diagonal(SPEED_STD, 0, YAW_RATE_STD)

FRONT_LEFT, FRONT_RIGHT, REAR_LEFT, REAR_RIGHT = range(4)


def wrap(angle):
    """angle in [-pi, pi], as C#'s Math.IEEERemainder(angle, 2 pi) gives it."""
    return math.remainder(angle, 2 * math.pi)


class WheelOdometry:
    def __init__(self, track, wheel_radius):
        for name, value in (("track", track), ("wheel_radius", wheel_radius)):
            if not (math.isfinite(value) and value > 0):
                raise ValueError(f"{name} must be a finite number above 0, got {value}")
        self.track, self.wheel_radius = track, wheel_radius
        self.x = self.y = self.yaw = 0.0
        self.last = None

    @classmethod
    def from_profile(cls, profile):
        return cls(profile["geometry"]["track"], profile["geometry"]["wheel_radius"])

    def reset(self):
        """Forget the last angles, as after the ESP32 restarts. The pose carries on."""
        self.last = None

    def sides(self, values):
        """(left, right) rim values from four wheel values, each side the mean of its two wheels."""
        left = self.wheel_radius * (values[FRONT_LEFT] + values[REAR_LEFT]) / 2
        right = self.wheel_radius * (values[FRONT_RIGHT] + values[REAR_RIGHT]) / 2
        return left, right

    def step(self, angles, velocities):
        """(x, y, yaw, speed, yaw_rate) after one WHEEL_STATE, or None for the first, which only sets the baseline.

        A frame with a NaN or infinite value is skipped, keeping the last angles.
        """
        if len(angles) != 4 or len(velocities) != 4:
            raise ValueError(f"expected 4 wheel angles and speeds, got {len(angles)} and {len(velocities)}")
        if not all(map(math.isfinite, (*angles, *velocities))):
            return None
        if self.last is None:
            self.last = list(angles)
            return None
        change = [wrap(a - b) for a, b in zip(angles, self.last)]
        self.last = list(angles)
        left, right = self.sides(change)
        distance, turn = (left + right) / 2, (right - left) / self.track
        heading = self.yaw + turn / 2
        self.x += distance * math.cos(heading)
        self.y += distance * math.sin(heading)
        self.yaw = wrap(self.yaw + turn)
        v_left, v_right = self.sides(velocities)
        return self.x, self.y, self.yaw, (v_left + v_right) / 2, (v_right - v_left) / self.track
