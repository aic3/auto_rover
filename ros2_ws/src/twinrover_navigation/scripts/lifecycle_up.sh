#!/usr/bin/env bash
# Step one lifecycle node to active, retrying until it gets there:
#
#   lifecycle_up.sh /rover_1/slam_toolbox [PID]
#   lifecycle_up.sh /rover_1/bt_navigator PID /rover_1/planner_server /rover_1/controller_server ...
#
# The launch files run this each time the process of a lifecycle node starts:
# the EKF, slam_toolbox, the collision monitor and the Nav2 servers. The EKF
# has no bond for a lifecycle manager, and slam_toolbox can't bond to one yet
# (slam_toolbox#921). The others could, but a
# Nav2 lifecycle manager sends each transition once and waits for the reply,
# so one lost reply leaves that node and every node after it short of active.
# Every call here has a 5 s timeout, then a KILL 2 s later: rclpy catches
# SIGTERM and only shuts its own context down, so a CLI blocked elsewhere
# outlives a plain TERM. Right after a respawn, the dead process's
# change_state service can stay in the ROS graph until its lease runs out, and
# a reply can also be lost while DDS discovery catches up, so we retry instead
# of waiting. Stops when process PID exits (its replacement gets its own run),
# or after 120 s (LIFECYCLE_UP_TIMEOUT). Passes are 1 s apart
# (LIFECYCLE_UP_POLL_S), and 4 times that while it waits for another node.
#
# With more arguments, the node is only activated once each of those nodes is
# active. bt_navigator needs it: loading its tree needs the planner's
# is_path_valid service, which the planner offers only once it's active, and
# that waits on TF. And a goal sent as soon as bt_navigator is active needs
# the controller and behavior servers active too, or its follow_path goal is
# rejected (issue 131). Time spent waiting doesn't count toward the 120 s, so
# TF can come as late as it likes, for example when the sim starts minutes
# after bringup.
#
# Each call looks the node up in the ros2 daemon's cached copy of the ROS
# graph. If that copy misses the node, the call answers "Node not found" until
# the daemon catches up. We think that's what happened in CI run 47622374684:
# bt_navigator was never configured in 90 s while its process ran and its
# topics were listed. So on "Node not found" we repeat the call with
# --no-daemon, which looks for the node itself. We don't use --no-daemon every
# time: each such call spins up its own discovery, and in CI that made the
# smoke test's bringup step take 310 s instead of about 200 s. ros2cli says
# "Node not found" before it calls any service, so a repeated `set` can't send
# a transition twice.
set -uo pipefail

errors="$(mktemp)"
trap 'rm -f "$errors"' EXIT
out=""
last_error=""
direct_note=""

# Run `ros2 lifecycle "$@"` and leave its output in $out. Not in a subshell,
# so the notes below are only printed once.
lifecycle() {
  local rc error failed
  out="$(timeout -k 2 5 ros2 lifecycle "$@" 2>"$errors")"
  rc=$?
  if grep -q "Node not found" "$errors"; then
    out="$(timeout -k 2 5 ros2 lifecycle "$@" --no-daemon 2>"$errors")"
    rc=$?
    if [ "$rc" -eq 0 ] && [ -z "$direct_note" ]; then
      echo "$node: the ros2 daemon didn't list $2, but a direct lookup found it"
      direct_note=1
    fi
  fi
  # Say why a call failed, once each time the call or its reason changes.
  # A `set` still exits 0 when the node refuses ("Transitioning failed") or
  # the service call raises ("Exception while calling service"), with that on
  # stderr. We report it here, and the next `get` shows the state it left.
  error="$(head -n 1 "$errors")"
  failed="$rc"
  # timeout exits 124, or 137 when it needed the KILL.
  [ "$rc" -ne 124 ] && [ "$rc" -ne 137 ] || error="no answer in 5 s"
  if [ "$1" = set ] && [ "$rc" -eq 0 ] &&
      grep -q -e "Transitioning failed" -e "Exception while calling service" "$errors"; then
    error="$(grep -m 1 -e "Transitioning failed" -e "Exception while calling service" "$errors")"
    failed=1
  fi
  if [ "$failed" -ne 0 ] && [ "$1 $2 ${3:-}: $error" != "$last_error" ]; then
    echo "$node: ros2 lifecycle $1 $2 ${3:+$3 }failed: ${error:-exit code $rc}"
  fi
  [ "$failed" -eq 0 ] || last_error="$1 $2 ${3:-}: $error"
  return "$rc"
}

node="$1"
pid="${2:-}"
after=("${@:3}")
limit="${LIFECYCLE_UP_TIMEOUT:-120}"
poll="${LIFECYCLE_UP_POLL_S:-1}"
# Anything but a plain number would make every sleep fail, so the loop would
# run with no pause at all.
case "$poll" in ""|*[!0-9.]*|*.*.*|.) echo "$node: LIFECYCLE_UP_POLL_S=$poll isn't a number of seconds, so passes are 1 s apart"; poll=1 ;; esac
slow_poll="$(awk -v p="$poll" 'BEGIN { print 4 * p }')"
deadline=$((SECONDS + limit))
waiting=""
seen=""
while [ "$SECONDS" -lt "$deadline" ]; do
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
    echo "$node: process $pid exited, so this run stops"
    exit 0
  fi
  lifecycle get "$node"
  state="$out"
  # Say each new state once, so a log that stops shows how far the node got.
  if [ -n "$state" ] && [ "${state%% *}" != "${seen%% *}" ]; then
    case "$state" in active*) ;; *) echo "$node is ${state%% *}" ;; esac
    seen="$state"
  fi
  case "$state" in
    active*) echo "$node is active"; exit 0 ;;
    unconfigured*) lifecycle set "$node" configure ;;
    inactive*)
      # The first node it waits for that isn't active yet, if any.
      pending=""
      for other in "${after[@]}"; do
        lifecycle get "$other"
        [ "${out%% *}" = active ] || { pending="$other"; break; }
      done
      if [ -n "$pending" ]; then
        [ "$waiting" = "$pending" ] || echo "$node: waiting for $pending to be active"
        waiting="$pending"
        # Each pass starts ros2 CLI processes, and the wait has no limit, so
        # poll slower. The deadline moves after the sleep, so it never lapses
        # while we wait.
        sleep "$slow_poll"
        deadline=$((SECONDS + limit))
        continue
      else
        # The limit counts from when the node it waits for turned active.
        [ -z "$waiting" ] || { waiting=""; deadline=$((SECONDS + limit)); }
        lifecycle set "$node" activate
      fi ;;
  esac
  sleep "$poll"
done
# A transition sent on the last pass can finish after the deadline. SECONDS
# counts whole seconds, so a short limit can lapse during that pass's sleep.
# Read the state once more so that transition still counts.
lifecycle get "$node"
state="$out"
case "$state" in active*) echo "$node is active"; exit 0 ;; esac
echo "$node did not reach active in $limit s (last state: ${state:-no answer})" >&2
exit 1
