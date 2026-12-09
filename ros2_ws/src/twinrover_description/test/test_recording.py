"""Tests for twinrover_description.recording, record.yaml and the Foxglove layout. They run without ROS."""

import datetime
import json
import pathlib
import re
import subprocess

import pytest

from twinrover_description import recording
from twinrover_description.profile import load_profile, profiles_dir

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
REPO = PACKAGE.parents[2]
BRINGUP = REPO / "ros2_ws" / "src" / "twinrover_bringup"
RECORD_YAML = BRINGUP / "record" / "record.yaml"
LAYOUT = BRINGUP / "foxglove" / "twinrover.json"
CONTRACT = REPO / "docs" / "ros2-contract.md"


@pytest.fixture
def config():
    return recording.load_config([RECORD_YAML])


@pytest.fixture
def v1():
    return load_profile(profiles_dir() / "twinrover_v1.yaml")


def contract_rover_topics():
    """Per-rover topic names from the contract's topic table, without the planned ones."""
    text = CONTRACT.read_text(encoding="utf-8")
    section = text.split("## Topics (per rover)")[1].split("\n## ")[0]
    names = []
    for row in section.splitlines():
        if not row.startswith("| `") or "planned" in row:
            continue
        names += re.findall(r"`([a-z_/]+)`", row.split("|")[1])
    return names


def test_records_every_contract_topic(config):
    names = contract_rover_topics()
    assert "scan" in names and "cmd_vel/nav" in names and "tf_static" in names
    missing = sorted(set(names) - set(config["topics"]))
    assert not missing, f"record.yaml doesn't record contract topics {missing}"


def test_records_the_sim_clock_globally(v1, config):
    assert "/clock" in recording.topics(config, v1["namespace"])


def test_topics_get_the_namespace_once(config):
    names = recording.topics(config, "/rover_1/")
    assert "/rover_1/scan" in names and "/rover_1/cmd_vel/nav" in names
    assert len(names) == len(set(names))
    assert recording.topics({"topics": ["scan", "scan", "/clock"]}, "") == ["/scan", "/clock"]


def test_later_layers_win_and_bad_configs_are_refused(tmp_path):
    base, overlay = tmp_path / "base.yaml", tmp_path / "overlay.yaml"
    base.write_text("storage: mcap\ntopics: [scan]\n")
    overlay.write_text("topics: [scan, imu/data]\n")
    assert recording.load_config([base, overlay])["topics"] == ["scan", "imu/data"]
    base.write_text("topics: [scan]\n")
    with pytest.raises(ValueError, match="storage"):
        recording.load_config([base])
    base.write_text("storage: mcap\ntopics: []\n")
    with pytest.raises(ValueError, match="non-empty"):
        recording.load_config([base])


def test_command_records_to_mcap_with_metadata(config, tmp_path):
    cmd = recording.command(config, "rover_1", tmp_path / "run", {"git_commit": "abc", "profile": "twinrover_v1"},
                            sim_time=True)
    assert cmd[:3] == ["ros2", "bag", "record"]
    assert cmd[cmd.index("--storage") + 1] == "mcap"
    assert cmd[cmd.index("--output") + 1] == str(tmp_path / "run")
    assert "--use-sim-time" in cmd
    topics = cmd[cmd.index("--topics") + 1:cmd.index("--custom-data")]
    assert topics == recording.topics(config, "rover_1")
    assert cmd[cmd.index("--custom-data") + 1:] == ["git_commit=abc", "profile=twinrover_v1"]
    assert "--use-sim-time" not in recording.command(config, "rover_1", tmp_path, {})


def test_hidden_action_topics_are_allowed_when_listed(config, tmp_path):
    # rosbag2 skips hidden topics named in --topics without this flag (PR 134 review, F1).
    assert "/rover_1/navigate_to_pose/_action/feedback" in recording.topics(config, "rover_1")
    assert "--include-hidden-topics" in recording.command(config, "rover_1", tmp_path, {})
    plain = {**config, "topics": ["scan", "/clock"]}
    assert "--include-hidden-topics" not in recording.command(plain, "rover_1", tmp_path, {})
    assert recording.hidden("/r/navigate_to_pose/_action/status") and not recording.hidden("/r/cmd_vel/nav")


def test_metadata_names_the_commit_profile_and_contract(v1, tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "ros2-contract.md").write_text("# ROS 2 contract\n\n**Version 2.2.** The topics.\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(git + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "."], check=True)
    subprocess.run(git + ["commit", "-qm", "c"], check=True)
    head = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()

    data = recording.metadata(v1, "/rover_1", repo, sim=True)
    assert data["git_commit"] == head and data["git_dirty"] == "false"
    assert data["profile"] == "twinrover_v1" and data["profile_file"] == "twinrover_v1.yaml"
    assert len(data["profile_sha256"]) == 64
    assert data["namespace"] == "rover_1" and data["contract"] == "2.2"
    assert data["source"] == "sim" and data["firmware"] == "none"
    assert all(isinstance(v, str) for v in data.values())

    (repo / "docs" / "ros2-contract.md").write_text("changed\n")
    data = recording.metadata(v1, "rover_1", repo, sim=False)
    assert data["git_dirty"] == "true" and data["contract"] == "unknown" and data["source"] == "rover"
    assert data["firmware"] == "unknown"     # until iteration 1 publishes it (PR 134 review, F2)
    assert recording.metadata(v1, "rover_1", repo, sim=False, firmware="1.2.0")["firmware"] == "1.2.0"


def test_metadata_outside_git(v1, tmp_path):
    data = recording.metadata(v1, "rover_1", tmp_path, sim=True)
    assert data["git_commit"] == "unknown" and data["contract"] == "unknown"


def test_the_real_contract_version_is_read():
    assert re.fullmatch(r"\d+\.\d+", recording.contract_version(REPO))


def test_bag_names_sort_by_time():
    at = datetime.datetime(2026, 12, 8, 22, 30, 5)
    assert recording.bag_name("twinrover_v1", at) == "twinrover_v1_2026-12-08T22-30-05"


def test_repo_root_walks_up(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "a" / "b").mkdir(parents=True)
    assert recording.repo_root(tmp_path / "a" / "b") == tmp_path.resolve()
    assert recording.repo_root(REPO / "ros2_ws") == REPO.resolve()


def layout_topics(node):
    """Every topic a panel in the layout reads, from topic keys and message paths."""
    found = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "topics" and isinstance(value, dict):
                found.update(value)
            elif key in ("value", "topicPath") and isinstance(value, str):
                found.add(value.split(".")[0])
            else:
                found |= layout_topics(value)
    elif isinstance(node, list):
        for item in node:
            found |= layout_topics(item)
    return found


def test_the_layout_shows_only_recorded_topics(v1, config):
    # So a recording replays in the layout with no empty panels.
    layout = json.loads(LAYOUT.read_text(encoding="utf-8"))
    shown = layout_topics(layout["configById"])
    assert "/rover_1/scan" in shown and "/rover_1/cmd_vel" in shown
    recorded = set(recording.topics(config, v1["namespace"]))
    assert shown <= recorded, f"layout panels read unrecorded topics {sorted(shown - recorded)}"


def test_the_layout_places_every_panel(v1):
    layout = json.loads(LAYOUT.read_text(encoding="utf-8"))

    def leaves(node):
        return [node] if isinstance(node, str) else leaves(node["first"]) + leaves(node["second"])
    assert sorted(leaves(layout["layout"])) == sorted(layout["configById"])
    assert layout["configById"]["3D!scene"]["followTf"] == "base_footprint"


def bag_info(counts, custom=None, storage="mcap"):
    return {"rosbag2_bagfile_information": {
        "storage_identifier": storage,
        "topics_with_message_count": [{"topic_metadata": {"name": n}, "message_count": c} for n, c in counts.items()],
        "custom_data": custom if custom is not None else {k: "x" for k in recording.REQUIRED_METADATA},
        "duration": {"nanoseconds": 5_000_000_000}}}


def full_drive():
    return {recording.full_name("rover_1", t): 10 for t in recording.DRIVE_TOPICS}


def test_a_complete_drive_recording_passes():
    assert recording.check_bag(bag_info(full_drive()), "rover_1") == []


def test_a_recording_missing_messages_or_metadata_fails():
    counts = full_drive()
    counts["/rover_1/scan"] = 0
    del counts["/clock"]
    problems = recording.check_bag(bag_info(counts, custom={"git_commit": "abc"}, storage="sqlite3"), "rover_1")
    assert "no messages on /rover_1/scan" in problems
    assert "no messages on /clock" in problems
    assert "custom_data has no profile" in problems
    assert any("sqlite3" in p for p in problems)


def test_the_check_command(tmp_path, capsys):
    import yaml
    assert recording.main(["--check", str(tmp_path), "rover_1"]) == 1
    (tmp_path / "metadata.yaml").write_text(yaml.safe_dump(bag_info(full_drive())))
    assert recording.main(["--check", str(tmp_path), "rover_1"]) == 0
    assert "messages on" in capsys.readouterr().out
