"""Score navigation runs against a gate.

    python3 -m twinrover_eval.gate gates/iteration0.yaml runs/*.json

Each run file is the log the gate runner writes for one course (see
gate_runner.py). A course passes when every goal succeeded within the time
limit and the tolerance, measured on the ground-truth pose, and the rover hit
nothing. The gate passes when every course in the gate file passed. A course
with no run file fails.

Run log, format 1:
    {
      "format": 1,
      "course": "clutter_s1",
      "goals": [{"index": 0, "status": "succeeded", "time_s": 21.4, "error_m": 0.08}],
      "collisions": 0
    }
`status` is one of succeeded, aborted, canceled, rejected, timeout or
no_server. `error_m` is null when no ground-truth pose arrived.
"""

import argparse
import json
import sys

import yaml

RUN_FORMAT = 1
DEFAULT_PASS = {"goal_tolerance_m": 0.25, "max_collisions": 0, "goal_timeout_s": 120}


def course_name(entry):
    return f"{entry['kind']}_s{entry['seed']}"


def score_run(run, criteria=None, expected_goals=None):
    """Return {"course", "passed", "reached", "goals", "collisions", "reasons"} for one run."""
    limits = {**DEFAULT_PASS, **(criteria or {})}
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
        expected = goals_per_course.get(name, entry.get("goals", 4))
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
    args = parser.parse_args(argv)

    with open(args.gate, encoding="utf-8") as handle:
        gate = yaml.safe_load(handle)
    runs = {}
    for path in args.runs:     # a later log for the same course replaces an earlier one
        with open(path, encoding="utf-8") as handle:
            run = json.load(handle)
        runs[run.get("course")] = run
    result = score_gate(gate, runs)
    print(report(result))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
