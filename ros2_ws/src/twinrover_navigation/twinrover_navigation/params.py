"""Navigation parameters that come from the robot profile.

Each node's parameters come in three layers: config/base/, then
config/env/<environment>/, then the values below. Launch files pass them to
launch_ros in that order, so the profile goes last, and an overlay can tune
behavior but can't move the footprint away from the rover it describes.
"""

import math
import os
import tempfile

import yaml

from twinrover_description.profile import config_layers, deep_merge, footprint

COLLISION_MONITOR = "/**/collision_monitor"
LOCAL_COSTMAP = "/**/local_costmap/local_costmap"
GLOBAL_COSTMAP = "/**/global_costmap/global_costmap"
COSTMAPS = (LOCAL_COSTMAP, GLOBAL_COSTMAP)
NAV_CONFIGS = ("slam_toolbox.yaml", "nav2.yaml")

# Inflation reaches this far past the footprint's turning radius, so plans
# keep the rover's corners clear of walls while it turns in place.
INFLATION_MARGIN = 0.18  # m

# The planner's costmap inflates further, so its cost still falls across the
# whole of a 0.9 m doorway and Smac 2D keeps to the middle and swings wide
# round a door jamb. With the 0.18 m margin the cost stopped 0.35 m from a
# wall, so plans hugged a jamb at that distance, RPP cut the corner, and in
# rooms_s2 goal 3 the rover jammed against the end of wall 5 (issue 128).
# Only the planner reads this costmap. RPP's collision check and speed
# scaling read the local costmap, which keeps INFLATION_MARGIN.
PLANNER_INFLATION_MARGIN = 0.38  # m

# The costmaps keep scan points up to this far above the lidar. The scan
# source's default max_obstacle_height is 0.0, which drops every point.
OBSTACLE_HEIGHT_MARGIN = 0.2  # m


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


def lidar_height(profile, sensor):
    """How far the lidar sits above base_footprint, in meters.

    base_link is one wheel radius above base_footprint (urdf/chassis.xacro).
    """
    if sensor["parent"] != "base_link":
        raise ValueError(f"{profile['name']}: the lidar must be mounted on base_link, not {sensor['parent']}")
    return profile["geometry"]["wheel_radius"] + sensor["xyz"][2]


def lidar_topic(profile):
    """The topic of the profile's first enabled 2D lidar, or None if it has none."""
    sensor = lidar(profile)
    return sensor["topic"] if sensor else None


def rectangle(length, width):
    """A rectangle centered on base_footprint (directly below base_link), as the "[[x, y], ...]" string Nav2 polygons take."""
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


def load_layers(files):
    """Merge the YAML files in order, later files winning, as launch_ros would."""
    params = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            params = deep_merge(params, yaml.safe_load(f) or {})
    return params


def build(files, node, values):
    """Merge the YAML files in order, then the profile's values for `node`."""
    return deep_merge(load_layers(files), {node: {"ros__parameters": values}})


def lookup(params, node, name):
    """The parameter `name` (dotted, such as "FollowPath.max_linear_vel") of `node`.

    Returns the section that holds it and its last key, so callers can read or set it.
    """
    *path, key = name.split(".")
    section = params[node]["ros__parameters"]
    try:
        for part in path:
            section = section[part]
        section[key]
    except KeyError:
        raise KeyError(f"{node} has no parameter {name}") from None
    return section, key


def nav_files(share_dir, environment):
    """The slam_toolbox and Nav2 config files for an environment, base first."""
    return [f for name in NAV_CONFIGS for f in config_layers(share_dir, name, environment)]


def navigation(profile):
    """slam_toolbox and Nav2 values from the profile, keyed by node.

    The costmaps are nodes of their own inside the controller and planner
    servers, so these go to a generated parameter file (see write()) rather
    than to one node's parameters.
    """
    sensor = lidar(profile)
    if sensor is None:
        raise ValueError(f"{profile['name']}: navigation needs an enabled lidar_2d sensor")
    length, width, radius = footprint(profile)
    max_height = round(lidar_height(profile, sensor) + OBSTACLE_HEIGHT_MARGIN, 3)

    def costmap(margin):
        # A new dict for each costmap, so the written YAML has no shared anchors.
        return {"ros__parameters": {
            "footprint": rectangle(length, width),
            "obstacle_layer": {"scan": {"topic": sensor["topic"], "max_obstacle_height": max_height}},
            "inflation_layer": {"inflation_radius": round(radius + margin, 3)},
        }}

    return {
        "/**/slam_toolbox": {"ros__parameters": {
            "scan_topic": sensor["topic"],
            "min_laser_range": sensor["params"]["range_min"],
            "max_laser_range": sensor["params"]["range_max"],
        }},
        LOCAL_COSTMAP: costmap(INFLATION_MARGIN),
        GLOBAL_COSTMAP: costmap(PLANNER_INFLATION_MARGIN),
    }


def behavior_tree(share_dir):
    """bt_navigator's values that point it at our behavior tree in `share_dir`.

    It's Nav2's default tree with a backup that can leave a door jamb (issue 128).
    The path is only known once the package is installed, so it can't live in nav2.yaml.
    """
    path = os.path.join(share_dir, "behavior_trees", "navigate_to_pose.xml")
    return {"/**/bt_navigator": {"ros__parameters": {"default_nav_to_pose_bt_xml": path}}}


def cap_speeds(params, drive):
    """Cap each speed in SPEED_LIMITS at the profile's drive limits, in place."""
    for node, name, limit, sign in SPEED_LIMITS:
        section, key = lookup(params, node, name)
        if sign > 0:
            section[key] = min(section[key], drive[limit])
        else:
            section[key] = max(section[key], -drive[limit])
    return params


def merged(files, profile):
    """The full slam_toolbox and Nav2 parameters: the YAML files, then the profile, with speeds capped."""
    return cap_speeds(deep_merge(load_layers(files), navigation(profile)), profile["drive"])


def for_launch(share_dir, profile):
    """Everything navigation.launch.py writes: the merged YAML files and profile, then our behavior tree."""
    files = nav_files(share_dir, profile["environment"])
    return deep_merge(merged(files, profile), behavior_tree(share_dir))


# The two files slam_toolbox's serialize_map writes for a map, which
# localization mode reads back (ADR 0010).
MAP_SUFFIXES = (".posegraph", ".data")


def map_stem(path):
    """The saved map's path without a suffix, which slam_toolbox's map_file_name takes.

    `path` may name the map with or without ".posegraph", and may start with ~.
    Raises ValueError, naming the missing file, unless both of the map's files exist.
    """
    stem = os.path.abspath(os.path.expanduser(path))
    if stem.endswith(MAP_SUFFIXES[0]):
        stem = stem[:-len(MAP_SUFFIXES[0])]
    for suffix in MAP_SUFFIXES:
        if not os.path.isfile(stem + suffix):
            raise ValueError(f"map {path}: no {stem + suffix}. Save a map with scripts/save_map.sh first")
    return stem


def map_pose(text):
    """[x, y, yaw] from "x,y,yaw": where the rover starts in the saved map, in meters and radians."""
    parts = [part.strip() for part in text.split(",")]
    try:
        values = [float(part) for part in parts]
    except ValueError:
        values = []
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError(f"map_pose {text!r}: give x,y,yaw in meters and radians, such as 1.5,-0.4,3.14")
    return values


def localization(map_path, pose_text):
    """slam_toolbox's values for localizing in a saved map, or {} to build a new map (ADR 0010).

    With a map, the rover must say where it starts in it, because the map's
    origin is wherever the rover that built it started.
    """
    if not map_path:
        if pose_text:
            raise ValueError("map_pose is set without map:=, so there's no map to start in")
        return {}
    if not pose_text:
        raise ValueError(f"map {map_path}: set map_pose:=x,y,yaw, where the rover starts in the map")
    # The executable picks the mode, and slam_toolbox's code doesn't read
    # `mode`. We set it anyway, so the parameters say what the node does
    # (PR 142 review, F4).
    return {"mode": "localization", "map_file_name": map_stem(map_path), "map_start_pose": map_pose(pose_text)}


def write(params, directory=None):
    """Write parameters to a YAML file in `directory` (default: the temp dir) and return its path.

    launch_ros does the same for dict parameters, and neither removes the file.
    """
    with tempfile.NamedTemporaryFile("w", prefix="twinrover_nav_", suffix=".yaml", delete=False,
                                     dir=directory) as f:
        yaml.safe_dump(params, f, sort_keys=False)
        return f.name
