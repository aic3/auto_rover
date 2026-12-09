"""Tests for ros2_ws/scripts/save_map.sh (ADR 0010).

A fake ros2 on PATH stands in for slam_toolbox's serialize_map service, so
these need only bash.
"""

import os
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "ros2_ws" / "scripts" / "save_map.sh"

# Logs its arguments, then writes the two files the request names unless
# FAKE_NO_FILES is set, or exits 1 if FAKE_FAIL is set. It answers with
# FAKE_RESULT, 0 by default.
FAKE_ROS2 = r"""#!/bin/bash
printf '%s\n' "$@" > "$FAKE_LOG"
[ -n "${FAKE_FAIL:-}" ] && exit 1
file=$(printf %s "$5" | sed -E "s/^\{filename: '(.*)'\}$/\1/")
if [ -z "${FAKE_NO_FILES:-}" ]; then sleep 0.01; echo graph > "$file.posegraph"; echo data > "$file.data"; fi
echo "response: slam_toolbox.srv.SerializePoseGraph_Response(result=${FAKE_RESULT:-0})"
"""


def run(tmp_path, *args, **env):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    ros2 = bin_dir / "ros2"
    ros2.write_text(FAKE_ROS2)
    ros2.chmod(0o755)
    full_env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                "FAKE_LOG": str(tmp_path / "log"), **env}
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=full_env,
                          cwd=tmp_path, timeout=30)


def test_saves_both_files_with_an_absolute_path(tmp_path):
    result = run(tmp_path, "/rover_1", "maps/house.posegraph")
    assert result.returncode == 0, result.stderr
    stem = tmp_path / "maps" / "house"
    assert (tmp_path / "log").read_text().splitlines() == [
        "service", "call", "/rover_1/slam_toolbox/serialize_map", "slam_toolbox/srv/SerializePoseGraph",
        f"{{filename: '{stem}'}}"]
    assert f"ok    {stem}.posegraph and {stem}.data" in result.stdout


def test_no_answer_says_what_to_check(tmp_path):
    result = run(tmp_path, "rover_1", "house", FAKE_FAIL="1")
    assert result.returncode == 1
    assert "no answer from /rover_1/slam_toolbox/serialize_map" in result.stderr


def test_missing_files_fail_with_the_reply(tmp_path):
    result = run(tmp_path, "rover_1", "house", FAKE_NO_FILES="1")
    assert result.returncode == 1
    assert "house.posegraph is missing, empty or older than this save" in result.stderr
    assert "result=0" in result.stderr


def test_an_old_map_left_by_a_failed_save_fails(tmp_path):
    # The service says it couldn't write, and last week's files are still there.
    for suffix in (".posegraph", ".data"):
        old = tmp_path / ("house" + suffix)
        old.write_text("old")
        os.utime(old, (1_000_000, 1_000_000))
    result = run(tmp_path, "rover_1", "house", FAKE_NO_FILES="1", FAKE_RESULT="255")
    assert result.returncode == 1
    assert "didn't save the map" in result.stderr


def test_old_files_with_a_success_reply_still_fail(tmp_path):
    for suffix in (".posegraph", ".data"):
        old = tmp_path / ("house" + suffix)
        old.write_text("old")
        os.utime(old, (1_000_000, 1_000_000))
    result = run(tmp_path, "rover_1", "house", FAKE_NO_FILES="1")
    assert result.returncode == 1
    assert "older than this save" in result.stderr


def test_bad_arguments_print_usage(tmp_path):
    for args in [(), ("rover_1",), ("--help", "x")]:
        result = run(tmp_path, *args)
        assert result.returncode == 2
        assert "usage:" in result.stderr


def test_a_quote_in_the_path_is_refused(tmp_path):
    result = run(tmp_path, "rover_1", "it's")
    assert result.returncode == 2
    assert not (tmp_path / "log").exists()
