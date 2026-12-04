"""Every ROS parameter file must match its node in any namespace.

rclcpp reads a top-level key like `ekf_filter_node:` as `/ekf_filter_node`, so
under a rover namespace (`/rover_1/ekf_filter_node`) the whole file is silently
ignored. A `/**/ekf_filter_node:` key matches the node in any namespace.
"""

import pathlib

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIGS = sorted((ROOT / "ros2_ws" / "src").glob("*/config/**/*.yaml"))


def test_there_are_configs_to_check():
    assert CONFIGS


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: str(p.relative_to(ROOT)))
def test_node_keys_match_any_namespace(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    bare = [key for key in data if not str(key).startswith("/**")]
    assert not bare, f"use /**/<node> instead of: {bare}"
    # A typo such as `ros_parameters` would also be ignored without a warning.
    for key, value in data.items():
        assert isinstance(value, dict) and "ros__parameters" in value, f"{key} has no ros__parameters"
