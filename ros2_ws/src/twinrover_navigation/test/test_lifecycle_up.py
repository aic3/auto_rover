"""Tests for scripts/lifecycle_up.sh, against a fake ros2 on PATH. They need only bash."""

import os
import pathlib
import subprocess
import threading
import time

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "lifecycle_up.sh"


@pytest.fixture(autouse=True)
def fast_polls(monkeypatch):
    """Passes 0.1 s apart instead of 1 s. Each test builds its env from
    os.environ, so this reaches every run of the script."""
    monkeypatch.setenv("LIFECYCLE_UP_POLL_S", "0.1")


def fake_ros2(tmp_path, state):
    """A ros2 that always reports `state` and accepts every transition."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ros2 = bin_dir / "ros2"
    ros2.write_text(f'#!/bin/bash\n[ "$2" = get ] && echo "{state} [1]"\nexit 0\n')
    ros2.chmod(0o755)
    return {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}


def run(env, *args, timeout=20):
    began = time.monotonic()
    result = subprocess.run(["bash", str(SCRIPT), "/rover_1/slam_toolbox", *args], env=env,
                            capture_output=True, text=True, timeout=timeout)
    return result, time.monotonic() - began


def test_stops_when_the_watched_process_exits(tmp_path):
    # A node stuck in unconfigured would keep the script going for 120 s,
    # but its process is gone after 2 s, so the script should stop too.
    # Reap it as soon as it exits, as launch does: kill -0 still succeeds on a zombie.
    watched = subprocess.Popen(["sleep", "2"])
    reaper = threading.Thread(target=watched.wait)
    reaper.start()
    result, elapsed = run(fake_ros2(tmp_path, "unconfigured"), str(watched.pid))
    reaper.join()
    assert result.returncode == 0
    assert "exited" in result.stdout
    assert elapsed < 10


def test_stops_at_once_for_a_process_that_is_gone(tmp_path):
    gone = subprocess.Popen(["true"])
    gone.wait()
    result, elapsed = run(fake_ros2(tmp_path, "unconfigured"), str(gone.pid))
    assert result.returncode == 0 and elapsed < 2


@pytest.mark.parametrize("with_pid", [False, True], ids=["no-pid", "live-pid"])
def test_reports_active(tmp_path, with_pid):
    args = [str(os.getpid())] if with_pid else []
    result, _ = run(fake_ros2(tmp_path, "active"), *args)
    assert result.returncode == 0
    assert "is active" in result.stdout


# The first configure call hangs for 30 s. "reply": the node configures, but
# the reply never comes, as in CI run 47547347257. "request": the call never
# reaches the node, as after a respawn when it can go to the dead process's
# change_state service, so the script has to send configure again. Either
# way the script's 5 s timeout ends the call and it carries on to active.
@pytest.mark.parametrize("lost", ["reply", "request"])
def test_recovers_from_a_lost_call(tmp_path, lost):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("unconfigured")
    calls = tmp_path / "configure_calls"
    calls.write_text("")
    first = "echo inactive > \"$state_file\"" if lost == "reply" else ":"
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
state_file={state}
case "$2 $4" in
  "get ") echo "$(cat "$state_file") [1]" ;;
  "set configure")
    echo x >> {calls}
    if [ "$(wc -l < {calls})" -eq 1 ]; then {first}; exec sleep 30; fi
    echo inactive > "$state_file" ;;
  "set activate") echo active > "$state_file" ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    result, elapsed = run(env)
    assert result.returncode == 0
    assert "is active" in result.stdout
    assert len(calls.read_text().splitlines()) == (1 if lost == "reply" else 2)
    assert 5 <= elapsed < 15


def test_waits_for_the_node_it_comes_after(tmp_path):
    # bt_navigator is inactive, and the planner turns active only after 4 s,
    # twice the 2 s limit. The script must not send activate before then, and
    # the wait mustn't count toward the limit.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("inactive")
    early = tmp_path / "early_activates"
    early.write_text("")
    ready_at = time.time() + 4
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
planner() {{ [ "$(date +%s)" -ge {int(ready_at) + 1} ] && echo active || echo inactive; }}
case "$2 $3 $4" in
  "get /rover_1/planner_server ") echo "$(planner) [3]" ;;
  "get /rover_1/bt_navigator ") echo "$(cat {state}) [2]" ;;
  "set /rover_1/bt_navigator activate")
    [ "$(planner)" = active ] || echo x >> {early}
    echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "2"}
    began = time.monotonic()
    result = subprocess.run(["bash", str(SCRIPT), "/rover_1/bt_navigator", str(os.getpid()), "/rover_1/planner_server"],
                            env=env, capture_output=True, text=True, timeout=30)
    elapsed = time.monotonic() - began
    assert result.returncode == 0, result.stderr
    assert "waiting for /rover_1/planner_server" in result.stdout
    assert "is active" in result.stdout
    assert early.read_text() == ""
    assert elapsed > 3


def test_waits_for_every_node_it_comes_after(tmp_path):
    # Issue 131: bt_navigator waits for the planner, the controller and the
    # behavior server. The planner is active at once, the controller from its
    # 3rd lookup and the behavior server from its 3rd. Counting lookups, not
    # seconds, keeps the test from racing the script's polls (PR 133 review,
    # F1). Activate must wait for the last, and the log names each node it
    # waits on.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("inactive")
    early = tmp_path / "early_activates"
    early.write_text("")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
# Active from the 3rd lookup of server $1 on.
up_from_3rd() {{
  f={tmp_path}/gets_$1; n=$(( $(cat "$f" 2>/dev/null || echo 0) + 1 )); echo $n > "$f"
  [ $n -ge 3 ] && echo active || echo inactive
}}
behavior_up() {{ [ "$(cat {tmp_path}/gets_behavior 2>/dev/null || echo 0)" -ge 3 ] && echo active || echo inactive; }}
case "$2 $3 $4" in
  "get /rover_1/planner_server ") echo "active [3]" ;;
  "get /rover_1/controller_server ") echo "$(up_from_3rd controller) [3]" ;;
  "get /rover_1/behavior_server ") echo "$(up_from_3rd behavior) [3]" ;;
  "get /rover_1/bt_navigator ") echo "$(cat {state}) [2]" ;;
  "set /rover_1/bt_navigator activate")
    [ "$(behavior_up)" = active ] || echo x >> {early}
    echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(["bash", str(SCRIPT), "/rover_1/bt_navigator", str(os.getpid()),
                             "/rover_1/planner_server", "/rover_1/controller_server", "/rover_1/behavior_server"],
                            env=env, capture_output=True, text=True, timeout=40)
    assert result.returncode == 0, result.stderr
    assert "waiting for /rover_1/planner_server" not in result.stdout
    assert "waiting for /rover_1/controller_server" in result.stdout
    assert "waiting for /rover_1/behavior_server" in result.stdout
    assert "is active" in result.stdout
    assert early.read_text() == ""

def test_counts_an_activate_that_finishes_after_the_deadline(tmp_path):
    # SECONDS counts whole seconds, so a 2 s limit can leave only about 1 s.
    # An activate that takes 1.5 s then always outlasts the deadline, as a slow
    # one did in CI run 47602183963. The node is active, so the script must say so.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("inactive")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
case "$2 $4" in
  "get ") echo "$(cat {state}) [2]" ;;
  "set activate") sleep 1.5; echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    # 1 s passes, as in that CI run. With 0.1 s ones, the loop's own next get
    # often sees active first, and the read after the loop goes untested.
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "2",
           "LIFECYCLE_UP_POLL_S": "1"}
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "is active" in result.stdout


def daemon_fake(tmp_path, daemon_lists_it=True, warning=""):
    """A ros2 that steps one node through configure and activate, and logs every
    call. With daemon_lists_it False, a call through the daemon says "Node not
    found", as one with a stale graph would. warning goes to stderr on each get."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("unconfigured")
    calls = tmp_path / "calls"
    calls.write_text("")
    miss = "" if daemon_lists_it else '[ "${@: -1}" = --no-daemon ] || { echo "Node not found" >&2; exit 1; }'
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
echo "$*" >> {calls}
{miss}
case "$2 $4" in
  "get "*) {f'echo "{warning}" >&2; ' if warning else ''}echo "$(cat {state}) [1]" ;;
  "set configure") echo inactive > {state} ;;
  "set activate") echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "10"}
    return env, calls


def test_looks_the_node_up_directly_when_the_daemon_misses_it(tmp_path):
    env, calls = daemon_fake(tmp_path, daemon_lists_it=False)
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "is active" in result.stdout
    assert result.stdout.count("the ros2 daemon didn't list /rover_1/slam_toolbox, but a direct lookup found it") == 1
    assert "failed" not in result.stdout
    # Each call went through the daemon first, then directly.
    assert "lifecycle set /rover_1/slam_toolbox configure --no-daemon" in calls.read_text()


def test_uses_the_daemon_when_it_lists_the_node(tmp_path):
    # A direct lookup spins up its own discovery, which made CI's bringup step
    # take 310 s instead of about 200 s, so it's only for a miss.
    env, calls = daemon_fake(tmp_path)
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "--no-daemon" not in calls.read_text()
    assert "daemon didn't list" not in result.stdout


def test_keeps_stderr_out_of_the_state(tmp_path):
    env, _ = daemon_fake(tmp_path, warning="WARNING: a warning before the state")
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "is active" in result.stdout


def test_says_once_why_a_call_keeps_failing(tmp_path):
    # The node is gone both ways, so every call fails with the same message.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ros2 = bin_dir / "ros2"
    ros2.write_text('#!/bin/bash\necho "Node not found" >&2\nexit 1\n')
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "3"}
    result, _ = run(env)
    assert result.returncode == 1
    assert result.stdout.count("ros2 lifecycle get /rover_1/slam_toolbox failed: Node not found") == 1
    assert "did not reach active in 3 s (last state: no answer)" in result.stderr


def test_still_fails_when_the_node_never_activates(tmp_path):
    result, elapsed = run({**fake_ros2(tmp_path, "inactive"), "LIFECYCLE_UP_TIMEOUT": "2"})
    assert result.returncode == 1
    assert "did not reach active in 2 s (last state: inactive [1])" in result.stderr
    assert elapsed < 10


def test_says_when_another_call_fails_the_same_way(tmp_path):
    # The planner's lookup fails, then bt_navigator's own does with the same
    # message. Both calls are reported, since they point at different nodes.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gets = tmp_path / "gets"
    gets.write_text("")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
case "$2 $3" in
  "get /rover_1/bt_navigator")
    echo x >> {gets}
    [ "$(wc -l < {gets})" -eq 1 ] && {{ echo "inactive [2]"; exit 0; }} ;;
esac
echo "Node not found" >&2
exit 1
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "2"}
    result = subprocess.run(["bash", str(SCRIPT), "/rover_1/bt_navigator", str(os.getpid()), "/rover_1/planner_server"],
                            env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert result.stdout.count("ros2 lifecycle get /rover_1/planner_server failed: Node not found") == 1
    assert result.stdout.count("ros2 lifecycle get /rover_1/bt_navigator failed: Node not found") == 1


def test_says_once_when_the_node_refuses_a_transition(tmp_path):
    # ros2cli's `set` exits 0 when the node refuses, and prints
    # "Transitioning failed" to stderr.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ros2 = bin_dir / "ros2"
    ros2.write_text('#!/bin/bash\n[ "$2" = get ] && echo "unconfigured [1]" || echo "Transitioning failed" >&2\nexit 0\n')
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "3"}
    result, _ = run(env)
    assert result.returncode == 1
    assert result.stdout.count(
        "ros2 lifecycle set /rover_1/slam_toolbox configure failed: Transitioning failed") == 1
    assert "did not reach active in 3 s (last state: unconfigured [1])" in result.stderr


def stepping_fake(tmp_path, refuse):
    """A ros2 that steps one node through configure and activate. refuse(n, transition)
    is bash that's true when `set` call n (counting from 1) should be refused
    with the stderr line in $why."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("unconfigured")
    sets = tmp_path / "sets"
    sets.write_text("")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
case "$2" in
  get) echo "$(cat {state}) [1]" ;;
  set)
    echo x >> {sets}
    n=$(wc -l < {sets})
    if {refuse}; then echo "$why" >&2; exit 0; fi
    [ "$4" = configure ] && echo inactive > {state} || echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    return {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "4"}


def test_says_which_transition_was_refused(tmp_path):
    # The first configure is refused, the second works, then every activate is
    # refused. Both refusals are reported, though they share a message.
    env = stepping_fake(tmp_path, '{ why="Transitioning failed"; [ "$n" -eq 1 ] || [ "$4" = activate ]; }')
    result, _ = run(env)
    assert result.returncode == 1
    assert result.stdout.count("set /rover_1/slam_toolbox configure failed: Transitioning failed") == 1
    assert result.stdout.count("set /rover_1/slam_toolbox activate failed: Transitioning failed") == 1


def test_says_when_the_change_state_call_raises(tmp_path):
    # ros2cli's `set` also exits 0 when the service call ends in an exception.
    env = stepping_fake(tmp_path, '{ why="Exception while calling service of node \'/rover_1/slam_toolbox\': boom"; '
                                  '[ "$n" -eq 1 ]; }')
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "set /rover_1/slam_toolbox configure failed: Exception while calling service of node" in result.stdout
    assert "is active" in result.stdout


def test_says_each_new_state_once(tmp_path):
    # If the script stalls, the last state it printed shows how far it got.
    result, _ = run({**fake_ros2(tmp_path, "inactive"), "LIFECYCLE_UP_TIMEOUT": "3"})
    assert result.returncode == 1
    assert result.stdout.count("/rover_1/slam_toolbox is inactive") == 1


def test_says_each_state_on_the_way_to_active(tmp_path):
    env, _ = daemon_fake(tmp_path)
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.startswith("/rover_1/slam_toolbox is ")]
    assert lines == ["/rover_1/slam_toolbox is unconfigured", "/rover_1/slam_toolbox is inactive",
                     "/rover_1/slam_toolbox is active"]


def test_kills_a_call_that_ignores_sigterm(tmp_path):
    # rclpy catches SIGTERM and only shuts its context down, so a ros2 CLI
    # blocked elsewhere can outlive `timeout`'s TERM. In CI run 47635375129,
    # bt_navigator's run went silent after "is inactive", at its planner get.
    # Here the planner's first get ignores TERM. The script must give up on it
    # and carry on, instead of waiting for it.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("inactive")
    gets = tmp_path / "planner_gets"
    gets.write_text("")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
case "$2 $3 $4" in
  "get /rover_1/planner_server "*)
    echo x >> {gets}
    if [ "$(wc -l < {gets})" -eq 1 ]; then
      exec python3 -c "import signal, time; signal.signal(signal.SIGTERM, lambda *a: None); time.sleep(60)"
    fi
    echo "active [3]" ;;
  "get /rover_1/bt_navigator "*) echo "$(cat {state}) [2]" ;;
  "set /rover_1/bt_navigator activate") echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "20"}
    began = time.monotonic()
    result = subprocess.run(["bash", str(SCRIPT), "/rover_1/bt_navigator", str(os.getpid()), "/rover_1/planner_server"],
                            env=env, capture_output=True, text=True, timeout=40)
    elapsed = time.monotonic() - began
    assert result.returncode == 0, result.stderr
    assert "ros2 lifecycle get /rover_1/planner_server failed: no answer in 5 s" in result.stdout
    assert "/rover_1/bt_navigator is active" in result.stdout
    assert elapsed < 20


def count_gets(tmp_path, poll, after=False):
    """Runs the script for 3 s against nodes that stay inactive, and returns
    how many times it read the state of the node it polls each pass. With
    after, that's the node it waits for, which it reads 4 times slower."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gets = tmp_path / "gets"
    gets.write_text("")
    watched = "/rover_1/planner_server" if after else "/rover_1/slam_toolbox"
    ros2 = bin_dir / "ros2"
    ros2.write_text(f'#!/bin/bash\n[ "$2" = get ] || exit 0\n[ "$3" = {watched} ] && echo x >> {gets}\n'
                    'echo "inactive [2]"\n')
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "3"}
    env.pop("LIFECYCLE_UP_POLL_S")
    if poll is not None:
        env["LIFECYCLE_UP_POLL_S"] = poll
    if after:
        # The wait has no limit, so the watched process ends the run instead.
        # A thread reaps it as it exits, since kill -0 still finds a zombie.
        watcher = subprocess.Popen(["sleep", "3"])
        threading.Thread(target=watcher.wait, daemon=True).start()
        result = subprocess.run(["bash", str(SCRIPT), "/rover_1/bt_navigator", str(watcher.pid), "/rover_1/planner_server"],
                                env=env, capture_output=True, text=True, timeout=20)
    else:
        result, _ = run(env)
    return result, len(gets.read_text().splitlines())


# Each pass takes the poll interval plus the fake ros2 calls. Under heavy CPU
# load a 0.1 s pass took about 0.3 s, so the lower bounds leave room for that.
@pytest.mark.parametrize("poll, after, fewest, most", [
    (None, False, 2, 5),     # 1 s apart by default
    ("0.1", False, 6, 31),
    ("0.1", True, 4, 9),     # 0.4 s apart while it waits
    ("abc", False, 2, 5),    # not a number, so 1 s
    ("1s", False, 2, 5),
], ids=["default-1s", "0.1s", "0.1s-waiting", "abc", "1s-text"])
def test_polls_at_the_set_interval(tmp_path, poll, after, fewest, most):
    result, gets = count_gets(tmp_path, poll, after)
    assert fewest <= gets <= most, result.stdout
    if poll in ("abc", "1s"):
        assert f"LIFECYCLE_UP_POLL_S={poll} isn't a number of seconds" in result.stdout
