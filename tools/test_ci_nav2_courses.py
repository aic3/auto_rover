"""Tests for tools/ci_nav2_courses.sh, which drives courses in CI's sim job.

The script talks to two containers through docker. These tests put a fake
docker on PATH that plays both sides: for route_drive.sh it writes the files
the ROS side would, and for the editor it writes playmode.xml and the editor
log. Each call is logged, so the tests can check the order, the ROS domains
and what score_gate got. They need only bash and Python.
"""

import json
import os
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "ci_nav2_courses.sh"
GATE_COURSES = sorted(p.stem for p in (ROOT / "ros2_ws/src/twinrover_eval/courses/iteration0").glob("*.json"))
YARDS = sorted(p.stem for p in (ROOT / "ros2_ws/src/twinrover_eval/courses/iteration7").glob("*.json"))

# FAKE_ROUTE_FAIL, FAKE_UNITY_FAIL and FAKE_NO_EXIT are course names separated
# by commas. FAKE_SCORE_FAIL=1 fails score_gate, and FAKE_ROS_START_FAIL=1
# fails every docker exec -d.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, pathlib, re, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
def listed(name, course):
    return course in os.environ.get(name, "").split(",")
if args[:2] == ["exec", "-d"]:
    if os.environ.get("FAKE_ROS_START_FAIL") == "1":
        sys.exit(1)
    cmd = args[-1]
    fleet = re.search(r"fleet_drive\.sh '([^']+)' '([^']+)' '([^']+)'", cmd)
    if fleet:
        course, map_path, out = fleet.groups()
        run = course + "_fleet"
    else:
        course, out = re.search(r"route_drive\.sh '([^']+)' '([^']+)'", cmd).groups()
        run = course
        saved = re.search(r"ROUTE_SAVE_MAP='([^']+)'", cmd)
        if saved and not listed("FAKE_ROUTE_FAIL", run):
            pathlib.Path(saved.group(1)).parent.mkdir(parents=True, exist_ok=True)
            pathlib.Path(saved.group(1) + ".posegraph").write_text("graph")
    out = pathlib.Path(out)
    failed = listed("FAKE_ROUTE_FAIL", run)
    (out / "route.log").write_text(f"ok  Nav2 is active\n{course}: {'FAIL' if failed else 'PASS'}\n  - goal 0: succeeded\n")
    (out / f"{course}.json").write_text(json.dumps({"course": course}))
    (out / "cpu.md").write_text("| process | CPU |\n")
    (out / "launch.log").write_text(
        "[bt_navigator-9] [WARN] [1.0] [rover_1.bt_navigator]: error_code_name_prefixes parameters were not set.\n"
        "[controller_server-6] [WARN] [1.1] [rover_1.controller_server]: No goal checker was specified in parameter 'current_goal_checker'.\n"
        "[controller_server-6] [WARN] [1.2] [rover_1.controller_server]: Control loop missed its desired rate of 20.0 Hz.\n"
        "[slam_toolbox-5] [WARN] [1.3] [rover_1.slam_toolbox]: message filter dropped a scan\n"
        "[planner_server-7] [ERROR] [2.0] [rover_1.planner_server]: Failed to create a plan from potential\n"
        "[controller_server-6] [ERROR] [2.5] [transformPoseInTargetFrame]: Extrapolation Error looking up target frame\n"
        "[bt_navigator-9] [ERROR] [3.0] [rover_1.bt_navigator]: Goal failed error_code:208\n")
    if fleet:
        (out / "route.log").write_text((out / "route.log").read_text() + "ok    scout: /fleet/poses has (0.00, 0.44), truly at (0.00, 0.44), 0.010 m off (limit 0.2 m)\n")
    if not listed("FAKE_NO_EXIT", run):
        (out / "exit").write_text("1\n" if failed else "0\n")
    sys.exit(0)
if "unity" in args and "unity-editor" in args:
    env = dict(a.split("=", 1) for a, prev in zip(args, [""] + args) if prev == "-e")
    course = env["TWINROVER_ROUTE_COURSE"]
    results = args[args.index("-testResults") + 1]
    editor_log = args[args.index("-logFile") + 1]
    failed = listed("FAKE_UNITY_FAIL", course)
    pathlib.Path(editor_log).write_text(f"Initialize engine version: 6000.3.30f1\nroute: done\nsigned in as someone@example.com\n")
    pathlib.Path(results).write_text(f'<test-case fullname="Nav2RouteTest" result="{"Failed" if failed else "Passed"}">')
    sys.exit(2 if failed else 0)
if "score_gate" in " ".join(args):
    fail = os.environ.get("FAKE_SCORE_FAIL") == "1"
    print(f"Gate iteration0: {'FAIL' if fail else 'PASS'}")
    sys.exit(1 if fail else 0)
sys.exit(0)
'''


def run(tmp_path, *args, **env):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    docker = bin_dir / "docker"
    docker.write_text(FAKE_DOCKER)
    docker.chmod(0o755)
    log = tmp_path / "docker.log"
    log.write_text("")
    full_env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                "FAKE_LOG": str(log), "NAV2_STOP_WAIT_S": "2", **env}
    result = subprocess.run(["bash", str(SCRIPT), str(tmp_path / "out"), *args], cwd=ROOT,
                            env=full_env, capture_output=True, text=True, timeout=60)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    return result, calls


def route_calls(calls):
    return [c for c in calls if c[:2] == ["exec", "-d"]]


def test_one_course_passes(tmp_path):
    result, calls = run(tmp_path, "clutter_s1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert [c[3] for c in route_calls(calls)] == ["ROS_DOMAIN_ID=1"]
    assert not any("score_gate" in " ".join(c) for c in calls)
    summary = (tmp_path / "out/summary.md").read_text()
    assert "| clutter_s1 | PASS (exit 0) | passed |" in summary
    assert "<details><summary>clutter_s1</summary>" in summary
    assert (tmp_path / "out/clutter_s1/stop").exists()
    unity = [c for c in calls if "unity-editor" in c]
    assert len(unity) == 1 and "TWINROVER_ROUTE_TIMEOUT_S=1200" in unity[0]


def test_gate_drives_every_course_and_scores_it(tmp_path):
    result, calls = run(tmp_path, "gate")
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(GATE_COURSES) == 6
    routes = route_calls(calls)
    assert [c[3] for c in routes] == [f"ROS_DOMAIN_ID={i}" for i in range(1, 7)]
    assert [c[-1].split("route_drive.sh '")[1].split("'")[0] for c in routes] == GATE_COURSES
    score = [c for c in calls if "score_gate" in " ".join(c)]
    assert len(score) == 1
    assert score[0][-1 - len(GATE_COURSES)].endswith("gates/iteration0.yaml")
    assert [pathlib.Path(p).name for p in score[0][-len(GATE_COURSES):]] == [f"{c}.json" for c in GATE_COURSES]
    assert "Gate iteration0: PASS" in (tmp_path / "out/summary.md").read_text()


def test_a_failed_course_fails_the_run_but_the_rest_still_drive(tmp_path):
    result, calls = run(tmp_path, "clutter_s1", "rooms_s1", "slalom_s1", FAKE_ROUTE_FAIL="rooms_s1")
    assert result.returncode == 1
    assert len(route_calls(calls)) == 3
    assert "::error::rooms_s1 failed: gate runner exit 1, Unity exit 0" in result.stdout
    assert "| rooms_s1 | FAIL (exit 1) | passed |" in (tmp_path / "out/summary.md").read_text()


def test_a_failed_unity_test_fails_the_run(tmp_path):
    result, _ = run(tmp_path, "clutter_s1", FAKE_UNITY_FAIL="clutter_s1")
    assert result.returncode == 1
    assert "| clutter_s1 | PASS (exit 0) | failed (exit 2) |" in (tmp_path / "out/summary.md").read_text()
    # The end of the editor log is printed, without lines that could name the account.
    assert "--- end of the editor log ---" in result.stdout
    assert "@example.com" not in result.stdout


def test_a_failed_score_fails_the_gate(tmp_path):
    result, _ = run(tmp_path, "gate", FAKE_SCORE_FAIL="1")
    assert result.returncode == 1
    assert "Gate iteration0: FAIL" in (tmp_path / "out/summary.md").read_text()


def test_a_ros_side_that_never_stops_is_killed_and_fails(tmp_path):
    result, calls = run(tmp_path, "clutter_s1", "clutter_s2", FAKE_NO_EXIT="clutter_s1")
    assert result.returncode == 1
    assert "clutter_s1: the ROS side didn't stop in 2 s" in result.stdout
    assert any(c[:3] == ["exec", "ros", "pkill"] for c in calls)
    assert "| clutter_s1 | PASS (exit missing) |" in (tmp_path / "out/summary.md").read_text()
    assert len(route_calls(calls)) == 2


def test_no_courses_is_a_usage_error(tmp_path):
    result, calls = run(tmp_path)
    assert result.returncode == 2
    assert calls == []


def test_a_ros_side_that_doesnt_start_skips_unity(tmp_path):
    result, calls = run(tmp_path, "clutter_s1", FAKE_ROS_START_FAIL="1")
    assert result.returncode == 1
    assert "clutter_s1: couldn't start route_drive.sh" in result.stdout
    assert not any("unity-editor" in c for c in calls)


def test_a_course_that_isnt_committed_is_refused(tmp_path):
    for name in ["clutter_s9", "clutter_s1'; touch pwned; '"]:
        result, calls = run(tmp_path, "clutter_s1", name)
        assert result.returncode == 2
        assert calls == []


def nav2_section(stdout, course):
    group = stdout.split(f"::group::{course}", 1)[1].split("::endgroup::", 1)[0]
    return group.split("--- Nav2 warnings and errors ---", 1)[1] if "--- Nav2 warnings and errors ---" in group else None


def test_a_failed_course_prints_why_nav2_gave_up(tmp_path):
    result, _ = run(tmp_path, "clutter_s1", "rooms_s2", FAKE_ROUTE_FAIL="rooms_s2")
    assert result.returncode == 1
    assert nav2_section(result.stdout, "clutter_s1") is None
    section = nav2_section(result.stdout, "rooms_s2")
    assert "[rover_1.planner_server]: Failed to create a plan from potential" in section
    assert "Goal failed error_code:208" in section
    # A helper's logger inside a Nav2 server shows too (issue 129).
    assert "[transformPoseInTargetFrame]: Extrapolation Error" in section
    # Not the notes and jitter every course prints, nor other nodes.
    for noise in ("error_code_name_prefixes", "No goal checker", "Control loop missed", "slam_toolbox"):
        assert noise not in section


def unity_env(calls, course):
    call = next(c for c in calls if "unity-editor" in c and f"TWINROVER_ROUTE_COURSE={course}" in c)
    return dict(a.split("=", 1) for a, prev in zip(call, [""] + call) if prev == "-e")


def test_each_course_gets_its_gates_profile_in_unity(tmp_path):
    result, calls = run(tmp_path, "clutter_s1", "yard_s1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert unity_env(calls, "clutter_s1")["TWINROVER_ROUTE_PROFILE"] == "twinrover_v1"
    assert unity_env(calls, "yard_s1")["TWINROVER_ROUTE_PROFILE"] == "twinrover_v1_outdoor"


def test_gate_with_a_name_drives_that_gates_courses(tmp_path):
    result, calls = run(tmp_path, "gate:iteration7")
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(YARDS) == 3
    routes = route_calls(calls)
    assert [c[-1].split("route_drive.sh '")[1].split("'")[0] for c in routes] == YARDS
    score = [c for c in calls if "score_gate" in " ".join(c)]
    assert score[0][-1 - len(YARDS)].endswith("gates/iteration7.yaml")
    assert "## Nav2 gate iteration7: 3 courses" in (tmp_path / "out/summary.md").read_text()


def test_a_gate_that_doesnt_exist_is_refused(tmp_path):
    for arg in ["gate:iteration9", "gate:../x"]:
        result, calls = run(tmp_path, arg)
        assert result.returncode == 2, arg
        assert calls == []


def own_gate(tmp_path, profile_line, name_line="name: rover_q"):
    """A gate `gq` with one course, `quoted_s1`, and its profile, outside the repo."""
    eval_dir, profiles = tmp_path / "eval", tmp_path / "profiles"
    (eval_dir / "courses" / "gq").mkdir(parents=True)
    (eval_dir / "gates").mkdir()
    profiles.mkdir()
    (eval_dir / "courses" / "gq" / "quoted_s1.json").write_text("{}")
    (eval_dir / "gates" / "gq.yaml").write_text(f"gate: gq\n{profile_line}\n")
    (profiles / "q.yaml").write_text(f"{name_line}\n")
    return {"NAV2_EVAL_DIR": str(eval_dir), "NAV2_PROFILES_DIR": str(profiles)}


def test_quoted_gate_and_profile_values_are_read(tmp_path):
    env = own_gate(tmp_path, "profile: \"q.yaml\"   # quoted", "name: 'rover_q'")
    result, calls = run(tmp_path, "quoted_s1", **env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert unity_env(calls, "quoted_s1")["TWINROVER_ROUTE_PROFILE"] == "rover_q"


def test_a_course_without_a_unity_profile_is_refused(tmp_path):
    # Unity would keep its default profile while ROS drives another (PR 136 review, F4).
    env = own_gate(tmp_path, "profile: missing.yaml")
    result, calls = run(tmp_path, "quoted_s1", **env)
    assert result.returncode == 2
    assert "no profile name for gate gq of quoted_s1" in result.stderr
    assert calls == []


def test_a_fleet_run_maps_the_course_then_drives_two_rovers(tmp_path):
    result, calls = run(tmp_path, "fleet:clutter_s1")
    assert result.returncode == 0, result.stdout + result.stderr
    routes = [c for c in calls if c[:2] == ["exec", "-d"]]
    assert len(routes) == 2
    out = tmp_path / "out"
    assert f"ROUTE_SAVE_MAP='{out}/clutter_s1/map/clutter_s1' scripts/route_drive.sh 'clutter_s1'" in routes[0][-1]
    assert (f"FLEET_PROFILE='variants/scout.yaml' scripts/fleet_drive.sh 'clutter_s1' "
            f"'{out}/clutter_s1/map/clutter_s1' '{out}/clutter_s1_fleet'") in routes[1][-1]
    unity = [c for c in calls if "unity-editor" in c]
    assert "TWINROVER_ROUTE_FLEET=scout" not in unity[0]
    assert "TWINROVER_ROUTE_FLEET=scout" in unity[1]
    assert "TWINROVER_ROUTE_COURSE=clutter_s1" in unity[1]
    summary = (out / "summary.md").read_text()
    assert "| clutter_s1 | PASS (exit 0) | passed |" in summary
    assert "| clutter_s1_fleet | PASS (exit 0) | passed |" in summary
    assert "scout: /fleet/poses has (0.00, 0.44)" in summary


def test_a_fleet_run_is_skipped_when_the_map_run_failed(tmp_path):
    result, calls = run(tmp_path, "fleet:clutter_s1", FAKE_ROUTE_FAIL="clutter_s1")
    assert result.returncode == 1
    assert len([c for c in calls if c[:2] == ["exec", "-d"]]) == 1
    assert "clutter_s1_fleet: skipped, because clutter_s1 saved no map" in result.stdout
    summary = (tmp_path / "out" / "summary.md").read_text()
    assert "| clutter_s1_fleet | skipped: clutter_s1 saved no map | not run | 0 s |" in summary
    assert "failed: clutter_s1 clutter_s1_fleet" in result.stdout


def test_a_failed_fleet_run_fails_the_job(tmp_path):
    result, _ = run(tmp_path, "fleet:clutter_s1", FAKE_ROUTE_FAIL="clutter_s1_fleet")
    assert result.returncode == 1
    assert "clutter_s1_fleet failed: gate runner exit 1" in result.stdout


def test_a_fleet_of_an_unknown_course_is_refused(tmp_path):
    result, calls = run(tmp_path, "fleet:nowhere")
    assert result.returncode == 2
    assert "no course nowhere" in result.stderr + result.stdout
    assert calls == []


def test_unity_adds_the_rover_named_in_the_fleet_profile(tmp_path):
    # FLEET_PROFILE alone picks the second rover on both sides (PR 143 review, F5).
    env = own_gate(tmp_path, "profile: q.yaml")
    (tmp_path / "profiles" / "two.yaml").write_text("name: rover_two\n")
    result, calls = run(tmp_path, "fleet:quoted_s1", FLEET_PROFILE="two.yaml", **env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FLEET_PROFILE='two.yaml' scripts/fleet_drive.sh" in route_calls(calls)[1][-1]
    unity = [c for c in calls if "unity-editor" in c]
    assert "TWINROVER_ROUTE_FLEET=rover_two" in unity[1]


def test_a_fleet_profile_that_is_not_a_committed_profile_is_refused(tmp_path):
    for bad in ["variants/none.yaml", "x'; touch pwned; '.yaml", "../profiles/variants/scout.yaml"]:
        result, calls = run(tmp_path, "fleet:clutter_s1", FLEET_PROFILE=bad)
        assert result.returncode == 2, bad
        assert "for the second rover (FLEET_PROFILE)" in result.stderr
        assert calls == []
