"""Tests for the course format: validation, frames and clearance."""

import copy
import json
import math
import pathlib

import pytest

from twinrover_eval import course as crs

RADIUS = 0.169   # twinrover_v1


def open_room(**changes):
    """A 4 x 3 m empty room with one goal."""
    room = {
        "format": 1, "name": "room", "bounds": {"x": [0, 4], "y": [0, 3]},
        "walls": [{"x0": 0, "y0": 0, "x1": 4, "y1": 0, "thickness": 0.1, "height": 0.5}],
        "obstacles": [], "start": {"x": 0.6, "y": 1.5, "yaw": 0.0}, "goals": [{"x": 3.4, "y": 1.5, "yaw": 0.0}],
    }
    room.update(changes)
    return room


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "room.json"
    crs.save(open_room(), path)
    assert crs.load(path) == open_room()


def test_dumps_is_stable():
    assert crs.dumps(open_room()) == crs.dumps(copy.deepcopy(open_room()))


@pytest.mark.parametrize("change, message", [
    ({"format": 2}, "format must be 1"),
    ({"bounds": {"x": [4, 0], "y": [0, 3]}}, "bounds.x"),
    ({"goals": []}, "at least one goal"),
    ({"start": {"x": 0, "y": 0}}, "start needs x, y and yaw"),
    ({"obstacles": [{"shape": "cone", "x": 1, "y": 1}]}, "shape must be"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0}]}, "missing 'size'"),
    # Wrong shapes are reported, not raised as AttributeError or TypeError.
    ({"bounds": [0, 4]}, "bounds must be an object"),
    ({"bounds": {"x": ["0", 4], "y": [0, 3]}}, "bounds.x"),
    ({"bounds": {"x": [0, True], "y": [0, 3]}}, "bounds.x"),
    ({"bounds": {"x": [0, float("nan")], "y": [0, 3]}}, "bounds.x"),
    # inf compares fine, so only the finite check catches it.
    ({"bounds": {"x": [0, float("inf")], "y": [0, 3]}}, "bounds.x"),
    # JSON reads a long digit string as an int too big for a float.
    ({"bounds": {"x": [0, int("1" * 400)], "y": [0, 3]}}, "bounds.x"),
    ({"bounds": {"x": [-int("1" * 400), 4], "y": [0, 3]}}, "bounds.x"),
    ({"walls": {"x0": 0}}, "walls must be a list"),
    ({"walls": [None]}, "wall 0 must be an object, got None"),
    ({"obstacles": ["box"]}, "obstacle 0 must be an object, got 'box'"),
    ({"obstacles": [{"shape": ["box"], "x": 1, "y": 1}]}, r"shape must be 'box' or 'cylinder', got \['box'\]"),
    ({"obstacles": [{"shape": {}, "x": 1, "y": 1}]}, "shape must be 'box' or 'cylinder', got {}"),
    ({"goals": [{"x": 1, "y": 1, "yaw": 0}, [3, 1, 0]]}, r"goal 1 must be an object, got \[3, 1, 0\]"),
    ({"goals": "home"}, "goals must be a list"),
    # Field values, not just their presence.
    ({"format": True}, "format must be 1, got True"),
    ({"format": 1.0}, "format must be 1, got 1.0"),
    ({"name": ""}, "name must be a non-empty string, got ''"),
    ({"name": 5}, "name must be a non-empty string, got 5"),
    ({"bounds": {"x": [0, 1e308], "y": [0, 3]}}, r"bounds.x = \[0, 1e\+308\] goes past the 1000 m limit from the origin"),
    ({"bounds": {"x": [0, 4], "y": [-1000.5, -999]}}, r"bounds.y = \[-1000.5, -999\] goes past the 1000 m limit"),
    # A value just past a limit prints in full, not rounded to the limit.
    ({"bounds": {"x": [0, 4], "y": [-1000.0001, -999]}}, r"bounds.y = \[-1000.0001, -999\] goes past"),
    ({"walls": [{"x0": 0, "y0": 0, "x1": 4.0000001, "y1": 0, "thickness": 0.1, "height": 0.5}]},
     r"wall 0: x1 = 4.0000001 is outside bounds.x \[0, 4\]"),
    ({"bounds": {"x": [0, 4], "y": [-60, 60.5]}}, "bounds.y spans 120.5 m, more than the 100 m limit"),
    ({"start": {"x": -0.1, "y": 1.5, "yaw": 0}}, r"start: x = -0.1 is outside bounds.x \[0, 4\]"),
    ({"goals": [{"x": 3.4, "y": 1.5, "yaw": 0}, {"x": 1, "y": 50, "yaw": 0}]}, r"goal 1: y = 50 is outside bounds.y \[0, 3\]"),
    ({"start": {"x": 1e308, "y": 1.5, "yaw": 0}}, "start: x = 1e\\+308 is outside bounds.x"),
    # Huge ints are refused for their size, before their span is worked out.
    ({"bounds": {"x": [-10**308, 10**308], "y": [0, 3]}}, r"bounds.x = \[-1e\+308, 1e\+308\] goes past"),
    # Far from the origin, floats are too coarse for the grid: near 1e20 they
    # are 16384 apart, and a 6 m room there read as blocked. An int above 1e15
    # prints as a float, as Course.cs prints it.
    ({"bounds": {"x": [10**20, 10**20 + 6], "y": [0, 3]}}, r"bounds.x = \[1e\+20, 1e\+20\] goes past"),
    # The limit comes before min < max, so these get the limit message.
    ({"bounds": {"x": [2000, 1000], "y": [0, 3]}}, r"bounds.x = \[2000, 1000\] goes past"),
    ({"bounds": {"x": [10**308, 10**308 + 10**9], "y": [0, 3]}}, "bounds.x = .* goes past"),
    ({"obstacles": [{"shape": "cylinder", "x": 4.0000001, "y": 1, "radius": 0.1, "height": 0.3}]},
     r"obstacle 0: x = 4.0000001 is outside bounds.x \[0, 4\]"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": -1e300, "yaw": 0, "size": [0.4, 0.3, 0.6]}]},
     r"obstacle 0: y = -1e\+300 is outside bounds.y \[0, 3\]"),
    # A text wall end gets its own error, not a TypeError from the bounds check.
    ({"walls": [{"x0": "1", "y0": 0, "x1": 4, "y1": 0, "thickness": 0.1, "height": 0.5}]},
     "wall 0: x0 must be a finite number, got '1'"),
    ({"walls": [{"x0": -10**308, "y0": 0, "x1": 4, "y1": 0, "thickness": 0.1, "height": 0.5}]},
     r"wall 0: x0 = -1e\+308 is outside bounds.x \[0, 4\]"),
    ({"walls": [{"x0": 0, "y0": 0, "x1": 4, "y1": 3.5, "thickness": 0.1, "height": 0.5}]},
     r"wall 0: y1 = 3.5 is outside bounds.y \[0, 3\]"),
    ({"goals": [{"x": "1", "y": 1, "yaw": 0}]}, "goal 0: x must be a finite number, got '1'"),
    ({"start": {"x": 0.6, "y": 1.5, "yaw": float("inf")}}, "start: yaw must be a finite number"),
    ({"start": {"x": 0.6, "y": None, "yaw": 0}}, "start: y must be a finite number, got None"),
    ({"walls": [{"x0": 0, "y0": 0, "x1": 4, "y1": True, "thickness": 0.1, "height": 0.5}]}, "wall 0: y1 must be a finite number"),
    ({"walls": [{"x0": 0, "y0": 0, "x1": 4, "y1": 0, "thickness": 0, "height": 0.5}]}, "wall 0: thickness must be a number above 0, got 0"),
    ({"obstacles": [{"shape": "cylinder", "x": 1, "y": 1, "radius": -0.1, "height": 0.3}]}, "obstacle 0: radius must be a number above 0"),
    ({"obstacles": [{"shape": "cylinder", "x": 1, "y": 1, "radius": 0.1, "height": "0.3"}]}, "obstacle 0: height must be a number above 0"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0, "size": [0.4, 0.3]}]}, r"obstacle 0: size must be \[x, y, z\]"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0, "size": [0.4, 0, 0.6]}]}, r"obstacle 0: size must be \[x, y, z\]"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0, "size": 0.4}]}, r"obstacle 0: size must be \[x, y, z\]"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0, "size": [0.4, 0.3, 0.6, 0.1]}]}, r"obstacle 0: size must be \[x, y, z\]"),
    ({"obstacles": [{"shape": "box", "x": 1, "y": 1, "yaw": 0, "size": [True, 0.3, 0.6]}]}, r"obstacle 0: size must be \[x, y, z\]"),
    ({"obstacles": [{"shape": "cylinder", "x": 1, "y": 1, "radius": float("inf"), "height": 0.3}]}, "obstacle 0: radius must be a number above 0"),
    ({"walls": [{"x0": 0, "y0": 0, "x1": 4, "y1": 0, "thickness": True, "height": 0.5}]}, "wall 0: thickness must be a number above 0"),
    ({"obstacles": [{"shape": "box", "x": [1], "y": 1, "yaw": 0, "size": [0.4, 0.3, 0.6]}]}, "obstacle 0: x must be a finite number"),
])
def test_validation_names_the_problem(change, message):
    with pytest.raises(crs.CourseError, match=message):
        crs.validate(open_room(**change))


@pytest.mark.parametrize("course", [[], None, "room"])
def test_a_course_that_is_not_an_object_is_reported(course):
    with pytest.raises(crs.CourseError, match="a course must be an object"):
        crs.validate(course)


def test_a_bad_entry_is_reported_once():
    with pytest.raises(crs.CourseError) as error:
        crs.validate(open_room(goals=[7]))
    assert str(error.value).count("goal 0") == 1


def test_good_obstacles_pass():
    crs.validate(open_room(obstacles=[
        {"shape": "box", "x": 1, "y": 1, "yaw": -0.5, "size": [0.4, 0.3, 0.6]},
        {"shape": "cylinder", "x": 2, "y": 2, "radius": 0.15, "height": 0.6},
    ]))


def test_a_pose_on_the_bounds_and_a_100_m_span_pass():
    # The room's wall runs along the y = 0 edge, from x 0 to 4.
    crs.validate(open_room(bounds={"x": [0, 100], "y": [0, 3]}, start={"x": 0, "y": 3, "yaw": 0}))


def test_a_room_at_the_coordinate_limit_passes_and_is_clear():
    # Floats at 1000 m are still fine enough for 5 cm cells.
    room = {"format": 1, "name": "edge", "bounds": {"x": [994, 1000], "y": [-1000, -995]},
            "walls": [], "obstacles": [], "start": {"x": 995, "y": -997.5, "yaw": 0},
            "goals": [{"x": 999, "y": -997.5, "yaw": 0}]}
    crs.validate(room)
    assert crs.check_clearance(room, 0.2) == []


@pytest.mark.parametrize("bounds_x", [[4, 0], [200, 400], [2000, 2010]],
                         ids=["min-over-max", "over-the-span", "past-the-limit"])
def test_a_pose_is_not_compared_with_bad_bounds(bounds_x):
    # bounds.x is already wrong, so the start and wall aren't also reported as
    # outside it. The start at x 0.6 is outside [200, 400] and [2000, 2010].
    with pytest.raises(crs.CourseError) as error:
        crs.validate(open_room(bounds={"x": bounds_x, "y": [0, 3]}))
    assert "outside" not in str(error.value)


def test_a_missing_name_is_reported_once():
    room = open_room()
    del room["name"]
    with pytest.raises(crs.CourseError) as error:
        crs.validate(room)
    assert str(error.value).count("name") == 1


CASES = pathlib.Path(__file__).parent / "course_cases"


@pytest.mark.parametrize("path", sorted(CASES.glob("*.json")), ids=lambda p: p.stem)
def test_shared_course_cases(path):
    # Unity's WorldTests.cs runs the same files through Course.FromJson.
    if path.stem.startswith("good_"):
        crs.load(path)
        return
    with pytest.raises(crs.CourseError) as error:
        crs.load(path)
    assert ("not valid JSON" in str(error.value)) == path.stem.startswith("syntax_")


def test_there_are_shared_course_cases_of_each_kind():
    stems = [p.stem for p in CASES.glob("*.json")]
    for prefix in ("good_", "bad_", "syntax_"):
        assert any(s.startswith(prefix) for s in stems), prefix
    assert all(s.startswith(("good_", "bad_", "syntax_")) for s in stems), stems


def _deep(levels):
    outer = inner = []
    for _ in range(levels):
        inner.append([])
        inner = inner[0]
    return outer


@pytest.mark.parametrize("where", ["course", "bounds", "walls entry", "goal x"])
def test_a_deeply_nested_value_is_reported_without_overflowing(where):
    # Python 3.14's json.load parses 100,000 levels, so validate gets them.
    # Printing the whole value in the message used to overflow the stack.
    deep = _deep(100000)
    course = {"course": lambda: deep, "bounds": lambda: open_room(bounds=deep),
              "walls entry": lambda: open_room(walls=[deep]),
              "goal x": lambda: open_room(goals=[{"x": deep, "y": 1, "yaw": 0}])}[where]()
    # A whole course that isn't an object is named by its type.
    shown = "got list" if where == "course" else r"\[\[\[\[\.\.\.\]\]\]\]"
    with pytest.raises(crs.CourseError, match=shown):
        crs.validate(course)


def test_a_long_value_is_shortened_in_the_message():
    with pytest.raises(crs.CourseError) as error:
        crs.validate(open_room(name=10**400))
    assert len(str(error.value)) < 200


@pytest.mark.parametrize("levels, refused", [(62, False), (63, True)])
def test_load_counts_objects_toward_the_nesting_limit(tmp_path, levels, refused):
    # The course is level 1, and "extra" holds levels + 1 nested objects, so
    # 62 reaches depth 64 and 63 reaches 65.
    room = json.dumps(open_room())
    path = tmp_path / "objects.json"
    path.write_text(room[:-1] + ', "extra": ' + '{"a": ' * levels + "{}" + "}" * levels + "}")
    if refused:
        with pytest.raises(crs.CourseError, match="nested more than 64 deep"):
            crs.load(path)
    else:
        crs.load(path)


def test_load_reports_very_deep_nesting_as_a_course_error(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text("[" * 100000 + "]" * 100000)
    with pytest.raises(crs.CourseError, match="not valid JSON"):
        crs.load(path)


def test_load_rejects_a_bad_file(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(open_room(format=9)))
    with pytest.raises(crs.CourseError):
        crs.load(path)


# --- frames ------------------------------------------------------------------

def test_start_frame_puts_the_start_at_the_origin():
    start = {"x": 2.0, "y": 1.0, "yaw": math.pi / 2}
    assert crs.to_start_frame(start, start) == pytest.approx({"x": 0, "y": 0, "yaw": 0})


def test_start_frame_rotates_with_the_start_heading():
    start = {"x": 2.0, "y": 1.0, "yaw": math.pi / 2}        # facing +y in the world
    ahead = {"x": 2.0, "y": 3.0, "yaw": math.pi / 2}        # 2 m in front of it
    assert crs.to_start_frame(ahead, start) == pytest.approx({"x": 2.0, "y": 0.0, "yaw": 0.0})


def test_start_frame_round_trips():
    start = {"x": 1.3, "y": -0.4, "yaw": 2.5}
    pose = {"x": -3.0, "y": 4.0, "yaw": -2.9}
    back = crs.from_start_frame(crs.to_start_frame(pose, start), start)
    assert back == pytest.approx(pose)


# --- occupancy and clearance -------------------------------------------------

def test_points_outside_the_bounds_are_occupied():
    assert crs.occupied(open_room(), -0.1, 1.0)
    assert not crs.occupied(open_room(), 2.0, 1.5)


def test_rotated_box_occupancy():
    room = open_room(obstacles=[{"shape": "box", "x": 2, "y": 1.5, "yaw": math.pi / 4, "size": [1.0, 0.1, 0.5]}])
    assert crs.occupied(room, 2.3, 1.8)       # along the rotated long side
    assert not crs.occupied(room, 2.3, 1.2)   # same distance, across it


def test_cylinder_and_wall_occupancy():
    room = open_room(obstacles=[{"shape": "cylinder", "x": 2, "y": 1.5, "radius": 0.2, "height": 0.5}])
    assert crs.occupied(room, 2.15, 1.5) and not crs.occupied(room, 2.25, 1.5)
    assert crs.occupied(room, 1.0, 0.04)      # inside the 0.1 m wall along y = 0


def test_open_room_is_fully_reachable():
    assert crs.check_clearance(open_room(), RADIUS) == []


def test_a_blocking_wall_makes_the_goal_unreachable():
    wall = {"x0": 2, "y0": 0, "x1": 2, "y1": 3, "thickness": 0.1, "height": 0.5}
    room = open_room(walls=open_room()["walls"] + [wall])
    problems = crs.check_clearance(room, RADIUS)
    assert len(problems) == 1 and "goal 0" in problems[0]


def test_a_gap_narrower_than_the_robot_blocks_it():
    def with_gap(gap):
        lower = {"x0": 2, "y0": 0, "x1": 2, "y1": 1.5 - gap / 2, "thickness": 0.1, "height": 0.5}
        upper = {"x0": 2, "y0": 1.5 + gap / 2, "x1": 2, "y1": 3, "thickness": 0.1, "height": 0.5}
        return open_room(walls=[lower, upper])
    assert crs.check_clearance(with_gap(0.35), RADIUS)       # the robot needs 0.34 m plus 0.05 m margin each side
    assert not crs.check_clearance(with_gap(0.80), RADIUS)   # a normal doorway


def test_start_inside_an_obstacle_is_reported():
    room = open_room(obstacles=[{"shape": "cylinder", "x": 0.6, "y": 1.5, "radius": 0.3, "height": 0.5}])
    assert "start" in crs.check_clearance(room, RADIUS)[0]


# --- terrain and sun ---------------------------------------------------------

def test_a_hill_is_a_raised_cosine():
    room = open_room(terrain={"hills": [{"x": 2, "y": 1.5, "radius": 1.0, "height": 0.1}]})
    assert crs.ground_height(room, 2, 1.5) == pytest.approx(0.1)
    assert crs.ground_height(room, 2.5, 1.5) == pytest.approx(0.05)
    assert crs.ground_height(room, 3, 1.5) == pytest.approx(0.0)
    assert crs.ground_height(room, 3.5, 1.5) == 0


def test_overlapping_hills_are_refused():
    # Two hills just under the limit on one spot would make a slope twice as steep.
    hill = {"x": 2, "y": 1.5, "radius": 1.0, "height": 0.1}
    with pytest.raises(crs.CourseError, match="hill 1 overlaps hill 0"):
        crs.validate(open_room(terrain={"hills": [hill, dict(hill, x=2.5)]}))
    crs.validate(open_room(terrain={"hills": [dict(hill, x=1, radius=0.9), dict(hill, x=2.9, radius=1.0)]}))


def test_slope_is_steepest_halfway_out():
    hill = {"x": 2, "y": 1.5, "radius": 1.0, "height": 0.1}
    room = open_room(terrain={"hills": [hill]})
    step = 1e-6
    rise = crs.ground_height(room, 2.5 + step, 1.5) - crs.ground_height(room, 2.5 - step, 1.5)
    assert math.degrees(math.atan(abs(rise) / (2 * step))) == pytest.approx(crs.hill_slope_deg(hill))


@pytest.mark.parametrize("change, message", [
    ({"terrain": []}, "terrain must be an object"),
    ({"terrain": {"hills": [5]}}, "hill 0 must be an object"),
    ({"terrain": {"hills": [{"x": 1, "y": 1, "radius": 1}]}}, "hill 0: missing 'height'"),
    ({"terrain": {"hills": [{"x": 1, "y": 1, "radius": -1, "height": 0.1}]}}, "hill 0: radius must be a number above 0"),
    ({"terrain": {"hills": [{"x": 1, "y": 9, "radius": 1, "height": 0.1}]}}, r"hill 0: y = 9 is outside bounds.y"),
    ({"terrain": {"hills": [{"x": 1, "y": 1, "radius": 0.5, "height": 0.1}]}}, "hill 0: .* 17.4 deg steep, more than 10"),
    ({"sun": 80}, "sun must be an object with illuminance_klux"),
    ({"sun": {"illuminance_klux": -1}}, "sun.illuminance_klux must be a number from 0 to 150"),
    ({"sun": {"illuminance_klux": True}}, "sun.illuminance_klux must be a number from 0 to 150"),
])
def test_terrain_and_sun_problems_are_named(change, message):
    with pytest.raises(crs.CourseError, match=message):
        crs.validate(open_room(**change))


def test_hills_dont_block_the_clearance_grid():
    room = open_room(terrain={"hills": [{"x": 2, "y": 1.5, "radius": 1.0, "height": 0.05}]})
    assert crs.check_clearance(room, RADIUS) == []
    assert not crs.occupied(room, 2, 1.5)
