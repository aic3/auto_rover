#!/usr/bin/env bash
# What twinrover.service runs: bringup with the ESP32 on USB. The settings
# come from /etc/twinrover/twinrover.env.
set -eo pipefail   # no -u: ROS's setup files read variables that aren't set
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# The Pi has no clock battery, so its time jumps once chrony hears from the
# network, and a jump makes ROS drop commands and transforms. Wait for it up
# to 20 s, then start anyway, because the rover also has to work with no Wi-Fi.
if command -v chronyc > /dev/null && ! chronyc waitsync 10 0 0 2 > /dev/null; then
  echo "the clock isn't synced yet, starting anyway" >&2
fi
source "/opt/ros/${ROS_DISTRO:-lyrical}/setup.bash"
source "$repo/ros2_ws/install/setup.bash"
# Unquoted on purpose: TWINROVER_ARGS holds several arguments.
# shellcheck disable=SC2086
exec ros2 launch twinrover_bringup bringup.launch.py base:=serial \
  profile:="${TWINROVER_PROFILE:?set it in /etc/twinrover/twinrover.env}" $TWINROVER_ARGS
