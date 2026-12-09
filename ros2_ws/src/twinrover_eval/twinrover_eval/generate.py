"""Generate the seeded test courses for a gate, or check that the committed ones are current.

    python3 -m twinrover_eval.generate gates/iteration0.yaml --out courses/iteration0
    python3 -m twinrover_eval.generate gates/iteration0.yaml --check courses/iteration0

The same kind and seed always give the same course, byte for byte, so a failed
run can be replayed exactly. Each course is checked for clearance against the
footprint of the gate's robot profile before it's written.

Kinds:
  clutter  one room with boxes and posts scattered across it
  rooms    three rooms joined by doorways, with a little clutter
  slalom   a corridor with posts on alternating sides
  yard     an outdoor yard: a house wall and fences, trees and planters,
           low hills and daylight (iteration 7)
"""

import argparse
import math
import pathlib
import random
import sys

from twinrover_eval import course as crs
from twinrover_eval import gate as gt

WALL = {"thickness": 0.1, "height": 0.5}
MIN_GOAL_FROM_START = 1.5   # m
MIN_GOAL_SPACING = 1.0      # m
GOAL_MARGIN = 0.15          # m of extra room around goals, so none sit tight in a corner


def _r(value):
    return round(value, 3)


def _wall(x0, y0, x1, y1):
    return {"x0": _r(x0), "y0": _r(y0), "x1": _r(x1), "y1": _r(y1), **WALL}


def _perimeter(w, h):
    return [_wall(0, 0, w, 0), _wall(w, 0, w, h), _wall(w, h, 0, h), _wall(0, h, 0, 0)]


def _random_obstacle(rng, x, y):
    height = _r(rng.uniform(0.3, 0.8))
    if rng.random() < 0.5:
        return {"shape": "box", "x": _r(x), "y": _r(y), "yaw": _r(rng.uniform(-math.pi, math.pi)),
                "size": [_r(rng.uniform(0.2, 0.6)), _r(rng.uniform(0.2, 0.6)), height]}
    return {"shape": "cylinder", "x": _r(x), "y": _r(y), "radius": _r(rng.uniform(0.08, 0.25)), "height": height}


def _scatter(rng, course, count, keep_clear, region):
    """Add up to `count` obstacles inside `region`, away from the points in `keep_clear`."""
    (x0, x1), (y0, y1) = region
    for _ in range(count * 20):
        if count == 0:
            break
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(math.hypot(x - px, y - py) < 0.8 for px, py in keep_clear):
            continue
        course["obstacles"].append(_random_obstacle(rng, x, y))
        count -= 1


def _base(kind, seed, w, h, start):
    return {"format": crs.FORMAT, "name": gt.course_name({"kind": kind, "seed": seed}), "kind": kind, "seed": seed,
            "bounds": {"x": [0, _r(w)], "y": [0, _r(h)]}, "walls": _perimeter(w, h), "obstacles": [],
            "start": {"x": _r(start[0]), "y": _r(start[1]), "yaw": _r(start[2])}, "goals": []}


def _clutter(rng, seed):
    w, h = _r(rng.uniform(5.0, 7.0)), _r(rng.uniform(4.0, 6.0))
    course = _base("clutter", seed, w, h, (0.6, h / 2, 0.0))
    _scatter(rng, course, rng.randint(8, 12), [(0.6, h / 2)], ((1.0, w - 0.4), (0.4, h - 0.4)))
    return course


def _rooms(rng, seed):
    w, h = _r(rng.uniform(7.0, 9.0)), _r(rng.uniform(5.0, 6.0))
    course = _base("rooms", seed, w, h, (0.6, h / 4, 0.0))
    door = 0.9
    split_x, split_y = _r(w * rng.uniform(0.4, 0.55)), _r(h * rng.uniform(0.45, 0.55))
    # A vertical wall splits left from right, with a doorway at a random height.
    d1 = rng.uniform(0.5, h - door - 0.5)
    course["walls"] += [_wall(split_x, 0, split_x, d1), _wall(split_x, d1 + door, split_x, h)]
    # The right half splits into two rooms, with a doorway between them.
    d2 = rng.uniform(split_x + 0.5, w - door - 0.5)
    course["walls"] += [_wall(split_x, split_y, d2, split_y), _wall(d2 + door, split_y, w, split_y)]
    keep = [(0.6, h / 4), (split_x, d1 + door / 2), (d2 + door / 2, split_y)]
    _scatter(rng, course, 2, keep, ((1.0, split_x - 0.5), (0.5, h - 0.5)))
    _scatter(rng, course, 2, keep, ((split_x + 0.5, w - 0.5), (0.5, split_y - 0.5)))
    _scatter(rng, course, 2, keep, ((split_x + 0.5, w - 0.5), (split_y + 0.5, h - 0.5)))
    return course


def _slalom(rng, seed):
    length, width = _r(rng.uniform(8.0, 10.0)), 1.8
    course = _base("slalom", seed, length, width, (0.6, width / 2, 0.0))
    x, side = 1.8, 1
    while x < length - 1.2:
        # Each post sits against one wall, leaving a gap on the other side.
        r = _r(rng.uniform(0.12, 0.2))
        y = width / 2 + side * _r(rng.uniform(0.25, 0.35))
        course["obstacles"].append({"shape": "cylinder", "x": _r(x), "y": _r(y), "radius": r, "height": 0.6})
        x += rng.uniform(1.1, 1.5)
        side = -side
    return course


# A yard's fences and house wall, in meters. Proposed: a typical board fence
# and the wall of a house, both well above the lidar's 0.2 m scan plane.
FENCE = {"thickness": 0.05, "height": 1.2}
HOUSE = {"thickness": 0.3, "height": 2.5}
# How far a hill stays from the start and from every wall and obstacle, in m,
# since those stand on z = 0.
HILL_CLEARANCE = 0.3


def _yard_wall(x0, y0, x1, y1, kind):
    return {"x0": _r(x0), "y0": _r(y0), "x1": _r(x1), "y1": _r(y1), **kind}


def _hill_is_clear(course, hill):
    reach = hill["radius"] + HILL_CLEARANCE
    start = course["start"]
    if math.hypot(hill["x"] - start["x"], hill["y"] - start["y"]) < reach:
        return False
    for w in course["walls"]:
        if crs._segment_distance(hill["x"], hill["y"], w["x0"], w["y0"], w["x1"], w["y1"]) < reach + w["thickness"] / 2:
            return False
    for o in course["obstacles"]:
        size = o["radius"] if o["shape"] == "cylinder" else math.hypot(o["size"][0], o["size"][1]) / 2
        if math.hypot(hill["x"] - o["x"], hill["y"] - o["y"]) < reach + size:
            return False
    return True


def _yard(rng, seed):
    """A fenced yard behind a house, the iteration-7 kind of course.

    The house wall runs along y = 0 and fences close the other three sides, so
    there are walls in lidar range everywhere, as the iteration-7 gate asks.
    Inside are a shed, up to 3 low hills in the open ground, trees (thin tall
    posts) and planters around them, and the day's sunlight.
    """
    w, h = _r(rng.uniform(10.0, 13.0)), _r(rng.uniform(8.0, 10.0))
    start = (0.8, _r(h * rng.uniform(0.3, 0.7)), 0.0)
    course = _base("yard", seed, w, h, start)
    course["walls"] = [_yard_wall(0, 0, w, 0, HOUSE), _yard_wall(w, 0, w, h, FENCE),
                       _yard_wall(w, h, 0, h, FENCE), _yard_wall(0, h, 0, 0, FENCE)]
    keep = [start[:2]]
    region = ((1.5, w - 0.6), (0.8, h - 0.6))
    # A shed in one back corner.
    shed_x, shed_y = w - rng.uniform(1.2, 1.8), h - rng.uniform(1.0, 1.5)
    course["obstacles"].append({"shape": "box", "x": _r(shed_x), "y": _r(shed_y), "yaw": 0.0,
                                "size": [_r(rng.uniform(1.2, 1.8)), _r(rng.uniform(1.0, 1.4)), 2.0]})
    keep.append((shed_x, shed_y))
    (x0, x1), (y0, y1) = region
    # Hills first, in open ground, then the trees and planters around them.
    hills = []
    for _ in range(200):
        if len(hills) == 3:
            break
        hill = {"x": _r(rng.uniform(x0, x1)), "y": _r(rng.uniform(y0, y1)),
                "radius": _r(rng.uniform(1.5, 2.5)), "height": _r(rng.uniform(0.04, 0.1))}
        if _hill_is_clear(course, hill) and all(
                math.hypot(hill["x"] - o["x"], hill["y"] - o["y"]) > hill["radius"] + o["radius"] for o in hills):
            hills.append(hill)
    placed, tries = 0, 0
    wanted = rng.randint(6, 9)
    while placed < wanted and tries < wanted * 30:
        tries += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(math.hypot(x - px, y - py) < 1.6 for px, py in keep):
            continue
        # 0.6 m is about the biggest planter's half diagonal.
        if any(math.hypot(x - hl["x"], y - hl["y"]) < hl["radius"] + HILL_CLEARANCE + 0.6 for hl in hills):
            continue
        if rng.random() < 0.5:
            course["obstacles"].append({"shape": "cylinder", "x": _r(x), "y": _r(y),
                                        "radius": _r(rng.uniform(0.08, 0.2)), "height": 2.0})
        else:
            course["obstacles"].append({"shape": "box", "x": _r(x), "y": _r(y), "yaw": _r(rng.uniform(-math.pi, math.pi)),
                                        "size": [_r(rng.uniform(0.4, 1.0)), _r(rng.uniform(0.3, 0.6)),
                                                 _r(rng.uniform(0.4, 0.7))]})
        keep.append((x, y))
        placed += 1
    course["terrain"] = {"hills": hills}
    course["sun"] = {"illuminance_klux": _r(rng.uniform(20.0, 100.0))}
    return course


KINDS = {"clutter": _clutter, "rooms": _rooms, "slalom": _slalom, "yard": _yard}


def _pick_goals(rng, course, count, clearance):
    """Pick goals that are reachable, and also roomy: GOAL_MARGIN clear of anything."""
    grid = crs.ClearanceGrid(course, clearance)
    roomy = crs.ClearanceGrid(course, clearance + GOAL_MARGIN)
    start = course["start"]
    reachable = grid.reachable_from(start["x"], start["y"])
    cells = sorted(c for c in reachable if roomy.free[c[0]][c[1]])
    goals = []
    for _ in range(4000):
        if len(goals) == count or not cells:
            break
        x, y = grid.center(*cells[rng.randrange(len(cells))])
        if math.hypot(x - start["x"], y - start["y"]) < MIN_GOAL_FROM_START:
            continue
        if any(math.hypot(x - g["x"], y - g["y"]) < MIN_GOAL_SPACING for g in goals):
            continue
        goals.append({"x": _r(x), "y": _r(y), "yaw": _r(rng.uniform(-math.pi, math.pi))})
    return goals


def generate(kind, seed, robot_radius, goals=gt.DEFAULT_GOALS):
    """Build one course. Raises CourseError if it can't place enough reachable goals."""
    if kind not in KINDS:
        raise crs.CourseError(f"unknown kind {kind!r}; known: {sorted(KINDS)}")
    rng = random.Random(f"{kind}:{seed}")
    course = KINDS[kind](rng, seed)
    course["goals"] = _pick_goals(rng, course, goals, robot_radius + crs.MARGIN)
    if len(course["goals"]) < goals:
        raise crs.CourseError(f"{course['name']}: only found {len(course['goals'])} of {goals} reachable goals")
    crs.validate(course, source=course["name"])
    problems = crs.check_clearance(course, robot_radius)
    if problems:
        raise crs.CourseError("\n".join(problems))
    return course


# --- gate files --------------------------------------------------------------

def robot_radius(profile_name):
    """The turning radius of the gate's robot, from its profile."""
    from twinrover_description.profile import find_profile, footprint, load_profile
    return footprint(load_profile(find_profile(profile_name)))[2]


def gate_courses(gate):
    radius = robot_radius(gate["profile"])
    return [generate(c["kind"], c["seed"], radius, c.get("goals", gt.DEFAULT_GOALS)) for c in gate["courses"]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gate", help="gate file listing the courses, e.g. gates/iteration0.yaml")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--out", help="write the courses into this directory")
    target.add_argument("--check", help="fail if the courses in this directory don't match the generator")
    args = parser.parse_args(argv)

    courses = gate_courses(gt.load_gate(args.gate))
    folder = pathlib.Path(args.out or args.check)
    if args.out:
        folder.mkdir(parents=True, exist_ok=True)
        for c in courses:
            crs.save(c, folder / f"{c['name']}.json")
            print(f"wrote {folder / (c['name'] + '.json')}  ({len(c['obstacles'])} obstacles, {len(c['goals'])} goals)")
        return 0

    stale = []
    expected = {f"{c['name']}.json": crs.dumps(c) for c in courses}
    for name, text in expected.items():
        path = folder / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(name)
    extra = sorted(p.name for p in folder.glob("*.json") if p.name not in expected)
    if stale or extra:
        for name in stale:
            print(f"out of date: {folder / name}", file=sys.stderr)
        for name in extra:
            print(f"not in the gate file: {folder / name}", file=sys.stderr)
        print(f"Regenerate with: python3 -m twinrover_eval.generate {args.gate} --out {folder}", file=sys.stderr)
        return 1
    print(f"courses up to date: {len(expected)} in {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
