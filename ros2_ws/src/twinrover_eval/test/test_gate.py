"""Tests for gate scoring. The runner itself needs ROS, so only its import is checked here."""

import json
import pathlib

import pytest

from twinrover_eval import gate as gt

PACKAGE = pathlib.Path(__file__).resolve().parent.parent


def run(course="clutter_s1", collisions=0, **goal_changes):
    goals = [{"index": i, "status": "succeeded", "time_s": 20.0, "error_m": 0.1} for i in range(4)]
    goals[0].update(goal_changes)
    return {"format": 1, "course": course, "goals": goals, "collisions": collisions}


def test_a_clean_run_passes():
    result = gt.score_run(run(), expected_goals=4)
    assert result["passed"] and result["reached"] == 4 and result["reasons"] == []


@pytest.mark.parametrize("changes, reason", [
    ({"status": "aborted"}, "goal 0: aborted"),
    ({"status": "timeout"}, "goal 0: timeout"),
    ({"error_m": 0.4}, "stopped 0.40 m from the goal"),
    ({"error_m": None}, "no ground-truth pose"),
    ({"time_s": 150.0}, "took 150 s"),
])
def test_a_bad_goal_fails_the_run(changes, reason):
    result = gt.score_run(run(**changes))
    assert not result["passed"] and result["reached"] == 3
    assert any(reason in r for r in result["reasons"]), result["reasons"]


def test_any_collision_fails_by_default():
    result = gt.score_run(run(collisions=1))
    assert not result["passed"] and "1 collision(s) (limit 0)" in result["reasons"]


def test_gate_limits_override_the_defaults():
    assert gt.score_run(run(error_m=0.3), {"goal_tolerance_m": 0.35})["passed"]


def test_missing_goals_fail_the_run():
    short = run()
    short["goals"] = short["goals"][:2]
    assert "only 2 of 4 goals" in gt.score_run(short, expected_goals=4)["reasons"][0]


def test_gate_needs_every_course():
    gate = {"gate": "g", "courses": [{"kind": "clutter", "seed": 1}, {"kind": "rooms", "seed": 1}], "pass": {}}
    result = gt.score_gate(gate, {"clutter_s1": run()})
    assert not result["passed"]
    assert [r["passed"] for r in result["courses"]] == [True, False]
    assert result["courses"][1]["reasons"] == ["no run log"]


def test_cli_scores_run_files(tmp_path, capsys):
    gate = PACKAGE / "gates" / "iteration0.yaml"
    names = ["clutter_s1", "clutter_s2", "clutter_s3", "rooms_s1", "rooms_s2", "slalom_s1"]
    paths = []
    for name in names:
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(run(course=name)))
        paths.append(str(path))
    assert gt.main([str(gate)] + paths + ["--json", str(tmp_path / "result.json")]) == 0
    assert "Gate iteration0: PASS" in capsys.readouterr().out
    assert json.loads((tmp_path / "result.json").read_text())["passed"]
    assert gt.main([str(gate)] + paths[:-1]) == 1


def test_runner_yaw_quaternion():
    from twinrover_eval import gate_runner
    assert gate_runner._yaw_quaternion(0.0) == pytest.approx((0, 0, 0, 1))
    assert gate_runner._yaw_quaternion(3.14159265) == pytest.approx((0, 0, 1, 0), abs=1e-6)


def test_runner_imports_with_ros():
    pytest.importorskip("rclpy")
    pytest.importorskip("nav2_msgs")
    from twinrover_eval import gate_runner
    assert callable(gate_runner.run_course)
