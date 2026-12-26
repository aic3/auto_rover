"""Tests for twinrover_navigation.tilt and the tilt guard's wiring. They run without ROS."""

import math
import pathlib

import pytest
import yaml

from twinrover_description.profile import buildable_profiles, config_layers, load_profile, profiles_dir
from twinrover_navigation import params
from twinrover_navigation.tilt import TiltLatch, tilt_deg

SHARE = pathlib.Path(__file__).resolve().parent.parent
BRINGUP = SHARE.parent / "twinrover_bringup"


def quat(roll_deg=0.0, pitch_deg=0.0, yaw_deg=0.0):
    """x, y, z, w for roll, pitch, then yaw (REP-103)."""
    r, p, y = (math.radians(a) / 2 for a in (roll_deg, pitch_deg, yaw_deg))
    return (math.sin(r) * math.cos(p) * math.cos(y) - math.cos(r) * math.sin(p) * math.sin(y),
            math.cos(r) * math.sin(p) * math.cos(y) + math.sin(r) * math.cos(p) * math.sin(y),
            math.cos(r) * math.cos(p) * math.sin(y) - math.sin(r) * math.sin(p) * math.cos(y),
            math.cos(r) * math.cos(p) * math.cos(y) + math.sin(r) * math.sin(p) * math.sin(y))


@pytest.mark.parametrize("roll, pitch, yaw, expected", [
    (0, 0, 0, 0), (0, 0, 135, 0), (20, 0, 0, 20), (0, -20, 0, 20), (0, 20, -90, 20),
    (15, 15, 0, 21.09), (180, 0, 0, 180),
])
def test_tilt_is_roll_and_pitch_together(roll, pitch, yaw, expected):
    assert tilt_deg(*quat(roll, pitch, yaw)) == pytest.approx(expected, abs=0.01)


def test_tilt_needs_no_normalized_quaternion():
    x, y, z, w = quat(10, 0, 0)
    assert tilt_deg(2 * x, 2 * y, 2 * z, 2 * w) == pytest.approx(10)


@pytest.mark.parametrize("q", [(0, 0, 0, 0), (float("nan"), 0, 0, 1)])
def test_tilt_refuses_a_non_orientation(q):
    with pytest.raises(ValueError):
        tilt_deg(*q)


def latch():
    return TiltLatch(max_deg=20, clear_deg=15, clear_hold_s=1.0, imu_timeout_s=0.5)


def test_locks_until_the_first_reading():
    guard = latch()
    assert guard.reason(0.0) == "no IMU reading yet"
    guard.reading(2.0, 0.0)
    assert not guard.locked(0.1)


def test_locks_above_the_limit_and_unlocks_after_the_hold():
    guard = latch()
    guard.reading(19.9, 0.0)
    assert not guard.locked(0.0)
    guard.reading(20.1, 0.1)
    assert "tilted 20.1 deg" in guard.reason(0.1)
    guard.reading(17.0, 0.2)                  # between clear and max: still locked
    assert guard.locked(0.2)
    guard.reading(14.0, 0.3)
    guard.reading(14.0, 1.2)
    assert guard.locked(1.2)                  # 0.9 s below clear
    guard.reading(14.0, 1.3)
    assert not guard.locked(1.3)              # 1.0 s below clear


def test_a_bump_above_clear_restarts_the_hold():
    guard = latch()
    guard.reading(25.0, 0.0)
    guard.reading(10.0, 0.1)
    guard.reading(16.0, 0.9)                  # back above clear
    guard.reading(10.0, 1.0)
    guard.reading(10.0, 1.9)
    assert guard.locked(1.9)
    guard.reading(10.0, 2.0)
    assert not guard.locked(2.0)


def test_a_silent_imu_locks():
    guard = latch()
    guard.reading(0.0, 0.0)
    assert not guard.locked(0.5)
    assert guard.reason(0.6) == "no IMU reading for 0.6 s"
    guard.reading(0.0, 0.7)
    assert not guard.locked(0.7)


def test_an_imu_without_orientation_locks_and_says_so():
    guard = latch()
    guard.no_orientation(0.3)
    assert guard.status(0.3) == ("no_orientation", "imu/data has no orientation")
    guard.no_orientation(0.4)
    assert guard.reason(0.8) == "imu/data has no orientation"
    assert guard.status(0.95)[0] == "waiting"       # those messages stopped too
    guard.reading(0.0, 1.0)
    assert not guard.locked(1.0)


def test_the_kind_stays_put_while_the_numbers_change():
    guard = latch()
    guard.reading(25.0, 0.0)
    assert guard.status(0.1)[0] == "tilted"
    assert guard.status(0.6) == ("silent", "no IMU reading for 0.6 s")
    assert guard.status(0.9) == ("silent", "no IMU reading for 0.9 s")
    guard.reading(25.0, 1.0)
    assert guard.status(1.0)[0] == "tilted"
    guard.reading(10.0, 1.1)
    guard.reading(10.0, 2.1)
    assert guard.status(2.1) == (None, None)


@pytest.mark.parametrize("args", [(15, 20, 1, 0.5), (20, 20, 1, 0.5), (90, 10, 1, 0.5), (20, 0, 1, 0.5),
                                  (20, 15, -1, 0.5), (20, 15, 1, 0)])
def test_refuses_limits_that_cannot_work(args):
    with pytest.raises(ValueError):
        TiltLatch(*args)


@pytest.mark.parametrize("environment", ["indoor", "outdoor"])
def test_config_builds_a_latch_and_outdoors_is_stricter(environment):
    values = {}
    for path in config_layers(SHARE, "tilt_guard.yaml", environment):
        values.update(yaml.safe_load(pathlib.Path(path).read_text())["/**/tilt_guard"]["ros__parameters"])
    guard = TiltLatch(values["max_tilt_deg"], values["clear_tilt_deg"], values["clear_hold_s"], values["imu_timeout_s"])
    assert guard.max_deg == (20.0 if environment == "outdoor" else 30.0)


@pytest.mark.parametrize("name, topic", [("tilt", "tilt_lock"), ("bumper", "bumper"), ("battery", "battery_lock")])
def test_twist_mux_lock_blocks_autonomy_but_not_teleop(name, topic):
    mux = yaml.safe_load((BRINGUP / "config" / "base" / "twist_mux.yaml").read_text())["/**/twist_mux"]["ros__parameters"]
    lock = mux["locks"][name]
    assert lock["topic"] == topic
    blocked = {source for source, t in mux["topics"].items() if t["priority"] < lock["priority"]}
    assert blocked == {"voice", "navigation", "policy"}


@pytest.mark.parametrize("name", buildable_profiles(profiles_dir()))
def test_every_imu_sits_level(name):
    # tilt_guard reads the IMU's own tilt as the rover's, so an IMU mounted
    # with roll or pitch would read a level rover as leaning (PR 135 review, F5).
    imu = load_profile(profiles_dir() / name)["sensors"]["imu"]
    assert imu["rpy"][:2] == [0.0, 0.0]


def test_outdoor_slam_values_reach_the_parameters():
    # PR 135 review, F6: the overlay must win over the base file.
    profile = load_profile(profiles_dir() / "twinrover_v1_outdoor.yaml")
    nav = params.merged(params.nav_files(SHARE, "outdoor"), profile)
    section, key = params.lookup(nav, "/**/slam_toolbox", "loop_search_maximum_distance")
    assert section[key] == 6.0
    section, key = params.lookup(nav, "/**/slam_toolbox", "minimum_travel_distance")
    assert section[key] == 0.3
