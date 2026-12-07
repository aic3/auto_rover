"""Tests for ros2_ws/scripts/proc_cpu.py, the CPU report of CI's Nav2 route drive."""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "ros2_ws" / "scripts" / "proc_cpu.py"
spec = importlib.util.spec_from_file_location("proc_cpu", SCRIPT)
proc_cpu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proc_cpu)


@pytest.mark.parametrize("argv, name", [
    (["/opt/ros/lyrical/lib/nav2_planner/planner_server", "--ros-args", "-r", "__ns:=/rover_1"], "planner_server"),
    (["/usr/bin/python3", "/ws/install/twinrover_eval/lib/twinrover_eval/gate_runner", "--course", "c.json"],
     "gate_runner"),
    (["python3", "-u", "/opt/ros/lyrical/bin/ros2", "launch"], "ros2"),
    (["/usr/bin/python3", "-c", "from ros2cli.daemon.daemonize import main; main()"], "python3 -c"),
    (["python3", "-m", "twinrover_description.profile", "--list"], "twinrover_description.profile"),
    (["python3"], "python3"),
    ([], None),
])
def test_process_name(argv, name):
    assert proc_cpu.process_name(argv) == name


def test_parse_stat_reads_cpu_ticks_and_start_time_past_a_name_with_spaces():
    # pid (comm) state ppid pgrp session tty tpgid flags minflt cminflt majflt
    # cmajflt utime stime cutime cstime priority nice threads itrealvalue starttime
    stat = "42 (my node) R 1 42 42 0 -1 4194560 10 0 0 0 150 25 0 0 20 0 3 0 9876 0 0"
    assert proc_cpu.parse_stat(stat) == (175, 9876)


def snap(time_s, **processes):
    return {"time": time_s, "ticks_per_s": 100, "cpus": 4,
            "processes": {pid: {"name": n, "ticks": t, "started": s} for pid, (n, t, s) in processes.items()}}


def test_usage_sums_a_name_and_skips_new_and_reused_pids():
    before = snap(10.0, **{"1": ("planner_server", 100, 5), "2": ("controller_server", 0, 5),
                           "3": ("controller_server", 50, 5), "4": ("old", 0, 5)})
    after = snap(20.0, **{"1": ("planner_server", 200, 5), "2": ("controller_server", 300, 5),
                          "3": ("controller_server", 150, 5), "4": ("new", 900, 7), "5": ("late", 900, 9)})
    wall, percent = proc_cpu.usage(before, after)
    assert wall == 10.0
    # 100 ticks is 1 s of CPU, over 10 s of wall time.
    assert percent == {"planner_server": pytest.approx(10.0), "controller_server": pytest.approx(40.0)}


def test_usage_refuses_snapshots_out_of_order():
    with pytest.raises(ValueError):
        proc_cpu.usage(snap(20.0), snap(10.0))


def test_report_lists_the_busiest_first():
    before = snap(0.0, **{"1": ("a", 0, 1), "2": ("b", 0, 1)})
    after = snap(10.0, **{"1": ("a", 100, 1), "2": ("b", 500, 1)})
    text = proc_cpu.report(before, after)
    assert text.index("| b | 50.0 % |") < text.index("| a | 10.0 % |")
    assert "4 cores" in text


@pytest.mark.skipif(not os.path.isdir("/proc/self"), reason="needs Linux /proc")
def test_snapshot_and_report_run_on_this_machine(tmp_path):
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    before.write_text(subprocess.run([sys.executable, str(SCRIPT), "snapshot"],
                                     capture_output=True, text=True, check=True).stdout)
    sum(i * i for i in range(200_000))   # use a little CPU in between
    after.write_text(subprocess.run([sys.executable, str(SCRIPT), "snapshot"],
                                    capture_output=True, text=True, check=True).stdout)
    assert json.loads(after.read_text())["processes"]
    out = subprocess.run([sys.executable, str(SCRIPT), "report", str(before), str(after)],
                         capture_output=True, text=True, check=True).stdout
    assert "| Process | CPU |" in out
