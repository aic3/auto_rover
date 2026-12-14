"""imu/data from the ESP32's IMU frames (ADR 0011).

The BNO085 gives its orientation, its angular velocity in rad/s and the
specific force in m/s^2, gravity included, so a level rover at rest reads
+9.81 on z (REP-145). The frame is the profile's IMU sensor, <name>_link.
The covariances come from the profile's proposed *_std params, as in the
Unity IMU twin (ImuSettings), with the same defaults. robot_localization
raises a variance below 1e-9 and then trusts the reading almost completely,
so every std must be above 0.
"""

import math

DEFAULTS = {"orientation_std": 0.02, "gyro_noise_std": 0.005, "accel_noise_std": 0.05}


def diagonal(std):
    """A row-major 3x3 covariance with std^2 on the diagonal."""
    v = std * std
    return [v, 0.0, 0.0, 0.0, v, 0.0, 0.0, 0.0, v]


class ImuSpec:
    def __init__(self, frame_id, orientation_std, gyro_noise_std, accel_noise_std):
        for name, value in (("orientation_std", orientation_std), ("gyro_noise_std", gyro_noise_std),
                            ("accel_noise_std", accel_noise_std)):
            if not (math.isfinite(value) and value > 0):
                raise ValueError(f"{name} must be a finite number above 0, got {value}")
        self.frame_id = frame_id
        self.orientation_covariance = diagonal(orientation_std)
        self.angular_velocity_covariance = diagonal(gyro_noise_std)
        self.linear_acceleration_covariance = diagonal(accel_noise_std)

    @classmethod
    def from_profile(cls, profile):
        """From the profile's first sensor of type imu. Raises ValueError if it has none."""
        for name, sensor in sorted(profile["sensors"].items()):
            if sensor.get("type") == "imu":
                params = {**DEFAULTS, **(sensor.get("params") or {})}
                return cls(f"{name}_link", *(float(params[k]) for k in ("orientation_std", "gyro_noise_std", "accel_noise_std")))
        raise ValueError(f"profile {profile.get('name')!r} has no sensor of type imu")


def normalized(q):
    """q as a unit quaternion (x, y, z, w), or None if it's zero or not finite."""
    if not all(map(math.isfinite, q)):
        return None
    norm = math.sqrt(sum(c * c for c in q))
    if norm < 1e-6:
        return None
    return tuple(c / norm for c in q)
