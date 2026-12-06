#!/usr/bin/env bash
# Step one lifecycle node to active, retrying until it gets there:
#
#   lifecycle_up.sh /rover_1/slam_toolbox [PID]
#   lifecycle_up.sh /rover_1/bt_navigator PID /rover_1/planner_server
#
# The launch files run this each time the process of a lifecycle node starts:
# slam_toolbox, the collision monitor and the Nav2 servers. slam_toolbox can't
# bond to a lifecycle manager yet (slam_toolbox#921). The others could, but a
# Nav2 lifecycle manager sends each transition once and waits for the reply,
# so one lost reply leaves that node and every node after it short of active.
# Every call here has a 5 s timeout. Right after a respawn, the dead process's
# change_state service can stay in the ROS graph until its lease runs out, and
# a reply can also be lost while DDS discovery catches up, so we retry instead
# of waiting. Stops when process PID exits (its replacement gets its own run),
# or after 120 s (LIFECYCLE_UP_TIMEOUT).
#
# With a third argument, the node is only activated once that node is active.
# bt_navigator needs it: loading its tree needs the planner's is_path_valid
# service, which the planner offers only once it's active, and that waits on
# TF. Time spent waiting doesn't count toward the 120 s, so TF can come as late
# as it likes, for example when the sim starts minutes after bringup.
set -uo pipefail

node="$1"
pid="${2:-}"
after="${3:-}"
limit="${LIFECYCLE_UP_TIMEOUT:-120}"
deadline=$((SECONDS + limit))
waiting=""
while [ "$SECONDS" -lt "$deadline" ]; do
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
    echo "$node: process $pid exited, so this run stops"
    exit 0
  fi
  state="$(timeout 5 ros2 lifecycle get "$node" 2>/dev/null || true)"
  case "$state" in
    active*) echo "$node is active"; exit 0 ;;
    unconfigured*) timeout 5 ros2 lifecycle set "$node" configure >/dev/null 2>&1 || true ;;
    inactive*)
      after_state=""
      [ -z "$after" ] || after_state="$(timeout 5 ros2 lifecycle get "$after" 2>/dev/null || true)"
      if [ -n "$after" ] && [ "${after_state%% *}" != active ]; then
        [ -n "$waiting" ] || echo "$node: waiting for $after to be active"
        waiting=1
        # Each pass starts ros2 CLI processes, and the wait has no limit, so
        # poll slower. The deadline moves after the sleep, so it never lapses
        # while we wait.
        sleep 4
        deadline=$((SECONDS + limit))
        continue
      else
        # The limit counts from when the node it waits for turned active.
        [ -z "$waiting" ] || { waiting=""; deadline=$((SECONDS + limit)); }
        timeout 5 ros2 lifecycle set "$node" activate >/dev/null 2>&1 || true
      fi ;;
  esac
  sleep 1
done
# A transition sent on the last pass can finish after the deadline. SECONDS
# counts whole seconds, so a short limit can lapse during that pass's sleep.
# Read the state once more so that transition still counts.
state="$(timeout 5 ros2 lifecycle get "$node" 2>/dev/null || true)"
case "$state" in active*) echo "$node is active"; exit 0 ;; esac
echo "$node did not reach active in $limit s (last state: ${state:-no answer})" >&2
exit 1
