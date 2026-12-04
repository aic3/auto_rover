"""Navigation parameters that come from the robot profile.

Each node's parameters come in three layers: config/base/, then
config/env/<environment>/, then the values below. Launch files pass them to
launch_ros in that order, so the profile goes last, and an overlay can tune
behavior but can't move the footprint away from the rover it describes.
"""

import logging

import yaml

from twinrover_description.profile import deep_merge, footprint

COLLISION_MONITOR = "/**/collision_monitor"

log = logging.getLogger(__name__)


def lidar_topic(profile):
    """The topic of the profile's first enabled 2D lidar, or None if it has none."""
    for name in profile["enabled_sensors"]:
        sensor = profile["sensors"][name]
        if sensor["type"] == "lidar_2d":
            return sensor["topic"]
    return None


def rectangle(length, width):
    """A rectangle centered on base_link, as the "[[x, y], ...]" string Nav2 polygons take."""
    x, y = length / 2, width / 2
    corners = [(x, y), (x, -y), (-x, -y), (-x, y)]
    return "[" + ", ".join(f"[{cx:.3f}, {cy:.3f}]" for cx, cy in corners) + "]"


def collision_monitor(profile):
    """The collision monitor's values from the profile: its footprint and its scan source.

    A rover with no enabled lidar (the iteration-1 chassis) gets its scan
    source disabled, so commands pass through and the ESP32 watchdog and the
    RC e-stop are its only safety. See ADR 0005.
    """
    length, width, _ = footprint(profile)
    topic = lidar_topic(profile)
    if topic is None:
        log.warning("%s has no enabled lidar_2d: the collision monitor passes commands through (ADR 0005)",
                    profile["name"])
    scan = {"enabled": True, "topic": topic} if topic else {"enabled": False}
    return {"FootprintApproach": {"points": rectangle(length, width)}, "scan": scan}


def build(files, node, values):
    """Merge the YAML files in order, then the profile's values for `node`, as launch_ros would."""
    params = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            params = deep_merge(params, yaml.safe_load(f) or {})
    return deep_merge(params, {node: {"ros__parameters": values}})
