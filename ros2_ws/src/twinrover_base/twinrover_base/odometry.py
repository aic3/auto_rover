"""wheel/odom from the ESP32's wheel angles and speeds (ADR 0011).

The same model as the Unity encoder twin (WheelOdometry.cs in
unity/Packages/com.twinrover.sim/Runtime/Core/Drive): each side moves the
mean of its two wheels, and the pose integrates that at the heading halfway
through the step. The pose uses each angle's change since the last frame,
so a late frame over Wi-Fi doesn't bend it. The twist comes from the wheel
speeds the ESP32 measures.

A wheel angle may wrap, so a change is only known up to whole turns. We
take the change nearest 0, which is right while each wheel turns less than
half a turn between two frames the ESP32 sent in a row. After lost frames it
can turn more: at v1's 13 rad/s top wheel speed, half a turn takes 0.24 s.
So when the caller says frames were lost, or we skipped a bad one, we take
the change nearest what the two frames' wheel speeds predict over the time
between their arrivals. That stays right until the speed estimate is off by
half a turn. We don't predict without a loss, because frames that were only
delayed arrive together, and the first of them would get the whole delay as
its time step.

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
        self.last_velocities = None
        self.last_s = None
        self.missed = False

    @classmethod
    def from_profile(cls, profile):
        return cls(profile["geometry"]["track"], profile["geometry"]["wheel_radius"])

    def reset(self):
        """Forget the last angles, as after the ESP32 restarts. The pose carries on."""
        self.last = self.last_s = None
        self.missed = False

    def sides(self, values):
        """(left, right) rim values from four wheel values, each side the mean of its two wheels."""
        left = self.wheel_radius * (values[FRONT_LEFT] + values[REAR_LEFT]) / 2
        right = self.wheel_radius * (values[FRONT_RIGHT] + values[REAR_RIGHT]) / 2
        return left, right

    def step(self, angles, velocities, now_s=None, lost=0):
        """(x, y, yaw, speed, yaw_rate) after one WHEEL_STATE, or None for the first, which only sets the baseline.

        now_s is when the frame arrived, in seconds, if known, and lost is
        how many frames of any type the seq numbers say went missing since
        the last WHEEL_STATE. A frame with a NaN or infinite value is
        skipped, keeping the last angles, and counts as a lost frame.
        """
        if len(angles) != 4 or len(velocities) != 4:
            raise ValueError(f"expected 4 wheel angles and speeds, got {len(angles)} and {len(velocities)}")
        if not all(map(math.isfinite, (*angles, *velocities))):
            self.missed = self.last is not None
            return None
        previous, previous_velocities, previous_s = self.last, self.last_velocities, self.last_s
        missed = self.missed or lost > 0
        self.last, self.last_velocities, self.last_s = list(angles), list(velocities), now_s
        self.missed = False
        if previous is None:
            return None
        dt = now_s - previous_s if missed and now_s is not None and previous_s is not None else 0.0
        if math.isfinite(dt) and dt > 0:
            predicted = [(v0 + v1) / 2 * dt for v0, v1 in zip(previous_velocities, velocities)]
        else:
            predicted = [0.0] * 4
        change = [p + wrap(a - b - p) for a, b, p in zip(angles, previous, predicted)]
        left, right = self.sides(change)
        distance, turn = (left + right) / 2, (right - left) / self.track
        heading = self.yaw + turn / 2
        self.x += distance * math.cos(heading)
        self.y += distance * math.sin(heading)
        self.yaw = wrap(self.yaw + turn)
        v_left, v_right = self.sides(velocities)
        return self.x, self.y, self.yaw, (v_left + v_right) / 2, (v_right - v_left) / self.track
