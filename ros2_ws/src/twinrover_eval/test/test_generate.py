"""Tests for the seeded course generator and the committed iteration-0 courses."""

import math
import pathlib

import pytest

from twinrover_eval import course as crs
from twinrover_eval import generate as gen

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
RADIUS = 0.169


@pytest.mark.parametrize("kind", sorted(gen.KINDS))
def test_same_seed_gives_the_same_course(kind):
    assert crs.dumps(gen.generate(kind, 7, RADIUS)) == crs.dumps(gen.generate(kind, 7, RADIUS))


@pytest.mark.parametrize("kind", sorted(gen.KINDS))
def test_different_seeds_give_different_courses(kind):
    assert gen.generate(kind, 1, RADIUS) != gen.generate(kind, 2, RADIUS)


@pytest.mark.parametrize("kind", sorted(gen.KINDS))
@pytest.mark.parametrize("seed", range(1, 9))
def test_generated_courses_are_valid_and_reachable(kind, seed):
    course = gen.generate(kind, seed, RADIUS)
    crs.validate(course)
    assert crs.check_clearance(course, RADIUS) == []
    assert len(course["goals"]) == 4


@pytest.mark.parametrize("kind", sorted(gen.KINDS))
def test_goals_are_spread_out(kind):
    course = gen.generate(kind, 3, RADIUS)
    start, goals = course["start"], course["goals"]
    for g in goals:
        assert math.hypot(g["x"] - start["x"], g["y"] - start["y"]) >= gen.MIN_GOAL_FROM_START
    for i, a in enumerate(goals):
        for b in goals[i + 1:]:
            assert math.hypot(a["x"] - b["x"], a["y"] - b["y"]) >= gen.MIN_GOAL_SPACING


def test_a_bigger_robot_gets_roomier_goals():
    # A robot too big for the slalom gaps can't be given that course.
    with pytest.raises(crs.CourseError):
        gen.generate("slalom", 1, robot_radius=0.6)


def test_unknown_kind_is_rejected():
    with pytest.raises(crs.CourseError, match="unknown kind"):
        gen.generate("maze", 1, RADIUS)


def test_gate_robot_radius_comes_from_the_profile():
    assert gen.robot_radius("twinrover_v1.yaml") == pytest.approx(RADIUS, abs=0.001)


def test_committed_iteration0_courses_are_current():
    gate = PACKAGE / "gates" / "iteration0.yaml"
    assert gen.main([str(gate), "--check", str(PACKAGE / "courses" / "iteration0")]) == 0


def test_check_catches_a_stale_course(tmp_path):
    gate = PACKAGE / "gates" / "iteration0.yaml"
    assert gen.main([str(gate), "--out", str(tmp_path)]) == 0
    first = sorted(tmp_path.glob("*.json"))[0]
    first.write_text(first.read_text().replace('"seed"', '"seed_"', 1))
    assert gen.main([str(gate), "--check", str(tmp_path)]) == 1
