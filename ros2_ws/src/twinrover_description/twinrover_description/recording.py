"""MCAP recording of one rover's run: which topics, where, and the metadata that goes with it.

design.md asks that every run be recorded to MCAP, with the git commit, the
firmware version and the profile in the metadata, so a recording can be
replayed in Foxglove or in Unity and traced back to the code that made it.
Bringup's record:=true starts `ros2 bag record` with the command built here.

The topic list is twinrover_bringup's record/record.yaml. Its names are relative, as in the contract, and get the rover's
namespace here. Names that start with / stay global, such as /clock.

Kept apart from the launch files so the logic and its tests don't need ROS.
"""

import datetime
import hashlib
import os
import pathlib
import re
import subprocess

import yaml

# The contract's version line, "**Version 2.2.**".
_CONTRACT_VERSION = re.compile(r"\*\*Version (\d+\.\d+)\.\*\*")


def load_config(files):
    """Read record.yaml. With more than one file, later files win, key by key."""
    merged = {}
    for path in files:
        with open(path) as f:
            merged.update(yaml.safe_load(f) or {})
    for key in ("topics", "storage"):
        if key not in merged:
            raise ValueError(f"record config {[str(f) for f in files]} has no '{key}'")
    if not isinstance(merged["topics"], list) or not merged["topics"]:
        raise ValueError("record config 'topics' must be a non-empty list of topic names")
    return merged


def full_name(namespace, topic):
    """`topic` under `namespace`, unless it's already absolute."""
    if topic.startswith("/"):
        return topic
    ns = namespace.strip("/")
    return f"/{ns}/{topic}" if ns else f"/{topic}"


def hidden(name):
    """True for a hidden topic: one with a name part starting with _."""
    return any(part.startswith("_") for part in name.split("/"))


def topics(config, namespace):
    """The absolute topic names to record, in config order, without repeats."""
    seen = []
    for topic in config["topics"]:
        name = full_name(namespace, topic)
        if name not in seen:
            seen.append(name)
    return seen


def git_state(repo_dir):
    """(commit, dirty) of the checkout at `repo_dir`, or ("unknown", False) outside git."""
    def git(*args):
        return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(repo_dir), *args], capture_output=True, text=True, timeout=10)
    try:
        head = git("rev-parse", "HEAD")
        if head.returncode != 0:
            return "unknown", False
        status = git("status", "--porcelain", "--untracked-files=no")
        return head.stdout.strip(), bool(status.stdout.strip())
    except (OSError, subprocess.TimeoutExpired):
        return "unknown", False


def contract_version(repo_dir):
    """The ROS 2 contract's version from docs/ros2-contract.md, or "unknown"."""
    try:
        text = (pathlib.Path(repo_dir) / "docs" / "ros2-contract.md").read_text()
    except OSError:
        return "unknown"
    match = _CONTRACT_VERSION.search(text)
    return match.group(1) if match else "unknown"


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def metadata(profile, namespace, repo_dir, sim, firmware=None):
    """Key-value pairs for the recording's custom data, all strings.

    `firmware` is the firmware version string. The sim has none, and on the
    rover it comes from the firmware once iteration 1 publishes it
    (firmware/README.md). Until then a rover recording says "unknown".
    """
    if firmware is None:
        firmware = "none" if sim else "unknown"
    commit, dirty = git_state(repo_dir)
    path = profile["profile_path"]
    return {
        "git_commit": commit,
        "git_dirty": "true" if dirty else "false",
        "profile": profile["name"],
        "profile_file": os.path.basename(path),
        "profile_sha256": file_sha256(path),
        "namespace": namespace.strip("/"),
        "iteration": str(profile.get("iteration", "")),
        "environment": profile["environment"],
        "contract": contract_version(repo_dir),
        "source": "sim" if sim else "rover",
        "firmware": firmware,
    }


def bag_name(profile_name, now=None):
    """A sortable folder name for one recording, such as twinrover_v1_2026-12-08T22-30-05."""
    now = now or datetime.datetime.now()
    return f"{profile_name}_{now.strftime('%Y-%m-%dT%H-%M-%S')}"


def command(config, namespace, out_dir, custom, sim_time=False):
    """The `ros2 bag record` command line. With sim_time, stamps come from /clock."""
    cmd = ["ros2", "bag", "record", "--storage", config["storage"], "--output", str(out_dir)]
    if config.get("storage_preset"):
        cmd += ["--storage-preset-profile", config["storage_preset"]]
    if config.get("max_bag_duration_s"):
        cmd += ["--max-bag-duration", str(int(config["max_bag_duration_s"]))]
    if sim_time:
        cmd += ["--use-sim-time"]
    names = topics(config, namespace)
    # rosbag2 drops a hidden topic, such as an action's feedback, even when
    # --topics names it, unless hidden topics are allowed (PR 134 review, F1).
    if any(hidden(name) for name in names):
        cmd += ["--include-hidden-topics"]
    cmd += ["--topics", *names]
    if custom:
        cmd += ["--custom-data", *(f"{k}={v}" for k, v in custom.items())]
    return cmd


def repo_root(start):
    """The git checkout that holds `start`, found by walking up to a .git, or None.

    With `colcon build --symlink-install` the installed config links back into
    the source tree, so this finds the checkout from the package's share dir.
    """
    path = pathlib.Path(start).resolve()
    for parent in (path, *path.parents):
        if (parent / ".git").exists():
            return parent
    return None


# What a recording of a Nav2 drive must hold, as relative names. CI's sim job
# checks its recording against these (ros2_ws/scripts/route_drive.sh).
DRIVE_TOPICS = ("scan", "tf", "tf_static", "imu/data", "wheel/odom", "odometry/filtered", "map",
                "cmd_vel/nav", "cmd_vel", "/clock", "navigate_to_pose/_action/feedback",
                # fleet_member publishes the rover's pose with navigation (issue 37).
                "/fleet/poses")
REQUIRED_METADATA = ("git_commit", "profile", "profile_sha256", "contract", "source")


def check_bag(info, namespace, required=DRIVE_TOPICS):
    """Problems with a recording, from its metadata.yaml as a dict. Empty means it's fine."""
    bag = info.get("rosbag2_bagfile_information") or {}
    problems = []
    if bag.get("storage_identifier") != "mcap":
        problems.append(f"storage is {bag.get('storage_identifier')!r}, not 'mcap'")
    counts = {t["topic_metadata"]["name"]: t["message_count"] for t in bag.get("topics_with_message_count") or []}
    for topic in required:
        name = full_name(namespace, topic)
        if not counts.get(name):
            problems.append(f"no messages on {name}")
    custom = bag.get("custom_data") or {}
    for key in REQUIRED_METADATA:
        if not custom.get(key):
            problems.append(f"custom_data has no {key}")
    return problems


def main(argv=None):
    """python3 -m twinrover_description.recording --check BAG_DIR NAMESPACE"""
    import argparse
    import sys
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--check", nargs=2, metavar=("BAG_DIR", "NAMESPACE"), required=True)
    args = parser.parse_args(argv)
    bag_dir, namespace = args.check
    meta = pathlib.Path(bag_dir) / "metadata.yaml"
    if not meta.is_file():
        print(f"FAIL  no {meta}: the recorder didn't close the recording", file=sys.stderr)
        return 1
    info = yaml.safe_load(meta.read_text())
    problems = check_bag(info, namespace)
    bag = info["rosbag2_bagfile_information"]
    total = sum(t["message_count"] for t in bag.get("topics_with_message_count") or [])
    print(f"recording: {total} messages on {len(bag.get('topics_with_message_count') or [])} topics, "
          f"{bag.get('duration', {}).get('nanoseconds', 0) / 1e9:.1f} s, custom_data {bag.get('custom_data')}")
    for problem in problems:
        print(f"FAIL  {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
