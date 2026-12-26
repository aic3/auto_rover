"""Checks the Pi's setup files in deploy/pi without a Pi: installs them under a
temporary folder with setup.sh's DESTDIR and looks at what came out."""

import os
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PI = ROOT / "deploy" / "pi"


def setup(dest, **env):
    subprocess.run([str(PI / "setup.sh")], check=True, capture_output=True, text=True,
                   env={**os.environ, "DESTDIR": str(dest), "SUDO_USER": "pilot", **env})


@pytest.fixture
def installed(tmp_path):
    setup(tmp_path)
    return tmp_path


@pytest.mark.parametrize("script", sorted(PI.glob("*.sh")), ids=lambda p: p.name)
def test_the_scripts_parse_and_can_run(script):
    subprocess.run(["bash", "-n", str(script)], check=True)
    assert os.access(script, os.X_OK)


def test_the_service_runs_start_sh_as_the_user_who_ran_setup(installed):
    text = (installed / "etc/systemd/system/twinrover.service").read_text()
    assert "@" not in re.sub(r"^#.*$", "", text, flags=re.M)
    assert re.search(r"^User=pilot$", text, flags=re.M)
    start = pathlib.Path(re.search(r"^ExecStart=(.*)$", text, flags=re.M).group(1))
    assert start == PI / "start.sh" and start.exists()
    env = re.search(r"^EnvironmentFile=(.*)$", text, flags=re.M).group(1)
    assert (installed / env.lstrip("/")).exists()


def test_running_setup_again_keeps_the_settings(installed):
    env = installed / "etc/twinrover/twinrover.env"
    env.write_text("TWINROVER_PROFILE=twinrover_v1.yaml\n")
    setup(installed, BASE_STATION="192.0.2.1")
    setup(installed, BASE_STATION="192.0.2.1")
    assert env.read_text() == "TWINROVER_PROFILE=twinrover_v1.yaml\n"
    chrony = (installed / "etc/chrony/sources.d/twinrover.sources").read_text()
    assert chrony == "server 192.0.2.1 iburst prefer\n"
    # Without this, Ubuntu's NTS servers keep chrony from trusting the base station (PR 176 review, F2).
    conf = (installed / "etc/chrony/conf.d/twinrover.conf").read_text()
    assert re.search(r"^authselectmode ignore$", conf, flags=re.M)


def test_only_a_base_station_changes_which_time_sources_count(installed):
    assert not (installed / "etc/chrony").exists()


def test_the_rover_waits_for_the_clock_once_and_starts_without_it(installed):
    units = installed / "etc/systemd/system"
    clock = (units / "twinrover-clock.service").read_text()
    assert re.search(r"^ExecStart=-/usr/bin/chronyc waitsync 10 0\.1 0 2$", clock, flags=re.M)
    assert "\nRemainAfterExit=yes\n" in clock
    service = (units / "twinrover.service").read_text()
    assert "\nWants=twinrover-clock.service\n" in service and re.search(r"^After=.*twinrover-clock\.service", service, flags=re.M)


def test_the_shutdown_folder_belongs_to_the_rovers_user_and_old_logs_go(installed):
    lines = (installed / "etc/tmpfiles.d/twinrover.conf").read_text().splitlines()
    rules = [line.split() for line in lines if not line.startswith("#")]
    assert rules == [["d", "/run/twinrover", "0755", "pilot", "-", "-"], ["e", "/var/log/twinrover", "-", "-", "-", "3d"]]
    service = (installed / "etc/systemd/system/twinrover.service").read_text()
    assert "\nLogsDirectory=twinrover\n" in service and "\nEnvironment=ROS_LOG_DIR=/var/log/twinrover\n" in service
    # systemd would delete /run/twinrover on every stop.
    assert "RuntimeDirectory" not in service


def test_an_empty_battery_does_not_wait_for_apt(installed):
    text = (installed / "etc/systemd/system/twinrover-poweroff.service").read_text()
    assert "\nExecStart=/usr/bin/systemctl poweroff --check-inhibitors=no\n" in text


@pytest.mark.parametrize("name", ["my rover", "a&b", "50%"])
def test_setup_refuses_a_path_systemd_would_misread(tmp_path, name):
    copy = tmp_path / name / "deploy" / "pi"
    shutil.copytree(PI, copy)
    out = subprocess.run([str(copy / "setup.sh")], capture_output=True, text=True,
                         env={**os.environ, "DESTDIR": str(tmp_path / "out"), "SUDO_USER": "pilot"})
    assert out.returncode == 1 and "move the repo" in out.stderr
    assert not (tmp_path / "out").exists()


def test_the_default_profile_exists():
    name = re.search(r"^TWINROVER_PROFILE=(.*)$", (PI / "twinrover.env").read_text(), flags=re.M).group(1)
    assert (ROOT / "ros2_ws/src/twinrover_description/profiles" / name).exists()


@pytest.mark.skipif(shutil.which("systemd-analyze") is None, reason="needs systemd-analyze")
def test_systemd_accepts_the_units(installed):
    units = sorted((installed / "etc/systemd/system").iterdir())
    text = (installed / "etc/systemd/system/twinrover.service")
    # There's no user "pilot" here, and systemd-analyze looks it up.
    text.write_text(text.read_text().replace("User=pilot", "User=root"))
    out = subprocess.run(["systemd-analyze", "verify", *map(str, units)], capture_output=True, text=True)
    ours = [line for line in out.stderr.splitlines() if "twinrover" in line]
    assert not ours, "\n".join(ours)


def test_start_sh_passes_the_settings_to_bringup(tmp_path):
    # A fake ROS: setup files that do nothing, and a ros2 that prints its arguments.
    repo = tmp_path / "repo"
    (repo / "deploy/pi").mkdir(parents=True)
    (repo / "ros2_ws/install").mkdir(parents=True)
    (repo / "ros2_ws/install/setup.bash").touch()
    ros = tmp_path / "setup.bash"
    ros.write_text(f'PATH="{tmp_path}:$PATH"\n')
    text = (PI / "start.sh").read_text()
    assert text.count('"/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"') == 1
    script = repo / "deploy/pi/start.sh"
    script.write_text(text.replace('"/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"', f'"{ros}"'))
    (tmp_path / "ros2").write_text('#!/bin/sh\necho "$@"\n')
    (tmp_path / "ros2").chmod(0o755)
    run = lambda **env: subprocess.run(["bash", str(script)], capture_output=True, text=True,  # noqa: E731
                                       env={"PATH": os.environ["PATH"], **env})
    out = run(TWINROVER_PROFILE="variants/scout.yaml", TWINROVER_ARGS="navigation:=true record:=true")
    assert out.stdout.split() == ["launch", "twinrover_bringup", "bringup.launch.py", "base:=serial",
                                  "profile:=variants/scout.yaml", "navigation:=true", "record:=true"]
    assert run().returncode != 0   # no profile
