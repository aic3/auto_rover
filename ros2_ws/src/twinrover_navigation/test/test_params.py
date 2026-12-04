"""Tests for twinrover_navigation.params. They run without ROS."""

import ast
import copy
import pathlib

import pytest
import yaml

from twinrover_description.profile import buildable_profiles, config_layers, footprint, load_profile, profiles_dir
from twinrover_navigation import params

SHARE = pathlib.Path(__file__).resolve().parent.parent
PROFILES = buildable_profiles(profiles_dir())


@pytest.fixture
def v1():
    return load_profile(profiles_dir() / "twinrover_v1.yaml")


def corners(points):
    return ast.literal_eval(points)


def test_rectangle_is_centered_with_margin():
    assert corners(params.rectangle(0.2, 0.1, 0.05)) == [[0.15, 0.1], [0.15, -0.1], [-0.15, -0.1], [-0.15, 0.1]]


def test_polygons_follow_the_footprint(v1):
    length, width, _ = footprint(v1)
    cm = params.collision_monitor(v1)["/**/collision_monitor"]["ros__parameters"]
    approach = corners(cm["FootprintApproach"]["points"])
    stop = corners(cm["Stop"]["points"])
    assert approach[0] == pytest.approx([length / 2, width / 2], abs=1e-3)
    assert stop[0] == pytest.approx([length / 2 + params.STOP_MARGIN, width / 2 + params.STOP_MARGIN], abs=1e-3)


def test_scan_topic_comes_from_the_lidar(v1):
    v1["sensors"]["lidar"]["topic"] = "lidar/scan"
    cm = params.collision_monitor(v1)["/**/collision_monitor"]["ros__parameters"]
    assert cm["scan"]["topic"] == "lidar/scan"


def test_no_enabled_lidar_is_an_error(v1):
    v1["enabled_sensors"].remove("lidar")
    with pytest.raises(ValueError, match="lidar_2d"):
        params.collision_monitor(v1)


def test_layers_merge_in_order_and_the_profile_wins(tmp_path):
    base, overlay = tmp_path / "base.yaml", tmp_path / "overlay.yaml"
    base.write_text("/**/n:\n  ros__parameters: {a: 1, b: 1, c: 1}\n")
    overlay.write_text("/**/n:\n  ros__parameters: {b: 2, c: 2}\n")
    merged = params.build([base, overlay], {"/**/n": {"ros__parameters": {"c": 3}}})
    assert merged == {"/**/n": {"ros__parameters": {"a": 1, "b": 2, "c": 3}}}


@pytest.mark.parametrize("name", PROFILES)
def test_every_profile_gives_complete_collision_monitor_params(name):
    profile = load_profile(profiles_dir() / name)
    files = config_layers(SHARE, "collision_monitor.yaml", profile["environment"])
    merged = params.build(files, params.collision_monitor(profile))
    cm = merged["/**/collision_monitor"]["ros__parameters"]
    for polygon in cm["polygons"]:
        assert len(corners(cm[polygon]["points"])) == 4, polygon
    for source in cm["observation_sources"]:
        assert cm[source]["topic"], source
    assert (cm["cmd_vel_in_topic"], cm["cmd_vel_out_topic"]) == ("cmd_vel_mux", "cmd_vel")


def test_write_round_trips(tmp_path, v1):
    data = params.collision_monitor(v1)
    path = pathlib.Path(params.write(copy.deepcopy(data)))
    try:
        assert yaml.safe_load(path.read_text()) == data
    finally:
        path.unlink()
