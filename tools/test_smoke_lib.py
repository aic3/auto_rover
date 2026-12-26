"""Tests for ros2_ws/scripts/smoke_lib.sh, the check helpers smoke_bringup.sh sources.

CI's bringup only calls report() when a check fails, so a green run never
shows its output. These tests source the helpers in bash with a fake ros2 on
PATH that answers from canned files, so they need only bash.
"""

import os
import pathlib
import signal
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB = ROOT / "ros2_ws" / "scripts" / "smoke_lib.sh"

# The fake ros2 prints the file named after its arguments, with "/" and " "
# turned into "_", and prints nothing if there's no such file. A key ending in
# ".err" goes to stderr instead.
FAKE_ROS2 = """#!/bin/bash
f="$FAKE_ROS2_DIR/$(printf %s "$*" | tr '/ ' '__')"
[ -f "$f.err" ] && cat "$f.err" >&2
[ -f "$f" ] && cat "$f"
exit 0
"""


def run(tmp_path, script, answers=None, **env):
    """Source smoke_lib.sh under `set -euo pipefail`, then run `script`."""
    bin_dir = tmp_path / "bin"
    answer_dir = tmp_path / "answers"
    bin_dir.mkdir(exist_ok=True)
    answer_dir.mkdir(exist_ok=True)
    ros2 = bin_dir / "ros2"
    ros2.write_text(FAKE_ROS2)
    ros2.chmod(0o755)
    for args, text in (answers or {}).items():
        (answer_dir / args.replace("/", "_").replace(" ", "_")).write_text(text)
    full_env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                "FAKE_ROS2_DIR": str(answer_dir), **env}
    return subprocess.run(["bash", "-c", f'set -euo pipefail; source "{LIB}"; {script}'],
                          env=full_env, capture_output=True, text=True, timeout=30)


TOPIC = "Type: geometry_msgs/msg/TwistStamped\nPublisher count: {}\nSubscription count: {}\n"


@pytest.mark.parametrize("name, what, args, answer, passes", [
    ("/r/ekf", "active", "lifecycle get /r/ekf", "active [3]\n", True),
    ("/r/ekf", "active", "lifecycle get /r/ekf", "inactive [2]\n", False),
    ("/r/bt", "configured", "lifecycle get /r/bt", "inactive [2]\n", True),
    ("/r/bt", "configured", "lifecycle get /r/bt", "activating [6]\n", True),
    ("/r/bt", "configured", "lifecycle get /r/bt", "unconfigured [1]\n", False),
    ("/r/ekf", "sim_time", "param get /r/ekf use_sim_time", "Boolean value is: True\n", True),
    ("/r/ekf", "sim_time", "param get /r/ekf use_sim_time", "Boolean value is: False\n", False),
    ("/r/navigate_to_pose", "action", "action list", "/r/follow_path\n/r/navigate_to_pose\n", True),
    # The whole line must match, so a prefix of another action doesn't count.
    ("/r/navigate", "action", "action list", "/r/navigate_to_pose\n", False),
    ("/r/cmd_vel", "publisher", "topic info /r/cmd_vel", TOPIC.format(1, 0), True),
    ("/r/cmd_vel", "publisher", "topic info /r/cmd_vel", TOPIC.format(0, 2), False),
    ("/r/cmd_vel", "subscriber", "topic info /r/cmd_vel", TOPIC.format(0, 2), True),
    ("/r/cmd_vel", "subscriber", "topic info /r/cmd_vel", TOPIC.format(1, 0), False),
    ("/r/cmd_vel", "TwistStamped", "topic info /r/cmd_vel", TOPIC.format(1, 0), True),
    ("/r/cmd_vel", "TwistStamped", "topic info /r/cmd_vel", "Type: geometry_msgs/msg/Twist\n", False),
    # No answer at all, as when the node or topic doesn't exist.
    ("/r/ekf", "active", "lifecycle get /r/other", "active [3]\n", False),
    # Only the daemon's answer counts when it lists the node.
    ("/r/ekf", "active", "lifecycle get /r/ekf --no-daemon", "active [3]\n", False),
])
def test_check_ok(tmp_path, name, what, args, answer, passes):
    result = run(tmp_path, f'if check_ok "{name}" "{what}"; then echo pass; else echo fail; fi', {args: answer})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ("pass" if passes else "fail")


@pytest.mark.parametrize("what", ["active", "configured"])
def test_check_ok_asks_directly_when_the_daemon_misses_the_node(tmp_path, what):
    answers = {"lifecycle get /r/bt.err": "Node not found\n", "lifecycle get /r/bt --no-daemon": "active [3]\n"}
    result = run(tmp_path, f'if check_ok /r/bt {what}; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "pass"


def test_the_sim_time_check_asks_directly_when_the_daemon_misses_the_node(tmp_path):
    # CI run 47654762899: the daemon answered "Node not found" for running nodes.
    answers = {"param get /r/ekf use_sim_time.err": "Node not found\n",
               "param get /r/ekf use_sim_time --no-daemon": "Boolean value is: True\n"}
    result = run(tmp_path, 'if check_ok /r/ekf sim_time; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "pass"


def test_the_sim_time_check_asks_directly_only_when_the_daemon_misses_the_node(tmp_path):
    # The daemon found the node and it doesn't use sim time, so a direct answer can't overrule it.
    answers = {"param get /r/ekf use_sim_time": "Boolean value is: False\n",
               "param get /r/ekf use_sim_time --no-daemon": "Boolean value is: True\n"}
    result = run(tmp_path, 'if check_ok /r/ekf sim_time; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "fail"


def test_an_action_check_asks_directly_when_the_daemon_misses_the_action(tmp_path):
    # CI runs on PR 138 (job 148041791902) and PR 140 (job 148060244728): a
    # configured server's action was missing from the daemon's list for 90 s.
    answers = {"action list": "/r/navigate_to_pose\n", "topic info /r/follow_path/_action/status --no-daemon": TOPIC.format(1, 0)}
    result = run(tmp_path, 'if check_ok /r/follow_path action; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "pass"


def test_an_action_check_fails_when_neither_answer_has_a_server(tmp_path):
    answers = {"action list": "/r/navigate_to_pose\n", "topic info /r/follow_path/_action/status --no-daemon": TOPIC.format(0, 1)}
    result = run(tmp_path, 'if check_ok /r/follow_path action; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "fail"


@pytest.mark.parametrize("daemon_answer", ["", TOPIC.format(0, 1)])
def test_a_topic_check_asks_directly_when_the_daemon_misses_the_topic(tmp_path, daemon_answer):
    # CI runs 47704633780 and 47729375155: the daemon answered "Unknown topic" or
    # a count of 0 for publishers that were running.
    answers = {"topic info /r/odom": daemon_answer, "topic info /r/odom --no-daemon": TOPIC.format(1, 1)}
    result = run(tmp_path, 'if check_ok /r/odom publisher; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "pass"


def test_a_topic_check_fails_when_neither_answer_matches(tmp_path):
    answers = {"topic info /r/odom": TOPIC.format(0, 1), "topic info /r/odom --no-daemon": TOPIC.format(0, 1)}
    result = run(tmp_path, 'if check_ok /r/odom publisher; then echo pass; else echo fail; fi', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "fail"


def test_check_ok_refuses_an_unknown_kind(tmp_path):
    result = run(tmp_path, 'if check_ok /r/x listener; then echo pass; else echo fail; fi')
    assert result.stdout.strip() == "fail"
    assert "unknown check: listener" in result.stderr


def test_wait_for_returns_once_every_check_passes(tmp_path):
    answers = {"lifecycle get /r/ekf": "active [3]\n", "topic info /r/cmd_vel": TOPIC.format(1, 0)}
    result = run(tmp_path, 'wait_for "/r/ekf|active" "/r/cmd_vel|publisher"; echo "left ${#missing[@]}"', answers)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "left 0"


def test_wait_for_leaves_the_failing_checks_in_missing(tmp_path):
    answers = {"lifecycle get /r/ekf": "active [3]\n"}
    script = 'if wait_for "/r/ekf|active" "/r/cmd_vel|publisher"; then echo ok; else echo "missing ${missing[*]}"; fi'
    result = run(tmp_path, script, answers, SMOKE_WAIT_S="0")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "missing /r/cmd_vel|publisher"


def report(tmp_path, missing, sim_time=False):
    (tmp_path / "launch.log").write_text("launch log text\n")
    (tmp_path / "clock.log").write_text("clock log text\n")
    checks = " ".join(f'"{m}"' for m in missing)
    script = (f'profile=test.yaml log="{tmp_path / "launch.log"}" clock_log="{tmp_path / "clock.log"}" '
              f'sim_time={"true" if sim_time else "false"}; missing=({checks}); report')
    return run(tmp_path, script)


def test_report_shows_action_details_for_a_missing_action(tmp_path):
    result = report(tmp_path, ["/r/ekf|active", "/r/bt|configured", "/r/follow_path|action",
                               "/r/navigate_to_pose|action"])
    assert result.returncode == 1
    err = result.stderr
    assert "FAIL  test.yaml:" in err
    assert "/r/follow_path is not an action server" in err
    assert "/r/bt is not configured" in err
    assert err.count("--- actions ---") == 1
    assert "--- ros2 action info /r/follow_path ---" in err
    assert "--- ros2 topic info /r/follow_path/_action/status --no-daemon ---" in err
    assert "--- ros2 action info /r/navigate_to_pose ---" in err
    assert "--- ros2 lifecycle get /r/bt --no-daemon ---" in err
    assert "--- ros2 lifecycle get /r/bt, through the daemon ---" in err
    assert "--- ros2 lifecycle get /r/ekf --no-daemon ---" in err
    # An action isn't a topic, so only its server's status topic gets a topic info.
    assert "ros2 topic info /r/follow_path " not in err
    assert "ros2 topic info /r/navigate_to_pose " not in err
    assert err.rstrip().endswith("launch log text")
    assert "clock log" not in err


def test_report_shows_topic_details_without_an_action_list(tmp_path):
    # The topic name holds "action", so only the check kind can add the action list.
    result = report(tmp_path, ["/r/action_cmd|publisher", "/r/ekf|sim_time"], sim_time=True)
    assert result.returncode == 1
    err = result.stderr
    assert "/r/action_cmd needs a publisher" in err
    assert "/r/ekf doesn't have use_sim_time set" in err
    assert "--- ros2 topic info /r/action_cmd --no-daemon ---" in err
    assert "--- ros2 topic info /r/action_cmd, through the daemon ---" in err
    assert "--- ros2 param get /r/ekf use_sim_time --no-daemon ---" in err
    assert "--- ros2 param get /r/ekf use_sim_time, through the daemon ---" in err
    assert "--- actions ---" not in err
    assert err.rstrip().endswith("--- stand-in clock log ---\nclock log text")


GDB_CRASH = """[ekf_node-1] [INFO] [ekf_filter_node]: Activating
[ekf_node-1] Thread 1 "ekf_node" received signal SIGSEGV, Segmentation fault.
[ekf_node-1] 0x00007f00 in robot_localization::Ekf::predict () from libekf.so
[ekf_node-1] Thread 1 (Thread 0x7f00 (LWP 42) "ekf_node"):
[ekf_node-1] #0  0x00007f00 in robot_localization::Ekf::predict () from libekf.so
"""


@pytest.mark.parametrize("log_text, warns", [
    (GDB_CRASH, True),
    (GDB_CRASH.replace("SIGSEGV, Segmentation fault", "SIGABRT, Aborted"), True),
    # The smoke test's own pkill, and a signal gdb was told to pass on.
    ("[ekf_node-1] Program terminated with signal SIGKILL, Killed.\n", False),
    ("[ekf_node-1] Program received signal SIGINT, Interrupt.\n", False),
    ("[ekf_node-1] [INFO] [ekf_filter_node]: Activating\n", False),
])
def test_crash_report_shows_gdbs_backtrace(tmp_path, log_text, warns):
    log = tmp_path / "launch.log"
    log.write_text(log_text)
    result = run(tmp_path, "crash_report", profile="chassis.yaml", log=str(log))
    assert result.returncode == 0, result.stderr
    if warns:
        assert result.stdout.startswith("::warning::chassis.yaml: a node crashed")
        assert "#0  0x00007f00 in robot_localization::Ekf::predict" in result.stdout
    else:
        assert result.stdout == ""


def test_crash_report_prints_a_long_report_and_skips_other_nodes(tmp_path):
    # gdb prints the crashing thread's stack first, then every thread's, with
    # Thread 1 last. Lines from other nodes come in between.
    lines = ['[gdb-3] Thread 1 "ekf_node" received signal SIGSEGV, Segmentation fault.',
             "[gdb-3] #0  0x00007f00 in robot_localization::Ekf::predict ()"]
    for thread in range(13, 1, -1):
        lines.append(f'[gdb-3] Thread {thread} (Thread 0x7f{thread:02} (LWP {100 + thread}) "dds"):')
        lines += [f"[gdb-3] #{frame}  0x0 in dds_frame_{frame} ()" for frame in range(6)]
        lines.append("[twist_mux-2] [INFO] [twist_mux]: still muxing")
    lines += ['[gdb-3] Thread 1 (Thread 0x7f01 (LWP 101) "ekf_node"):',
              "[gdb-3] #0  0x00007f00 in robot_localization::Ekf::predict ()",
              "[gdb-3] #20 0x00007f00 in main ()"]
    log = tmp_path / "launch.log"
    log.write_text("\n".join(lines) + "\n")
    result = run(tmp_path, "crash_report", profile="scout.yaml", log=str(log))
    assert result.returncode == 0, result.stderr
    assert "[gdb-3] #20 0x00007f00 in main ()" in result.stdout
    assert "twist_mux" not in result.stdout
    assert len(result.stdout.splitlines()) == 1 + len([x for x in lines if x.startswith("[gdb-3]")])


@pytest.mark.parametrize("prefix, log_text, code, out", [
    ("", "", 0, ""),
    ("gdb -batch --args", "[gdb-3] gdb is running ekf_node\n[gdb-7] gdb is running ekf_node\n", 0,
     "ok  chassis.yaml: gdb started the EKF 2 times\n"),
    ("gdb -batch --args", "[ekf_node-3] [INFO] [ekf_filter_node]: Activating\n", 1, ""),
    # Launch's death line quotes gdb's command line, echo included. It isn't
    # gdb's own output, so it doesn't count.
    ("gdb -batch --args", "[ERROR] [gdb-3]: process has died [pid 42, exit code -9, cmd 'gdb -q -batch "
     "-ex echo gdb is running ekf_node\\n -ex run --args /opt/ekf_node']\n", 1, ""),
])
def test_gdb_check_needs_gdbs_first_line_when_the_prefix_is_set(tmp_path, prefix, log_text, code, out):
    log = tmp_path / "launch.log"
    log.write_text(log_text)
    result = run(tmp_path, "gdb_check", profile="chassis.yaml", log=str(log), TWINROVER_EKF_PREFIX=prefix)
    assert result.returncode == code
    assert result.stdout == out
    if code:
        assert "gdb's first line isn't in the launch log" in result.stderr


def test_crash_report_stops_at_the_respawned_process(tmp_path):
    # A respawn keeps the process's tag, so the new EKF's log isn't part of the report.
    log = tmp_path / "launch.log"
    log.write_text("[gdb-3] gdb is running ekf_node\n"
                   '[gdb-3] Thread 1 "ekf_node" received signal SIGSEGV, Segmentation fault.\n'
                   "[gdb-3] #0  0x00007f00 in robot_localization::Ekf::predict ()\n"
                   "[gdb-3] gdb is running ekf_node\n"
                   "[gdb-3] [INFO] [ekf_filter_node]: Activating\n")
    result = run(tmp_path, "crash_report", profile="chassis.yaml", log=str(log))
    assert result.returncode == 0, result.stderr
    assert "Ekf::predict" in result.stdout
    assert "Activating" not in result.stdout
    assert result.stdout.count("gdb is running") == 0


# A stand-in for `ros2 launch`, started the way smoke_bringup.sh starts it: in
# its own session, with SIGINT restored. It exits on INT. Its child stands in
# for a node that hangs while it shuts down, so it ignores INT and TERM. In
# issue 116 a node like that outlived its launch and broke the next one.
# $CHILD_GROUP set runs the child under `timeout`, which puts it in a process
# group of its own, as the smoke test's ros2 calls are. The child's output
# goes to /dev/null, so if it outlives the test script, the test fails on its
# asserts instead of waiting for the child to close the output pipe.
FAKE_LAUNCH = """
( trap - INT
  exec setsid bash -c '
    if [ -n "${CHILD_GROUP:-}" ]; then wrap=(timeout 60); else wrap=(); fi
    "${wrap[@]}" bash -c "trap \\"\\" INT TERM; echo \\$\\$ > $CHILD_PID_FILE; while :; do sleep 0.1; done" >/dev/null 2>&1 &
    trap "exit 0" INT
    while :; do sleep 0.1; done' ) &
leader=$!
for _ in $(seq 50); do [ -s "$CHILD_PID_FILE" ] && break; sleep 0.1; done
"""


def process_running(pid):
    """True if `pid` is a process that hasn't exited. A zombie has exited."""
    try:
        stat = pathlib.Path(f"/proc/{pid}/stat").read_text()
    except FileNotFoundError:
        return False
    return stat.rsplit(")", 1)[1].split()[0] != "Z"


@pytest.mark.parametrize("child_group", ["", "1"])
def test_stop_session_kills_a_node_that_outlives_its_launch(tmp_path, child_group, request):
    pid_file = tmp_path / "child.pid"

    def kill_child():
        # If stop_session misses the child, don't leave it running after the test.
        try:
            os.kill(int(pid_file.read_text()), signal.SIGKILL)
        except (FileNotFoundError, ValueError, ProcessLookupError):
            pass
    request.addfinalizer(kill_child)
    script = FAKE_LAUNCH + 'stop_session "$leader"; echo "code $?"; wait "$leader" || true'
    result = run(tmp_path, script, SMOKE_STOP_WAIT_S="1", CHILD_PID_FILE=str(pid_file),
                 CHILD_GROUP=child_group)
    assert result.returncode == 0, result.stderr
    assert not process_running(int(pid_file.read_text()))
    assert "still running 1 s after SIGINT:" in result.stdout
    assert "still running 1 s after SIGTERM:" in result.stdout
    assert "after SIGKILL" not in result.stdout
    assert result.stdout.strip().endswith("code 0")


def test_stop_session_returns_at_once_when_everything_stops_on_int(tmp_path):
    script = ('( trap - INT; exec setsid bash -c \'trap "exit 0" INT; while :; do sleep 0.1; done\' ) & '
              'leader=$!; sleep 0.3; stop_session "$leader"; echo "code $?"')
    result = run(tmp_path, script, SMOKE_STOP_WAIT_S="5")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "code 0"


def test_stop_session_looks_again_after_its_last_wait(tmp_path):
    # A session that stops during the last 1 s wait has stopped. In CI on PR 123,
    # the check before the sleep saw it running, and stop_session reported it
    # "still running" with an empty process list and returned 1.
    script = ('( trap - INT; exec setsid bash -c \'trap "" INT; trap "sleep 0.3; exit 0" TERM; '
              'while :; do sleep 0.1; done\' ) & '
              'leader=$!; sleep 0.3; stop_session "$leader"; echo "code $?"')
    result = run(tmp_path, script, SMOKE_STOP_WAIT_S="1")
    assert result.returncode == 0, result.stderr
    assert "after SIGTERM" not in result.stdout
    assert result.stdout.strip().endswith("code 0")


def test_the_fastdds_profile_has_to_be_there(tmp_path):
    profile = tmp_path / "fastdds.xml"
    profile.write_text("<dds/>")
    ok = run(tmp_path, "need_fastdds_profile; echo went on", FASTDDS_DEFAULT_PROFILES_FILE=str(profile))
    assert ok.returncode == 0 and "went on" in ok.stdout
    for value in ("", str(tmp_path / "missing.xml")):
        bad = run(tmp_path, "need_fastdds_profile; echo went on", FASTDDS_DEFAULT_PROFILES_FILE=value)
        assert bad.returncode == 2 and "went on" not in bad.stdout
        assert "Source install/setup.bash first" in bad.stderr


@pytest.mark.parametrize("script", ["route_drive.sh", "fleet_drive.sh"])
def test_a_drive_checks_the_profile_after_it_can_report(script):
    # Unity waits for the "done" file that finish writes, so the check has to come after the trap (PR 174 review, F11).
    text = (LIB.parent / script).read_text()
    assert text.index("trap finish EXIT") < text.index("\nneed_fastdds_profile\n")


# exec -a gives a sleep a name of its own to find. The name is built from two
# parts, so the shell that runs the script doesn't match it.
RESPAWN = """
name="smoke-lib-{tag}"; pattern="^$name-node"
start() {{ (exec -a "$name-node" sleep 20) >/dev/null 2>&1 & }}
none="$(pids_of "$pattern")"; [ -z "$none" ]
start; first=$!
sleep 0.3
old="$(pids_of "$pattern")"
[ -n "$old" ]
kill -KILL "$first"
{after}
code=0; wait_for_new_process "$pattern" "$old" {seconds} || code=$?
kill $(pids_of "$pattern") 2>/dev/null || true
echo "code $code"
"""


@pytest.mark.parametrize("after, seconds, code", [
    # Nothing matches at the first look, 1 s after the KILL. pgrep's exit code
    # there once ended the smoke test with no message (PR 175 review, F10).
    ("(sleep 1.5; exec -a \"$name-node\" sleep 20) >/dev/null 2>&1 &", 5, 0),
    (":", 2, 1),
])
def test_waiting_for_a_respawn_outlives_the_gap(tmp_path, after, seconds, code):
    script = RESPAWN.format(tag=f"{os.getpid()}-{code}", after=after, seconds=seconds)
    result = run(tmp_path, script)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == f"code {code}"
