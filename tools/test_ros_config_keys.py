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


STAMPED_FLAGS = ("use_stamped", "enable_stamped_cmd_vel")


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: str(p.relative_to(ROOT)))
def test_velocity_commands_are_stamped(path):
    # Contract 2.0 (ADR 0007): every cmd_vel topic is TwistStamped. A node set to
    # Twist never connects to the others, and the rover doesn't move.
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for node, value in data.items():
        params = value.get("ros__parameters", {}) if isinstance(value, dict) else {}
        for flag in STAMPED_FLAGS:
            assert params.get(flag, True) is True, f"{node}: {flag} must be true"


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: str(p.relative_to(ROOT)))
def test_ekf_publishes_the_frame_it_filters(path):
    # robot_localization 3.11 publishes odom -> base_link_frame_output, which
    # defaults to base_link. With base_link_frame set to base_footprint, base_link
    # gets a second parent and base_footprint loses its path to odom (issue #60).
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for node, value in data.items():
        params = value.get("ros__parameters", {}) if isinstance(value, dict) else {}
        if "base_link_frame" in params:
            assert params.get("base_link_frame_output") == params["base_link_frame"], (
                f"{node}: set base_link_frame_output to {params['base_link_frame']}")


YAW_RATE = 11   # vyaw in robot_localization's 15-element config vector


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: str(p.relative_to(ROOT)))
def test_ekf_takes_yaw_rate_from_the_imu_only(path):
    # Skid-steer wheel odometry overstated a turn in place by 48 % in the sim,
    # while the IMU matched ground truth (issue #112, item 4). Fusing both
    # would pull Nav2's heading off by part of that error.
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for node, value in data.items():
        params = value.get("ros__parameters", {}) if isinstance(value, dict) else {}
        for key, config in params.items():
            if not key.endswith("_config") or not isinstance(config, list) or len(config) != 15:
                continue
            source = key[:-len("_config")]
            if source.startswith("odom") and config[YAW_RATE]:
                pytest.fail(f"{node}: {key} fuses wheel yaw rate, use the IMU's")
        if any(k.startswith("odom") and k.endswith("_config") for k in params):
            imu = [v for k, v in params.items() if k.startswith("imu") and k.endswith("_config")]
            assert all(isinstance(v, list) and len(v) == 15 for v in imu), (
                f"{node}: an imu*_config isn't a list of 15 flags")
            assert any(v[YAW_RATE] for v in imu), f"{node}: no IMU yaw rate fused"
