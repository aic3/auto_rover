#!/usr/bin/env python3
"""How much CPU each process used between two snapshots, from /proc.

    proc_cpu.py snapshot > before.json
    ...                                   # the work to measure
    proc_cpu.py snapshot > after.json
    proc_cpu.py report before.json after.json

CI's Nav2 route drive (scripts/route_drive.sh) takes a snapshot before and
after the gate runner, so the report shows what planner_server,
controller_server and the rest used while the rover drove. It prints a
Markdown table, busiest first, in percent of one core: 100 % is one core kept
busy. A process is named by its executable, or by its script for Python, and
only processes in both snapshots with the same start time count, so a reused
PID can't mix two processes.

These are numbers from the CI runner's x86 cores, not the Pi 5's. Use them to
compare processes and runs, not as a Pi 5 measurement.
"""

import json
import os
import sys
import time

PYTHONS = ("python", "python3")


def process_name(argv):
    """The executable's name, or for python3, the script's or module's."""
    if not argv:
        return None
    name = os.path.basename(argv[0])
    if not name.startswith(PYTHONS):
        return name
    args = iter(argv[1:])
    for arg in args:
        if arg == "-c":
            return f"{name} -c"   # the code is no name, such as the ros2 daemon's
        if arg == "-m":
            return next(args, name)
        if not arg.startswith("-"):
            return os.path.basename(arg)
    return name


def parse_stat(text):
    """utime + stime in clock ticks, and the start time, from /proc/PID/stat."""
    # The name in parentheses can hold spaces, so split after its last ")".
    fields = text[text.rindex(")") + 2:].split()
    # Fields from 3 on: utime is 14, stime 15 and starttime 22 in proc(5).
    return int(fields[11]) + int(fields[12]), int(fields[19])


def snapshot(proc="/proc"):
    processes = {}
    for pid in os.listdir(proc):
        if not pid.isdigit():
            continue
        try:
            with open(os.path.join(proc, pid, "cmdline"), "rb") as f:
                argv = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
            with open(os.path.join(proc, pid, "stat"), encoding="utf-8", errors="replace") as f:
                ticks, started = parse_stat(f.read())
        except (OSError, ValueError, IndexError):
            continue   # gone, or a kernel thread
        name = process_name(argv)
        if name:
            processes[pid] = {"name": name, "ticks": ticks, "started": started}
    return {"time": time.monotonic(), "ticks_per_s": os.sysconf("SC_CLK_TCK"),
            "cpus": os.cpu_count(), "processes": processes}


def usage(before, after):
    """Percent of one core per process name, summed over that name's processes."""
    wall = after["time"] - before["time"]
    if wall <= 0:
        raise ValueError("the second snapshot must come after the first")
    totals = {}
    for pid, now in after["processes"].items():
        then = before["processes"].get(pid)
        if then is None or then["started"] != now["started"]:
            continue
        seconds = (now["ticks"] - then["ticks"]) / after["ticks_per_s"]
        totals[now["name"]] = totals.get(now["name"], 0.0) + seconds
    return wall, {name: 100.0 * s / wall for name, s in totals.items()}


def report(before, after, rows=15):
    wall, percent = usage(before, after)
    lines = [f"CPU per process over {wall:.0f} s of wall time, in % of one core "
             f"({after['cpus']} cores on this runner):", "",
             "| Process | CPU |", "| --- | --- |"]
    for name, value in sorted(percent.items(), key=lambda kv: (-kv[1], kv[0]))[:rows]:
        lines.append(f"| {name} | {value:.1f} % |")
    return "\n".join(lines) + "\n"


def main(argv):
    if argv[1:] == ["snapshot"]:
        json.dump(snapshot(), sys.stdout)
        return 0
    if len(argv) == 4 and argv[1] == "report":
        with open(argv[2], encoding="utf-8") as f:
            before = json.load(f)
        with open(argv[3], encoding="utf-8") as f:
            after = json.load(f)
        sys.stdout.write(report(before, after))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
