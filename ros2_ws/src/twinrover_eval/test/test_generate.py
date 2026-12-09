"""Tests for the seeded course generator and the committed courses of each gate."""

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


@pytest.mark.parametrize("gate", ["iteration0", "iteration7"])
def test_committed_courses_are_current(gate):
    assert gen.main([str(PACKAGE / "gates" / f"{gate}.yaml"), "--check", str(PACKAGE / "courses" / gate)]) == 0


def test_every_gate_has_its_course_folder_installed():
    # setup.py lists each folder, and CI finds a course by its name alone.
    setup = (PACKAGE / "setup.py").read_text()
    for gate in sorted((PACKAGE / "gates").glob("*.yaml")):
        assert f'glob("courses/{gate.stem}/*.json")' in setup, gate.stem


def test_course_names_are_unique_across_gates():
    # tools/ci_nav2_courses.sh, route_drive.sh and Unity's WorldBuilder find a
    # course by name in any gate's folder.
    names = [p.stem for p in (PACKAGE / "courses").glob("*/*.json")]
    assert len(names) == len(set(names)), sorted(names)


@pytest.mark.parametrize("seed", range(1, 9))
def test_a_yard_has_fences_hills_and_sun(seed):
    course = gen.generate("yard", seed, RADIUS)
    walls = course["walls"]
    assert len(walls) == 4 and walls[0]["height"] == gen.HOUSE["height"]
    assert all(w["height"] >= 1.0 for w in walls)    # well above the lidar
    hills = course["terrain"]["hills"]
    assert 1 <= len(hills) <= 3
    for hill in hills:
        assert crs.hill_slope_deg(hill) <= crs.MAX_HILL_SLOPE_DEG
        # Nothing that stands on z = 0 sits on a hill, and neither does the start.
        assert gen._hill_is_clear(course, hill)
        for o in course["obstacles"]:
            near = o["radius"] if o["shape"] == "cylinder" else math.hypot(*o["size"][:2]) / 2
            assert math.hypot(o["x"] - hill["x"], o["y"] - hill["y"]) >= hill["radius"] + near
    assert crs.ground_height(course, course["start"]["x"], course["start"]["y"]) == 0
    assert 20 <= crs.sun_klux(course) <= 100


def test_indoor_kinds_stay_flat_and_dark():
    for kind in ("clutter", "rooms", "slalom"):
        course = gen.generate(kind, 1, RADIUS)
        assert "terrain" not in course and "sun" not in course
        assert crs.ground_height(course, 2, 2) == 0 and crs.sun_klux(course) == 0


def test_check_catches_a_stale_course(tmp_path):
    gate = PACKAGE / "gates" / "iteration0.yaml"
    assert gen.main([str(gate), "--out", str(tmp_path)]) == 0
    first = sorted(tmp_path.glob("*.json"))[0]
    first.write_text(first.read_text().replace('"seed"', '"seed_"', 1))
    assert gen.main([str(gate), "--check", str(tmp_path)]) == 1
