"""Tests for ros2_ws/scripts/fleet_check.py, the pose check of CI's fleet drive (ADR 0010)."""

import importlib.util
import json
import math
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ros2_ws" / "src" / "twinrover_eval"))
SCRIPT = ROOT / "ros2_ws" / "scripts" / "fleet_check.py"
spec = importlib.util.spec_from_file_location("fleet_check", SCRIPT)
fleet_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fleet_check)


def test_yaw_of_a_quarter_turn():
    s = math.sqrt(0.5)
    assert fleet_check.yaw_of((0, 0, s, s)) == pytest.approx(math.pi / 2)
    assert fleet_check.yaw_of((0, 0, 0, 1)) == 0


def test_the_start_itself_is_the_map_origin():
    assert fleet_check.in_start_frame((2.0, 1.0, 0.7), 2.0, 1.0, 0.7) == pytest.approx((0, 0, 0))


def test_a_rover_to_the_left_of_a_start_facing_plus_y():
    # Facing +y, the rover's left is -x in the course frame, and +y in the map.
    x, y, yaw = fleet_check.in_start_frame((5.0, 4.0, math.pi / 2), 4.56, 4.0, math.pi / 2)
    assert (x, y, yaw) == pytest.approx((0.0, 0.44, 0.0))


def test_yaw_wraps_into_minus_pi_to_pi():
    _, _, yaw = fleet_check.in_start_frame((0, 0, 3.0), 0, 0, -3.0)
    assert yaw == pytest.approx(2 * math.pi - 6.0)


def test_course_start_reads_a_committed_course():
    path = ROOT / "ros2_ws/src/twinrover_eval/courses/iteration0/clutter_s1.json"
    start = json.loads(path.read_text())["start"]
    assert fleet_check.course_start(path) == (start["x"], start["y"], start["yaw"])


def test_compare_passes_rovers_within_the_tolerance():
    start = (1.0, 1.0, 0.0)
    truth = {"rover_1": (1.0, 1.0, 0.0), "scout": (1.0, 1.44, 0.0)}
    fleet = {"rover_1": (0.05, 0.0), "scout": (0.0, 0.44)}
    lines, ok = fleet_check.compare(start, fleet, truth, ["rover_1", "scout"], 0.2)
    assert ok
    assert lines[0].startswith("ok    rover_1: /fleet/poses has (0.05, 0.00), truly at (0.00, 0.00), 0.050 m off")


def test_compare_fails_a_rover_off_by_more_than_the_tolerance():
    lines, ok = fleet_check.compare((0, 0, 0), {"scout": (0.0, 0.0)}, {"scout": (0.0, 0.44, 0.0)}, ["scout"], 0.2)
    assert not ok
    assert lines == ["FAIL  scout: /fleet/poses has (0.00, 0.00), truly at (0.00, 0.44), 0.440 m off (limit 0.2 m)"]


def test_compare_fails_a_missing_rover():
    lines, ok = fleet_check.compare((0, 0, 0), {}, {"scout": (0.0, 0.44, 0.0)}, ["scout", "rover_1"], 0.2)
    assert not ok
    assert lines == ["FAIL  scout: nothing on /fleet/poses, truly at (0.00, 0.44) in the map",
                     "FAIL  rover_1: no ground_truth/pose"]
