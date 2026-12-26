"""Tests for gate scoring and the parts of the gate runner that need no ROS graph."""

import json
import math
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


def test_gate_file_is_checked(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("gate: x\ncourses: []\n")
    with pytest.raises(gt.GateError, match="'profile', 'pass'"):
        gt.load_gate(bad)


def test_pass_limits_layer_on_the_defaults():
    assert gt.pass_limits() == gt.DEFAULT_PASS
    assert gt.pass_limits({"pass": {"max_collisions": 2}})["max_collisions"] == 2
    assert gt.pass_limits({"pass": None}) == gt.DEFAULT_PASS


def test_goal_counts_come_from_the_course_files():
    gate = PACKAGE / "gates" / "iteration0.yaml"
    counts = gt.goal_counts(gt.default_courses_dir(gate))
    names = [gt.course_name(c) for c in gt.load_gate(gate)["courses"]]
    assert sorted(counts) == sorted(names)
    assert all(n == gt.DEFAULT_GOALS for n in counts.values())


def test_cli_expects_the_goal_count_from_the_course(tmp_path, capsys):
    courses = tmp_path / "courses"
    courses.mkdir()
    (courses / "clutter_s1.json").write_text(json.dumps({"name": "clutter_s1", "goals": [{}] * 5}))
    gate = tmp_path / "gate.yaml"
    gate.write_text("gate: g\nprofile: twinrover_v1.yaml\ncourses: [{kind: clutter, seed: 1}]\npass: {}\n")
    log = tmp_path / "run.json"
    log.write_text(json.dumps(run(course="clutter_s1")))
    assert gt.main([str(gate), str(log), "--courses", str(courses)]) == 1
    assert "only 4 of 5 goals" in capsys.readouterr().out


# --- gate runner: everything but the ROS layer --------------------------------

def test_bumper_counts_presses_not_samples():
    from twinrover_eval.gate_runner import BumperCounter
    bumper = BumperCounter()
    for pressed in [False, True, True, True, False, True, False, False]:
        bumper.update(pressed)
    assert bumper.count == 2


def test_status_names():
    from twinrover_eval.gate_runner import status_name
    assert [status_name(c) for c in (4, 5, 6, 2)] == ["succeeded", "canceled", "aborted", "status_2"]


def test_goal_in_map_is_relative_to_the_start():
    from twinrover_eval.gate_runner import goal_in_map
    start = {"x": 1.0, "y": 1.0, "yaw": math.pi / 2}
    x, y, q = goal_in_map({"x": 1.0, "y": 3.0, "yaw": math.pi / 2}, start)
    assert (x, y) == pytest.approx((2.0, 0.0))
    assert q == pytest.approx((0, 0, 0, 1))


def test_goal_entry_measures_error_in_the_course_frame():
    from twinrover_eval.gate_runner import goal_entry
    entry = goal_entry(2, "succeeded", 12.345, pose=(3.0, 4.1), goal={"x": 3.0, "y": 4.0})
    assert entry == {"index": 2, "status": "succeeded", "time_s": 12.35, "error_m": pytest.approx(0.1)}
    assert goal_entry(0, "timeout", 120.0)["error_m"] is None


def test_stop_note_says_where_a_failed_goal_left_the_rover():
    from twinrover_eval.gate_runner import _yaw_quaternion, stop_note, yaw_of
    for angle in (-3.0, -0.8, 0.0, 1.2, 3.0):
        assert yaw_of(_yaw_quaternion(angle)) == pytest.approx(angle)
    yaw = yaw_of(_yaw_quaternion(-0.8))
    assert stop_note("aborted", (3.5, 1.31, yaw)) == ", stopped at (3.50, 1.31) facing -46 deg"
    assert stop_note("succeeded", (3.5, 1.31, yaw)) == ""
    assert stop_note("timeout", None) == ""


def test_motion_window_sums_up_the_last_ten_seconds():
    # Issue 129: what Nav2 asked for and what the rover did before a 105.
    from twinrover_eval.gate_runner import MotionWindow
    window = MotionWindow(window_s=10.0)
    window.add("command", 100.0, 0.5, 0.0)      # dropped: older than 10 s by the end
    window.add("command", 105.0, 0.04, -0.2)
    window.add("command", 112.0, 0.06, 1.2)
    window.add("measured", 112.0, 0.0, -0.02)
    assert window.note(113.0) == ("; last 10 s: command |v| 0.05 m/s (max 0.06), |w| 0.70 rad/s (max 1.20);"
                                  " measured |v| 0.00 m/s (max 0.00), |w| 0.02 rad/s (max 0.02)")
    window.clear()
    assert window.note(113.0) == "; last 10 s: no command speeds; no measured speeds"


def test_estimate_note_compares_nav2s_pose_with_the_goal_and_the_truth():
    from twinrover_eval.gate_runner import estimate_note
    goal = (2.0, 1.0, math.radians(120))
    note = estimate_note((2.0, 0.88, math.radians(49)), goal, (2.0, 0.85, 0.0))
    assert note == "; Nav2's estimate 0.12 m from the goal, 71 deg off its heading, 0.03 m from the ground truth"
    assert estimate_note((2.0, 0.88, 0.0), goal, None).endswith("120 deg off its heading")
    assert estimate_note(None, goal, None) == "; no feedback from Nav2"


def test_error_note_gives_nav2s_code_and_message():
    from twinrover_eval.gate_runner import error_note
    assert error_note(103, "Resulting plan has 0 poses in it.") == "; Nav2 error 103: Resulting plan has 0 poses in it."
    assert error_note(0, "") == "; Nav2 gave no error code"
    assert error_note(9000, " ") == "; Nav2 error 9000"


def test_goal_timer_counts_ros_time_not_wall_time():
    from twinrover_eval.gate_runner import GoalTimer
    timer = GoalTimer(limit_s=120.0, ros_now_s=1000.0, wall_now_s=0.0)
    # A sim at half speed: 200 s of wall time is only 100 s of sim time.
    assert timer.update(ros_now_s=1100.0, wall_now_s=200.0) is None
    assert timer.update(ros_now_s=1120.0, wall_now_s=240.0) == "timeout"
    assert timer.elapsed(1120.0) == pytest.approx(120.0)


def test_goal_timer_gives_up_when_the_clock_stops():
    from twinrover_eval.gate_runner import GoalTimer
    timer = GoalTimer(limit_s=120.0, ros_now_s=50.0, wall_now_s=0.0, stall_s=30.0)
    assert timer.update(ros_now_s=60.0, wall_now_s=10.0) is None
    # The sim pauses at 60 s: no ROS time passes while the wall clock runs on.
    assert timer.update(ros_now_s=60.0, wall_now_s=39.0) is None
    assert timer.update(ros_now_s=60.0, wall_now_s=40.0) == "clock_stalled"


def test_goal_timer_ends_the_goal_when_the_clock_goes_back():
    from twinrover_eval.gate_runner import GoalTimer
    timer = GoalTimer(limit_s=120.0, ros_now_s=500.0, wall_now_s=0.0)
    assert timer.update(ros_now_s=504.0, wall_now_s=4.0) is None
    # A sim reset sends the clock back to 10 s.
    assert timer.update(ros_now_s=10.0, wall_now_s=5.0) == "clock_reset"
    assert timer.elapsed(10.0) == pytest.approx(4.0)     # the time before the reset, not -490 s


def test_goal_timer_refuses_a_clock_that_has_not_started():
    from twinrover_eval.gate_runner import GoalTimer
    with pytest.raises(ValueError, match="wait_for_clock"):
        GoalTimer(limit_s=120.0, ros_now_s=0.0, wall_now_s=0.0)


def test_wait_for_clock_spins_until_the_first_clock_message():
    from twinrover_eval.gate_runner import wait_for_clock
    clock = {"ros": 0.0, "wall": 0.0, "spins": 0}

    def spin():
        clock["spins"] += 1
        clock["wall"] += 0.1
        if clock["spins"] == 3:
            clock["ros"] = 500.0      # /clock arrives with the sim's age
    assert wait_for_clock(spin, lambda: clock["ros"], lambda: clock["wall"], limit_s=30.0)
    assert clock["spins"] == 3


def test_wait_for_clock_gives_up_without_a_clock():
    from twinrover_eval.gate_runner import wait_for_clock
    wall = [0.0]

    def spin():
        wall[0] += 1.0
    assert not wait_for_clock(spin, lambda: 0.0, lambda: wall[0], limit_s=30.0)
    assert wall[0] == pytest.approx(30.0)


def test_a_stalled_goal_fails_the_gate():
    from twinrover_eval.gate_runner import goal_entry
    log = {"format": gt.RUN_FORMAT, "course": "c", "collisions": 0,
           "goals": [goal_entry(0, "clock_stalled", 12.0)]}
    result = gt.score_run(log, expected_goals=1)
    assert not result["passed"] and "clock_stalled" in result["reasons"][0]


def test_a_goal_someone_else_canceled_ends_the_course():
    # goal_guard cancels goals after an e-stop, and the next goal mustn't drive the rover off (PR 171 review, F4).
    from twinrover_eval.gate_runner import ENDS_COURSE, undriven
    assert set(ENDS_COURSE) == {"clock_reset", "canceled"}
    course = {"goals": [{}, {}, {}, {}]}
    assert [(g["index"], g["status"]) for g in undriven(course, 1, "canceled")] == [(2, "canceled"), (3, "canceled")]
    assert undriven(course, 3, "canceled") == []


def test_unreachable_log_fails_every_goal():
    from twinrover_eval.gate_runner import unreachable_log
    course = {"name": "clutter_s1", "goals": [{}] * 3}
    log = unreachable_log(course)
    assert [g["status"] for g in log["goals"]] == ["no_server"] * 3
    assert not gt.score_run(log, expected_goals=3)["passed"]


def test_runner_namespace_comes_from_the_profile():
    from twinrover_eval.gate_runner import resolve_settings
    gate = PACKAGE / "gates" / "iteration0.yaml"
    assert resolve_settings(gate) == (gt.pass_limits(gt.load_gate(gate)), "rover_1")
    assert resolve_settings(gate, profile="variants/scout.yaml")[1] == "scout"
    assert resolve_settings(gate, namespace="r9")[1] == "r9"
    assert resolve_settings()[1] == "rover_1"


def test_cli_rejects_a_missing_courses_dir(tmp_path):
    with pytest.raises(SystemExit):
        gt.main([str(PACKAGE / "gates" / "iteration0.yaml"), "--courses", str(tmp_path / "typo")])
