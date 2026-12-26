#!/usr/bin/env bash
# What twinrover.service runs: bringup with the ESP32 on USB. The settings
# come from /etc/twinrover/twinrover.env.
set -eo pipefail   # no -u: ROS's setup files read variables that aren't set
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "$repo/ros2_ws/install/setup.bash"
# Unquoted on purpose: TWINROVER_ARGS holds several arguments.
# shellcheck disable=SC2086
exec ros2 launch twinrover_bringup bringup.launch.py base:=serial \
  profile:="${TWINROVER_PROFILE:?set it in /etc/twinrover/twinrover.env}" $TWINROVER_ARGS
