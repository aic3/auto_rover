"""Navigation parameters that come from the robot profile.

Launch files build each node's parameters in three layers: config/base/,
then config/env/<environment>/, then the values below. The profile goes last,
so an overlay can tune behavior but can't move the footprint away from the
rover it describes.
"""

import tempfile

import yaml

from twinrover_description.profile import deep_merge, footprint

STOP_MARGIN = 0.03  # m added on every side of the footprint for the stop zone


def lidar_topic(profile):
    """The topic of the profile's first enabled 2D lidar."""
    for name in profile["enabled_sensors"]:
        sensor = profile["sensors"][name]
        if sensor["type"] == "lidar_2d":
            return sensor["topic"]
    raise ValueError(f"{profile['name']}: the collision monitor needs an enabled lidar_2d sensor")


def rectangle(length, width, margin=0.0):
    """A rectangle centered on base_link, as the "[[x, y], ...]" string Nav2 polygons take."""
    x, y = length / 2 + margin, width / 2 + margin
    corners = [(x, y), (x, -y), (-x, -y), (-x, y)]
    return "[" + ", ".join(f"[{cx:.3f}, {cy:.3f}]" for cx, cy in corners) + "]"


def collision_monitor(profile):
    """Collision monitor values from the profile: the zone polygons and the scan topic."""
    length, width, _ = footprint(profile)
    return {"/**/collision_monitor": {"ros__parameters": {
        "Stop": {"points": rectangle(length, width, STOP_MARGIN)},
        "FootprintApproach": {"points": rectangle(length, width)},
        "scan": {"topic": lidar_topic(profile)},
    }}}


def build(files, from_profile):
    """Merge the YAML files in order, then the profile's values over them."""
    params = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            params = deep_merge(params, yaml.safe_load(f) or {})
    return deep_merge(params, from_profile)


def write(params):
    """Write merged parameters to a temporary YAML file and return its path."""
    with tempfile.NamedTemporaryFile("w", prefix="twinrover_", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(params, f, sort_keys=False)
        return f.name
