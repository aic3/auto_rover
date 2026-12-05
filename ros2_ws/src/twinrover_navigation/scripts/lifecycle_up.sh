#!/usr/bin/env bash
# Step one lifecycle node to active, retrying until it gets there:
#
#   lifecycle_up.sh /rover_1/slam_toolbox [PID]
#
# The launch files run this each time the process of slam_toolbox or the
# collision monitor starts. slam_toolbox can't bond to a lifecycle manager yet
# (slam_toolbox#921). The collision monitor could, but a Nav2 lifecycle
# manager sends each transition once and waits for the reply, so one lost
# reply leaves the node short of active. Every call here has a 5 s timeout.
# Right after a respawn, the dead process's change_state service can stay in
# the ROS graph until its lease runs out, and a reply can also be lost while
# DDS discovery catches up, so we retry instead of waiting.
# Stops when process PID exits (its replacement gets its own run), or after 120 s.
set -uo pipefail

node="$1"
pid="${2:-}"
deadline=$((SECONDS + 120))
while [ "$SECONDS" -lt "$deadline" ]; do
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
    echo "$node: process $pid exited, so this run stops"
    exit 0
  fi
  state="$(timeout 5 ros2 lifecycle get "$node" 2>/dev/null || true)"
  case "$state" in
    active*) echo "$node is active"; exit 0 ;;
    unconfigured*) timeout 5 ros2 lifecycle set "$node" configure >/dev/null 2>&1 || true ;;
    inactive*) timeout 5 ros2 lifecycle set "$node" activate >/dev/null 2>&1 || true ;;
  esac
  sleep 1
done
echo "$node did not reach active in 120 s (last state: ${state:-no answer})" >&2
exit 1
