"""Score navigation runs against a gate.

    python3 -m twinrover_eval.gate gates/iteration0.yaml runs/*.json

Each run file is the log the gate runner writes for one course (see
gate_runner.py). A course passes when every goal succeeded within the time
limit and the tolerance, measured on the ground-truth pose, and the rover hit
nothing. The gate passes when every course in the gate file passed. A course
with no run file fails. The number of goals each course should have comes
from the course files next to the gate (courses/<gate name>/), or --courses.

Run log, format 1:
    {
      "format": 1,
      "course": "clutter_s1",
      "goals": [{"index": 0, "status": "succeeded", "time_s": 21.4, "error_m": 0.08}],
      "collisions": 0,
      "ground_truth_frame": "world"
    }
`ground_truth_frame` is the frame_id the ground-truth poses came in, for the
record; scoring ignores it. `status` is one of succeeded, aborted, canceled, rejected, timeout,
clock_stalled, clock_reset or no_server. `time_s` is on the ROS clock, so sim time in the sim. `error_m` is null when no ground-truth pose arrived.
"""

import argparse
import json
import pathlib
import sys

import yaml

RUN_FORMAT = 1
DEFAULT_PASS = {"goal_tolerance_m": 0.25, "max_collisions": 0, "goal_timeout_s": 120}
DEFAULT_GOALS = 4           # goals per course when the gate file doesn't say
GATE_KEYS = ("gate", "profile", "courses", "pass")


class GateError(ValueError):
    pass


def course_name(entry):
    """The name of a course from its kind and seed, e.g. clutter_s1. Courses and run logs use it."""
    return f"{entry['kind']}_s{entry['seed']}"


def load_gate(path):
    """Read and check a gate file. Every tool that reads one goes through here."""
    with open(path, encoding="utf-8") as handle:
        gate = yaml.safe_load(handle)
    if not isinstance(gate, dict):
        raise GateError(f"{path}: a gate file must be a mapping")
    missing = [key for key in GATE_KEYS if key not in gate]
    if missing:
        raise GateError(f"{path}: missing {', '.join(repr(k) for k in missing)}")
    return gate


def pass_limits(gate=None):
    """The gate's pass limits on top of the defaults."""
    return {**DEFAULT_PASS, **((gate or {}).get("pass") or {})}


def default_courses_dir(gate_path):
    """gates/iteration0.yaml keeps its courses in courses/iteration0/."""
    gate_path = pathlib.Path(gate_path)
    return gate_path.parent.parent / "courses" / gate_path.stem


def goal_counts(courses_dir):
    """Map course name to its number of goals, read from the course files."""
    counts = {}
    for path in sorted(pathlib.Path(courses_dir).glob("*.json")):
        with open(path, encoding="utf-8") as handle:
            course = json.load(handle)
        counts[course["name"]] = len(course["goals"])
    return counts


def score_run(run, criteria=None, expected_goals=None):
    """Return {"course", "passed", "reached", "goals", "collisions", "reasons"} for one run."""
    limits = pass_limits({"pass": criteria})
    reasons = []
    reached = 0
    goals = run.get("goals", [])
    if run.get("format") != RUN_FORMAT:
        reasons.append(f"run log format must be {RUN_FORMAT}, got {run.get('format')!r}")
    if expected_goals is not None and len(goals) < expected_goals:
        reasons.append(f"only {len(goals)} of {expected_goals} goals were attempted")
    for goal in goals:
        label = f"goal {goal.get('index', '?')}"
        problems = []
        if goal.get("status") != "succeeded":
            problems.append(f"{label}: {goal.get('status', 'no status')}")
        if goal.get("time_s") is not None and goal["time_s"] > limits["goal_timeout_s"]:
            problems.append(f"{label}: took {goal['time_s']:.0f} s (limit {limits['goal_timeout_s']} s)")
        if goal.get("error_m") is None:
            problems.append(f"{label}: no ground-truth pose to measure against")
        elif goal["error_m"] > limits["goal_tolerance_m"]:
            problems.append(f"{label}: stopped {goal['error_m']:.2f} m from the goal "
                            f"(limit {limits['goal_tolerance_m']} m)")
        if not problems:
            reached += 1
        reasons += problems
    collisions = run.get("collisions", 0)
    if collisions > limits["max_collisions"]:
        reasons.append(f"{collisions} collision(s) (limit {limits['max_collisions']})")
    if not goals:
        reasons.append("no goals in the run log")
    return {"course": run.get("course", "?"), "passed": not reasons, "reached": reached,
            "goals": len(goals), "collisions": collisions, "reasons": reasons}


def score_gate(gate, runs, goals_per_course=None):
    """Score every course in the gate. `runs` maps course name to its run log."""
    goals_per_course = goals_per_course or {}
    results = []
    for entry in gate["courses"]:
        name = course_name(entry)
        if name not in runs:
            results.append({"course": name, "passed": False, "reached": 0, "goals": 0,
                            "collisions": 0, "reasons": ["no run log"]})
            continue
        expected = goals_per_course.get(name, entry.get("goals", DEFAULT_GOALS))
        results.append(score_run(runs[name], gate.get("pass"), expected))
    return {"gate": gate["gate"], "passed": all(r["passed"] for r in results), "courses": results}


def report(result):
    lines = [f"Gate {result['gate']}: {'PASS' if result['passed'] else 'FAIL'}", ""]
    for r in result["courses"]:
        mark = "pass" if r["passed"] else "FAIL"
        lines.append(f"  {mark}  {r['course']:<14} goals {r['reached']}/{r['goals']}  collisions {r['collisions']}")
        lines += [f"          - {reason}" for reason in r["reasons"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gate", help="gate file, e.g. gates/iteration0.yaml")
    parser.add_argument("runs", nargs="*", help="run logs written by the gate runner")
    parser.add_argument("--json", help="also write the result here as JSON")
    parser.add_argument("--courses", help="course directory (default: courses/<gate name>/ beside gates/)")
    args = parser.parse_args(argv)

    if args.courses and not pathlib.Path(args.courses).is_dir():
        parser.error(f"--courses: no such directory: {args.courses}")
    gate = load_gate(args.gate)
    courses_dir = pathlib.Path(args.courses) if args.courses else default_courses_dir(args.gate)
    counts = goal_counts(courses_dir) if courses_dir.is_dir() else {}   # the default may not exist
    runs = {}
    for path in args.runs:     # a later log for the same course replaces an earlier one
        with open(path, encoding="utf-8") as handle:
            run = json.load(handle)
        runs[run.get("course")] = run
    result = score_gate(gate, runs, counts)
    print(report(result))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
