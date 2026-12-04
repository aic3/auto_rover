"""Navigation parameters that come from the robot profile.

Each node's parameters come in three layers: config/base/, then
config/env/<environment>/, then the values below. Launch files pass them to
launch_ros in that order, so the profile goes last, and an overlay can tune
behavior but can't move the footprint away from the rover it describes.
"""

import tempfile

import yaml

from twinrover_description.profile import deep_merge, footprint

COLLISION_MONITOR = "/**/collision_monitor"


# Every Nav2 speed the profile caps: (node, parameter, profile drive limit, sign).
# A sign of -1 marks a lower bound, such as reversing, capped at minus the limit.
SPEED_LIMITS = [
    ("/**/controller_server", "FollowPath.max_linear_vel", "max_speed", 1),
    ("/**/controller_server", "FollowPath.min_linear_vel", "max_speed", -1),
    ("/**/controller_server", "FollowPath.max_angular_vel", "max_yaw_rate", 1),
    ("/**/controller_server", "FollowPath.min_angular_vel", "max_yaw_rate", -1),
    ("/**/controller_server", "FollowPath.rotate_to_heading_angular_vel", "max_yaw_rate", 1),
    ("/**/behavior_server", "max_rotational_vel", "max_yaw_rate", 1),
]


def lidar(profile):
    """The profile's first enabled 2D lidar, or None if it has none."""
    for name in profile["enabled_sensors"]:
        sensor = profile["sensors"][name]
        if sensor["type"] == "lidar_2d":
            return sensor
    return None


def lidar_topic(profile):
    """The topic of the profile's first enabled 2D lidar, or None if it has none."""
    sensor = lidar(profile)
    return sensor["topic"] if sensor else None


def rectangle(length, width):
    """A rectangle centered on base_link, as the "[[x, y], ...]" string Nav2 polygons take."""
    x, y = length / 2, width / 2
    corners = [(x, y), (x, -y), (-x, -y), (-x, y)]
    return "[" + ", ".join(f"[{cx:.3f}, {cy:.3f}]" for cx, cy in corners) + "]"


def collision_monitor(profile):
    """The collision monitor's values from the profile: its footprint and its scan source.

    A rover with no enabled lidar (the iteration-1 chassis) gets its scan
    source disabled, so commands pass through and the ESP32 watchdog and the
    RC e-stop are its only safety. See ADR 0005. The launch file warns about it.
    """
    length, width, _ = footprint(profile)
    topic = lidar_topic(profile)
    scan = {"enabled": True, "topic": topic} if topic else {"enabled": False}
    return {"FootprintApproach": {"points": rectangle(length, width)}, "scan": scan}


def build(files, node, values):
    """Merge the YAML files in order, then the profile's values for `node`, as launch_ros would."""
    params = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            params = deep_merge(params, yaml.safe_load(f) or {})
    return deep_merge(params, {node: {"ros__parameters": values}})


def navigation(profile):
    """slam_toolbox and Nav2 values from the profile, keyed by node.

    The costmaps are nodes of their own inside the controller and planner
    servers, so these go to a generated parameter file (see write()) rather
    than to one node's parameters.
    """
    sensor = lidar(profile)
    if sensor is None:
        raise ValueError(f"{profile['name']}: navigation needs an enabled lidar_2d sensor")
    length, width, _ = footprint(profile)
    costmap = {"footprint": rectangle(length, width), "obstacle_layer": {"scan": {"topic": sensor["topic"]}}}
    return {
        "/**/slam_toolbox": {"ros__parameters": {
            "scan_topic": sensor["topic"],
            "min_laser_range": sensor["params"]["range_min"],
            "max_laser_range": sensor["params"]["range_max"],
        }},
        "/**/local_costmap/local_costmap": {"ros__parameters": costmap},
        "/**/global_costmap/global_costmap": {"ros__parameters": costmap},
    }


def cap_speeds(params, drive):
    """Cap each speed in SPEED_LIMITS at the profile's drive limits, in place."""
    for node, name, limit, sign in SPEED_LIMITS:
        *path, key = name.split(".")
        section = params[node]["ros__parameters"]
        for part in path:
            section = section[part]
        if sign > 0:
            section[key] = min(section[key], drive[limit])
        else:
            section[key] = max(section[key], -drive[limit])
    return params


def merged(files, profile):
    """The full slam_toolbox and Nav2 parameters: the YAML files, then the profile, with speeds capped."""
    params = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            params = deep_merge(params, yaml.safe_load(f) or {})
    return cap_speeds(deep_merge(params, navigation(profile)), profile["drive"])


def write(params):
    """Write parameters to a temporary YAML file and return its path."""
    with tempfile.NamedTemporaryFile("w", prefix="twinrover_nav_", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(params, f, sort_keys=False)
        return f.name
