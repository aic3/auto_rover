"""The course format: a seeded test world that the Unity sim builds and the gate runner drives.

A course is a JSON file. Everything is in the world frame of the course, in
meters and radians, with x forward, y left and z up (REP-103), the same as
the ROS 2 contract. Unity converts to its own axes inside its bridge folder.

    {
      "format": 1,
      "name": "clutter_s1",          # unique; also the file name
      "kind": "clutter", "seed": 1,  # how it was generated
      "bounds": {"x": [0, 6], "y": [0, 5]},
      "walls": [{"x0": 0, "y0": 0, "x1": 6, "y1": 0, "thickness": 0.1, "height": 0.5}],
      "obstacles": [
        {"shape": "box", "x": 2, "y": 1, "yaw": 0.3, "size": [0.4, 0.3, 0.6]},
        {"shape": "cylinder", "x": 4, "y": 3, "radius": 0.15, "height": 0.6}
      ],
      "start": {"x": 0.6, "y": 2.5, "yaw": 0},
      "goals": [{"x": 5, "y": 4, "yaw": 1.57}],
      "terrain": {"hills": [{"x": 3, "y": 2, "radius": 1.5, "height": 0.08}]},   # optional
      "sun": {"illuminance_klux": 60}                                            # optional
    }

The robot starts at `start`. slam_toolbox puts the `map` origin at that pose,
so the gate runner sends goals converted with `to_start_frame`.

`terrain` and `sun` are for outdoor courses, and a course without them is flat
and indoors. Each hill is a smooth bump, `height` meters tall at its center,
that falls to 0 at `radius` as a raised cosine (`ground_height`). A hill may
be at most MAX_HILL_SLOPE_DEG steep, and hills may not overlap, since their
slopes would add up. The generator keeps hills off walls, obstacles and the
start, since those stand on z = 0. The clearance checks ignore hills, because
the rover drives over them. `sun` is the daylight on the course, which the
ToF twin turns into lost range and noise. It's 0 indoors and about 100 klux
in full sun.
"""

import json
import math
import reprlib
from collections import deque

FORMAT = 1
RESOLUTION = 0.05      # m per grid cell for clearance checks
MARGIN = 0.05          # m of extra clearance on top of the robot radius
# The most a course's bounds may span on each axis, in meters. ClearanceGrid
# checks every wall and obstacle for each 5 cm cell, and generate builds two
# grids per course. Measured for check_clearance on one room with 4 walls and
# 10 posts: 0.2 s at 10 m, 5.1 s at 50 m, and 22.3 s with 656 MB at 100 m.
# The generator makes at most 10 m. To raise this a lot, limit the cell count
# (nx * ny) instead.
MAX_SPAN = 100.0
# The farthest a bound may be from the origin, in meters. The grid works in
# floats, and far from the origin they are too coarse for 5 cm cells: a 6 m room
# at x = 1e20 reads as blocked. The generator puts every course in [0, 10] m.
MAX_COORD = 1000.0
# The deepest a course file may nest lists and objects, the course itself
# counting as 1. Same as StrictJson.MaxDepth in Unity, which is Newtonsoft's
# limit. Python's json can parse far deeper, and how deep depends on the stack.
MAX_DEPTH = 64
# The steepest a hill may be, in degrees. A raised cosine is steepest halfway
# out, at atan(pi * height / (2 * radius)). Proposed: 10 deg keeps the lidar,
# 0.2 m up, from seeing the ground closer than about 1.1 m when the rover
# pitches down a slope. The tilt guard's outdoor limit is 20 deg.
MAX_HILL_SLOPE_DEG = 10.0
# The brightest sun a course may have, in klux. Full sun is about 100 klux.
MAX_SUN_KLUX = 150.0
HILL_KEYS = ("x", "y", "radius", "height")
SHAPE_KEYS = {"box": ("x", "y", "yaw", "size"), "cylinder": ("x", "y", "radius", "height")}


class CourseError(ValueError):
    pass


# --- reading and writing -----------------------------------------------------

def load(path):
    # utf-8-sig drops one BOM and json refuses a second, as Unity's Course.FromUtf8 does.
    with open(path, encoding="utf-8-sig") as handle:
        try:
            course = json.load(handle)
        # JSONDecodeError and UnicodeDecodeError are both ValueErrors, and so is
        # an int over Python's 4300-digit limit. Very deep nesting overflows
        # json's recursion.
        except (ValueError, RecursionError) as error:
            raise CourseError(f"{path}: not valid JSON: {error}") from None
    if _too_deep(course):
        raise CourseError(f"{path}: not valid JSON: nested more than {MAX_DEPTH} deep")
    validate(course, source=str(path))
    return course


def _too_deep(value):
    """True if lists and objects nest more than MAX_DEPTH deep. No recursion, so any depth is safe."""
    stack = [(value, 1)]
    while stack:
        node, depth = stack.pop()
        if isinstance(node, (list, dict)):
            if depth > MAX_DEPTH:
                return True
            stack.extend((child, depth + 1) for child in (node.values() if isinstance(node, dict) else node))
    return False


def dumps(course):
    """Stable JSON text, so regenerated courses compare equal byte for byte."""
    return json.dumps(course, indent=2) + "\n"


def save(course, path):
    validate(course, source=str(path))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(dumps(course))


def _number(value):
    """A finite int or float. bool is an int in Python, but `true` as a bound is a typo, not 1."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        # JSON reads a long digit string as an int, and one above about
        # 1.8e308 can't convert to a float. profile.py does the same.
        return False


# Messages show a value the file holds through _brief, which stops 3 levels
# down and cuts long values. A plain repr of 100,000 nested lists, which
# Python 3.14's json.load parses, overflows the stack.
_REPR = reprlib.Repr()
_REPR.maxlevel, _REPR.maxlist, _REPR.maxdict = 3, 6, 6
_REPR.maxstring = _REPR.maxlong = _REPR.maxother = 40


def _brief(value):
    return _REPR.repr(value)


def _show(value):
    """A number for a message, in full. An int above 1e15 shows as a float, so 10**308 is 1e+308."""
    return repr(float(value)) if isinstance(value, int) and abs(value) > 1e15 else repr(value)


# Sizes in meters must be above 0. Every other field is a position or a yaw.
SIZES = ("thickness", "height", "radius")


def _check_fields(label, entry, keys, errors):
    """Report each missing key in `entry`, and each value of the wrong type or range."""
    for key in keys:
        if key not in entry:
            errors.append(f"{label}: missing '{key}'")
            continue
        value = entry[key]
        if key == "size":
            if not (isinstance(value, list) and len(value) == 3 and all(_number(v) and v > 0 for v in value)):
                errors.append(f"{label}: size must be [x, y, z] in meters, each above 0, got {_brief(value)}")
        elif key in SIZES:
            if not (_number(value) and value > 0):
                errors.append(f"{label}: {key} must be a number above 0, got {_brief(value)}")
        elif not _number(value):
            errors.append(f"{label}: {key} must be a finite number, got {_brief(value)}")


def _check_inside(label, point, good_bounds, errors, keys=None):
    """Report a point outside the bounds, edges included.

    Call it only once the point's fields are numbers, and pass only the bounds
    that passed their own checks, so one problem gives one message.
    """
    for axis, (lo, hi) in good_bounds.items():
        if not lo <= point[axis] <= hi:
            key = (keys or {}).get(axis, axis)
            errors.append(f"{label}: {key} = {_show(point[axis])} is outside bounds.{axis} [{_show(lo)}, {_show(hi)}]")


def _entries(course, key, errors):
    """The list under `key`, keeping only the entries that are objects."""
    value = course.get(key, [])
    if not isinstance(value, list):
        errors.append(f"{key} must be a list, got {_brief(value)}")
        return []
    label = {"walls": "wall", "obstacles": "obstacle", "goals": "goal"}[key]
    kept = []
    for i, entry in enumerate(value):
        if isinstance(entry, dict):
            kept.append((i, entry))
        else:
            errors.append(f"{label} {i} must be an object, got {_brief(entry)}")
    return kept


def validate(course, source="course"):
    if not isinstance(course, dict):
        raise CourseError(f"{source}:\n  - a course must be an object, got {type(course).__name__}")
    errors = []
    for key in ("format", "name", "bounds", "walls", "obstacles", "start", "goals"):
        if key not in course:
            errors.append(f"missing '{key}'")
    # True == 1 and 1.0 == 1 in Python, so check the type too. Unity's Course.cs
    # also refuses a format that isn't a JSON integer.
    fmt = course.get("format")
    if type(fmt) is not int or fmt != FORMAT:
        errors.append(f"format must be {FORMAT}, got {_brief(fmt)}")
    # Unity's Course.cs needs a non-empty string, and generate uses it as a file name.
    name = course.get("name")
    if "name" in course and not (isinstance(name, str) and name):
        errors.append(f"name must be a non-empty string, got {_brief(name)}")
    bounds = course.get("bounds", {})
    if not isinstance(bounds, dict):
        errors.append(f"bounds must be an object, got {_brief(bounds)}")
        bounds = {}
    good_bounds = {}
    for axis in ("x", "y"):
        lo_hi = bounds.get(axis)
        if not (isinstance(lo_hi, list) and len(lo_hi) == 2 and all(_number(v) for v in lo_hi)):
            errors.append(f"bounds.{axis} must be [min, max] with min < max")
        # Check the ends before min < max and the span, as Course.cs does. Once
        # both are within MAX_COORD, the span is at most 2000 m, and a float
        # holds that with room to spare.
        elif any(abs(v) > MAX_COORD for v in lo_hi):
            errors.append(f"bounds.{axis} = [{_show(lo_hi[0])}, {_show(lo_hi[1])}] goes past "
                          f"the {MAX_COORD:g} m limit from the origin")
        elif not lo_hi[0] < lo_hi[1]:
            errors.append(f"bounds.{axis} must be [min, max] with min < max")
        elif (span := lo_hi[1] - lo_hi[0]) > MAX_SPAN:
            errors.append(f"bounds.{axis} spans {span!r} m, more than the {MAX_SPAN:g} m limit")
        else:
            good_bounds[axis] = lo_hi
    for i, obstacle in _entries(course, "obstacles", errors):
        shape = obstacle.get("shape")
        # Only a string can name a shape. A list or object can't be a dict key.
        need = SHAPE_KEYS.get(shape) if isinstance(shape, str) else None
        if need is None:
            errors.append(f"obstacle {i}: shape must be 'box' or 'cylinder', got {_brief(shape)}")
            continue
        before = len(errors)
        _check_fields(f"obstacle {i}", obstacle, need, errors)
        # Only the center: an obstacle on the edge can stick out, like a wall's thickness.
        if len(errors) == before:
            _check_inside(f"obstacle {i}", obstacle, good_bounds, errors)
    for i, wall in _entries(course, "walls", errors):
        before = len(errors)
        _check_fields(f"wall {i}", wall, ("x0", "y0", "x1", "y1", "thickness", "height"), errors)
        if len(errors) == before:
            for end in ("0", "1"):
                _check_inside(f"wall {i}", {"x": wall["x" + end], "y": wall["y" + end]}, good_bounds, errors,
                              keys={"x": "x" + end, "y": "y" + end})
    goals = _entries(course, "goals", errors)
    for label, pose in [("start", course.get("start"))] + [(f"goal {i}", g) for i, g in goals]:
        if not isinstance(pose, dict) or any(k not in pose for k in ("x", "y", "yaw")):
            errors.append(f"{label} needs x, y and yaw")
        else:
            before = len(errors)
            _check_fields(label, pose, ("x", "y", "yaw"), errors)
            if len(errors) == before:
                _check_inside(label, pose, good_bounds, errors)
    if not course.get("goals"):
        errors.append("needs at least one goal")
    _check_terrain(course, good_bounds, errors)
    _check_sun(course, errors)
    if errors:
        raise CourseError(f"{source}:\n  - " + "\n  - ".join(errors))


def hill_slope_deg(hill):
    """A hill's steepest slope, halfway out, in degrees."""
    return math.degrees(math.atan(math.pi * hill["height"] / (2 * hill["radius"])))


def _check_terrain(course, good_bounds, errors):
    if "terrain" not in course:
        return
    terrain = course["terrain"]
    if not isinstance(terrain, dict):
        errors.append(f"terrain must be an object, got {_brief(terrain)}")
        return
    hills = terrain.get("hills", [])
    if not isinstance(hills, list):
        errors.append(f"terrain.hills must be a list, got {_brief(hills)}")
        return
    good = []
    for i, hill in enumerate(hills):
        label = f"hill {i}"
        if not isinstance(hill, dict):
            errors.append(f"{label} must be an object, got {_brief(hill)}")
            continue
        before = len(errors)
        # x, y and height are numbers, radius and height above 0: _check_fields knows both.
        _check_fields(label, hill, HILL_KEYS, errors)
        if len(errors) > before:
            continue
        _check_inside(label, hill, good_bounds, errors)
        if hill_slope_deg(hill) > MAX_HILL_SLOPE_DEG:
            errors.append(f"{label}: height {_show(hill['height'])} m over radius {_show(hill['radius'])} m "
                          f"is {hill_slope_deg(hill):.1f} deg steep, more than {MAX_HILL_SLOPE_DEG:g}")
        # Touching is fine: both heights are 0 at the edge.
        for j, other in good:
            if math.hypot(hill["x"] - other["x"], hill["y"] - other["y"]) < hill["radius"] + other["radius"]:
                errors.append(f"{label} overlaps hill {j}")
        good.append((i, hill))


def _check_sun(course, errors):
    if "sun" not in course:
        return
    sun = course["sun"]
    if not isinstance(sun, dict) or "illuminance_klux" not in sun:
        errors.append(f"sun must be an object with illuminance_klux, got {_brief(sun)}")
        return
    klux = sun["illuminance_klux"]
    if not (_number(klux) and 0 <= klux <= MAX_SUN_KLUX):
        errors.append(f"sun.illuminance_klux must be a number from 0 to {MAX_SUN_KLUX:g}, got {_brief(klux)}")


# --- terrain -----------------------------------------------------------------

def ground_height(course, x, y):
    """The ground's height at (x, y), in meters: 0, plus each hill's raised cosine."""
    z = 0.0
    for hill in (course.get("terrain") or {}).get("hills", []):
        d = math.hypot(x - hill["x"], y - hill["y"])
        if d < hill["radius"]:
            z += hill["height"] * (1 + math.cos(math.pi * d / hill["radius"])) / 2
    return z


def sun_klux(course):
    """The course's daylight in klux, 0 when it has none."""
    return (course.get("sun") or {}).get("illuminance_klux", 0.0)


# --- frames ------------------------------------------------------------------

def to_start_frame(pose, start):
    """Express a world-frame pose relative to the start pose (the SLAM map frame)."""
    dx, dy = pose["x"] - start["x"], pose["y"] - start["y"]
    c, s = math.cos(start["yaw"]), math.sin(start["yaw"])
    yaw = math.atan2(math.sin(pose["yaw"] - start["yaw"]), math.cos(pose["yaw"] - start["yaw"]))
    return {"x": c * dx + s * dy, "y": -s * dx + c * dy, "yaw": yaw}


def from_start_frame(pose, start):
    """Inverse of `to_start_frame`."""
    c, s = math.cos(start["yaw"]), math.sin(start["yaw"])
    yaw = math.atan2(math.sin(pose["yaw"] + start["yaw"]), math.cos(pose["yaw"] + start["yaw"]))
    return {"x": start["x"] + c * pose["x"] - s * pose["y"],
            "y": start["y"] + s * pose["x"] + c * pose["y"], "yaw": yaw}


# --- occupancy and clearance -------------------------------------------------

def _segment_distance(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / length2))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def occupied(course, x, y):
    """True if the point (x, y) is inside a wall, an obstacle, or outside the bounds."""
    (xmin, xmax), (ymin, ymax) = course["bounds"]["x"], course["bounds"]["y"]
    if not (xmin <= x <= xmax and ymin <= y <= ymax):
        return True
    for w in course["walls"]:
        if _segment_distance(x, y, w["x0"], w["y0"], w["x1"], w["y1"]) <= w["thickness"] / 2:
            return True
    for o in course["obstacles"]:
        if o["shape"] == "cylinder":
            if math.hypot(x - o["x"], y - o["y"]) <= o["radius"]:
                return True
        else:
            c, s = math.cos(o["yaw"]), math.sin(o["yaw"])
            lx, ly = c * (x - o["x"]) + s * (y - o["y"]), -s * (x - o["x"]) + c * (y - o["y"])
            if abs(lx) <= o["size"][0] / 2 and abs(ly) <= o["size"][1] / 2:
                return True
    return False


class ClearanceGrid:
    """Grid of cells where the robot's center can be without touching anything.

    A cell is free when nothing lies within `clearance` meters of its center.
    Using the robot's circumscribed radius plus a margin keeps this on the safe
    side: if the grid says a goal is reachable, a planner has room to get there.
    """

    def __init__(self, course, clearance, resolution=RESOLUTION):
        self.course = course
        self.resolution = resolution
        (self.xmin, xmax), (self.ymin, ymax) = course["bounds"]["x"], course["bounds"]["y"]
        self.nx = int(round((xmax - self.xmin) / resolution))
        self.ny = int(round((ymax - self.ymin) / resolution))
        hit = [[occupied(course, *self.center(i, j)) for j in range(self.ny)] for i in range(self.nx)]
        reach = int(math.ceil(clearance / resolution))
        disk = [(di, dj) for di in range(-reach, reach + 1) for dj in range(-reach, reach + 1)
                if math.hypot(di, dj) * resolution <= clearance]
        self.free = [[True] * self.ny for _ in range(self.nx)]
        for i in range(self.nx):
            for j in range(self.ny):
                if hit[i][j]:
                    for di, dj in disk:
                        a, b = i + di, j + dj
                        if 0 <= a < self.nx and 0 <= b < self.ny:
                            self.free[a][b] = False
        # Cells within `clearance` of the boundary are blocked too.
        for i in range(self.nx):
            for j in range(self.ny):
                x, y = self.center(i, j)
                if min(x - self.xmin, xmax - x, y - self.ymin, ymax - y) < clearance:
                    self.free[i][j] = False

    def center(self, i, j):
        return self.xmin + (i + 0.5) * self.resolution, self.ymin + (j + 0.5) * self.resolution

    def cell(self, x, y):
        return int((x - self.xmin) / self.resolution), int((y - self.ymin) / self.resolution)

    def is_free(self, x, y):
        i, j = self.cell(x, y)
        return 0 <= i < self.nx and 0 <= j < self.ny and self.free[i][j]

    def reachable_from(self, x, y):
        """The set of free cells connected to (x, y), moving in 8 directions."""
        if not self.is_free(x, y):
            return set()
        start = self.cell(x, y)
        seen, queue = {start}, deque([start])
        while queue:
            i, j = queue.popleft()
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    a, b = i + di, j + dj
                    if (a, b) not in seen and 0 <= a < self.nx and 0 <= b < self.ny and self.free[a][b]:
                        seen.add((a, b))
                        queue.append((a, b))
        return seen


def check_clearance(course, robot_radius, margin=MARGIN):
    """Return a list of problems: a start or goal the robot can't reach with room to spare."""
    grid = ClearanceGrid(course, robot_radius + margin)
    start = course["start"]
    if not grid.is_free(start["x"], start["y"]):
        return [f"{course['name']}: start is too close to something for a {robot_radius:.3f} m robot"]
    reachable = grid.reachable_from(start["x"], start["y"])
    return [f"{course['name']}: goal {i} at ({g['x']}, {g['y']}) can't be reached with clearance"
            for i, g in enumerate(course["goals"]) if grid.cell(g["x"], g["y"]) not in reachable]
