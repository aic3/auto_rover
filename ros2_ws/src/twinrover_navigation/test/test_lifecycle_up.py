"""Tests for scripts/lifecycle_up.sh, against a fake ros2 on PATH. They need only bash."""

import os
import pathlib
import subprocess
import threading
import time

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "lifecycle_up.sh"


# lifecycle_up.sh ends every call with --no-daemon. The fakes below match on
# argument positions, so they drop it first.
DROP_NO_DAEMON = '[ "${@: -1}" = --no-daemon ] && set -- "${@:1:$#-1}"\n'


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
{DROP_NO_DAEMON}state_file={state}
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
{DROP_NO_DAEMON}planner() {{ [ "$(date +%s)" -ge {int(ready_at) + 1} ] && echo active || echo inactive; }}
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
{DROP_NO_DAEMON}case "$2 $4" in
  "get ") echo "$(cat {state}) [2]" ;;
  "set activate") sleep 1.5; echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "2"}
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "is active" in result.stdout


def test_skips_the_ros2_daemon(tmp_path):
    # A daemon whose cached graph misses the node answers "Node not found" to
    # every call that goes through it. This fake answers that way unless the
    # call ends with --no-daemon, so the script only gets the node to active
    # if every call skips the daemon.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.write_text("unconfigured")
    ros2 = bin_dir / "ros2"
    ros2.write_text(f"""#!/bin/bash
[ "${{@: -1}}" = --no-daemon ] || {{ echo "Node not found"; exit 1; }}
case "$2 $4" in
  "get --no-daemon") echo "$(cat {state}) [1]" ;;
  "set configure") echo inactive > {state} ;;
  "set activate") echo active > {state} ;;
esac
exit 0
""")
    ros2.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "LIFECYCLE_UP_TIMEOUT": "10"}
    result, _ = run(env)
    assert result.returncode == 0, result.stderr
    assert "is active" in result.stdout


def test_still_fails_when_the_node_never_activates(tmp_path):
    result, elapsed = run({**fake_ros2(tmp_path, "inactive"), "LIFECYCLE_UP_TIMEOUT": "2"})
    assert result.returncode == 1
    assert "did not reach active in 2 s (last state: inactive [1])" in result.stderr
    assert elapsed < 10
