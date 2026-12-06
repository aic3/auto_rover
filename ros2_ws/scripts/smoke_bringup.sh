#!/usr/bin/env bash
# Launch bringup for one profile, check its topics under the profile's
# namespace (publishers, subscribers that show each config file loaded, and
# message types), then shut it down. Run from ros2_ws after sourcing
# install/setup.bash:
#
#   scripts/smoke_bringup.sh                          # twinrover_v1
#   scripts/smoke_bringup.sh variants/scout.yaml
#   scripts/smoke_bringup.sh variants/scout.yaml --navigation --sim-time
#
# --navigation also starts slam_toolbox and Nav2 and checks that each node
# configured. With no sim there is no scan or odom TF, so the costmaps never
# finish activating, and this can't check that Nav2 drives.
#
# --sim-time launches with use_sim_time:=true and publishes the wall clock on
# /clock the way the sim would. It checks that /clock has a publisher and a
# subscriber, and that a node from each launch file has use_sim_time set.
#
# The namespace comes from the profile. CI runs this against every buildable
# profile, with --navigation for twinrover_v1 and --navigation --sim-time for
# variants/scout.yaml. It needs no sim or hardware: joint_state_publisher
# stands in for the wheel joints.
set -euo pipefail

profile="${1:-twinrover_v1.yaml}"
case "$profile" in
  -*) echo "the profile comes first, before any option: $profile" >&2; exit 2 ;;
esac
navigation=false
sim_time=false
for option in "${@:2}"; do
  case "$option" in
    --navigation) navigation=true ;;
    --sim-time) sim_time=true ;;
    *) echo "unknown option: $option" >&2; exit 2 ;;
  esac
done
share="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles"
namespace="$(python3 -m twinrover_description.profile "$share/$profile" --get namespace)"
log="$(mktemp)"
clock_log="$(mktemp)"

clock_pid=""
if [ "$sim_time" = true ]; then
  # Stand in for the sim: publish the wall clock on /clock at 100 Hz.
  python3 - <<'PY' >"$clock_log" 2>&1 &
import rclpy
from rosgraph_msgs.msg import Clock
rclpy.init()
node = rclpy.create_node("smoke_clock")
pub = node.create_publisher(Clock, "/clock", 10)
node.create_timer(0.01, lambda: pub.publish(Clock(clock=node.get_clock().now().to_msg())))
rclpy.spin(node)
PY
  clock_pid=$!
fi

# Launch in its own process group, so stopping it also stops every node it started.
# Bash starts a background job with SIGINT ignored, and launch keeps it that way,
# so it would ignore our INT and wait 10 s for TERM, which skips its clean
# shutdown. A subshell can restore SIGINT before it runs launch, and $! is
# still the launch process, since setsid doesn't fork when it isn't a group
# leader.
( trap - INT
  exec setsid ros2 launch twinrover_bringup bringup.launch.py profile:="$share/$profile" joint_state_publisher:=true \
    navigation:="$navigation" use_sim_time:="$sim_time" >"$log" 2>&1 ) &
launch_pid=$!

stop_launch() {
  # Ask nicely, then firmly, then force it. Never wait more than 10 s at each step.
  echo "stopping launch for $profile"
  for signal in INT TERM KILL; do
    kill -"$signal" -- -"$launch_pid" 2>/dev/null || break
    for _ in $(seq 1 10); do
      kill -0 "$launch_pid" 2>/dev/null || break 2
      sleep 1
    done
  done
  wait "$launch_pid" 2>/dev/null || true
  [ -z "$clock_pid" ] || kill "$clock_pid" 2>/dev/null || true
  echo "stopped launch for $profile"
}
trap stop_launch EXIT

# A topic can exist with only subscribers (robot_state_publisher subscribes to
# joint_states), so check the count we expect. A subscriber on wheel/odom,
# cmd_vel/nav or e_stop shows that the EKF or twist_mux loaded its config
# file, and the cmd_vel_mux type shows that twist_mux follows the contract.
# The collision monitor reads cmd_vel_mux and publishes cmd_vel once it's
# configured, also as TwistStamped.
# Each check is "<name>|<what>". For a topic, <what> is publisher, subscriber
# or TwistStamped (the exact message type). For a lifecycle node, it is active: a
# configured but inactive collision monitor has its topics yet drops every
# command. configured accepts inactive too, for bt_navigator, which waits on
# the planner and so on TF.
# action checks that an action server exists.
# Capture the output first: with pipefail, `ros2 topic info | grep -q` fails
# whenever grep exits early and ros2 gets SIGPIPE.
check_ok() {
  local info pattern
  if [ "$2" = active ]; then
    info="$(timeout 10 ros2 lifecycle get "$1" 2>/dev/null || true)"
    grep -Eq '^active' <<<"$info"
    return
  fi
  if [ "$2" = configured ]; then
    info="$(timeout 10 ros2 lifecycle get "$1" 2>/dev/null || true)"
    grep -Eq '^(inactive|activating|active)' <<<"$info"
    return
  fi
  if [ "$2" = sim_time ]; then
    info="$(timeout 10 ros2 param get "$1" use_sim_time 2>/dev/null || true)"
    grep -Eq 'value is: True' <<<"$info"
    return
  fi
  if [ "$2" = action ]; then
    info="$(timeout 10 ros2 action list 2>/dev/null || true)"
    grep -Fxq "$1" <<<"$info"
    return
  fi
  case "$2" in
    publisher) pattern='Publisher count:[[:space:]]*[1-9]' ;;
    subscriber) pattern='Subscription count:[[:space:]]*[1-9]' ;;
    TwistStamped) pattern='Type: geometry_msgs/msg/TwistStamped$' ;;
    *) echo "unknown check: $2" >&2; return 1 ;;
  esac
  info="$(timeout 10 ros2 topic info "$1" 2>/dev/null || true)"
  grep -Eq "^[[:space:]]*$pattern" <<<"$info"
}

checks=(
  "/$namespace/robot_description|publisher"
  "/$namespace/joint_states|publisher"
  "/$namespace/odometry/filtered|publisher"
  "/$namespace/tf|publisher"
  "/$namespace/tf_static|publisher"
  "/$namespace/wheel/odom|subscriber"
  "/$namespace/cmd_vel/nav|subscriber"
  "/$namespace/cmd_vel/nav|TwistStamped"
  "/$namespace/e_stop|subscriber"
  "/$namespace/cmd_vel_mux|TwistStamped"
  "/$namespace/cmd_vel_mux|subscriber"
  "/$namespace/cmd_vel|publisher"
  "/$namespace/cmd_vel|TwistStamped"
  "/$namespace/ekf_filter_node|active"
  "/$namespace/collision_monitor|active"
)
if [ "$navigation" = true ]; then
  # The controller and planner servers' lifecycle services block while their
  # costmaps wait on TF, so we check their follow_path and compute_path_to_pose
  # actions instead. Each server creates its action at configure.
  # behavior_server's publishers alone would satisfy a cmd_vel/nav check, so we
  # don't use one. behavior_server and slam_toolbox need no TF, so they reach
  # active, and slam_toolbox only then publishes the per-rover map. bt_navigator
  # can't: loading its tree needs the planner's is_path_valid service, which the
  # planner only offers once active, so lifecycle_up.sh holds its activate until
  # the planner is active, and with no TF it stays inactive.
  slam_checks=(
    "/$namespace/slam_toolbox|active"
    "/$namespace/map|publisher"
  )
  checks+=(
    "${slam_checks[@]}"
    "/$namespace/behavior_server|active"
    "/$namespace/bt_navigator|configured"
    "/$namespace/follow_path|action"
    "/$namespace/compute_path_to_pose|action"
    "/$namespace/navigate_to_pose|action"
  )
fi
if [ "$sim_time" = true ]; then
  # The stand-in clock publishes and the nodes subscribe. Then one node from
  # each launch file. global_costmap is created by the planner, which passes
  # its own use_sim_time on, so it checks that path too.
  checks+=(
    "/clock|publisher"
    "/clock|subscriber"
    "/$namespace/robot_state_publisher|sim_time"
    "/$namespace/ekf_filter_node|sim_time"
    "/$namespace/collision_monitor|sim_time"
  )
  [ "$navigation" = false ] || checks+=("/$namespace/global_costmap/global_costmap|sim_time")
fi
# Run the given checks until they all pass or 90 s go by, leaving any that
# never passed in `missing`. Each pass re-runs only the checks still missing.
# A check can take up to 10 s when a service doesn't answer, so the loop stops
# at a deadline instead of after a count of passes.
wait_for() {
  local deadline=$((SECONDS + 90)) check still
  missing=("$@")
  while :; do
    still=()
    for check in "${missing[@]}"; do
      check_ok "${check%%|*}" "${check#*|}" || still+=("$check")
    done
    missing=("${still[@]}")
    [ "${#missing[@]}" -eq 0 ] && return 0
    [ "$SECONDS" -lt "$deadline" ] || return 1
    sleep 1
  done
}

report() {
  echo "FAIL  $profile:" >&2
  for check in "${missing[@]}"; do
    name="${check%%|*}" what="${check#*|}"
    case "$what" in
      active|configured) echo "  $name is not $what" >&2 ;;
      action) echo "  $name is not an action server" >&2 ;;
      sim_time) echo "  $name doesn't have use_sim_time set" >&2 ;;
      *) echo "  $name needs a $what" >&2 ;;
    esac
  done
  echo "--- topics ---" >&2; timeout 10 ros2 topic list >&2 || true
  case " ${missing[*]} " in
    *"|action "*) echo "--- actions ---" >&2; timeout 10 ros2 action list >&2 || true ;;
  esac
  for check in "${missing[@]}"; do
    name="${check%%|*}"
    if [ "${check#*|}" = active ] || [ "${check#*|}" = configured ]; then
      echo "--- ros2 lifecycle get $name ---" >&2; timeout 10 ros2 lifecycle get "$name" >&2 || true
    elif [ "${check#*|}" = sim_time ]; then
      echo "--- ros2 param get $name use_sim_time ---" >&2; timeout 10 ros2 param get "$name" use_sim_time >&2 || true
    elif [ "${check#*|}" = action ]; then
      # An action isn't a topic, so `ros2 topic info` would only say it's unknown.
      echo "--- ros2 action info $name ---" >&2; timeout 10 ros2 action info "$name" >&2 || true
    else
      echo "--- ros2 topic info $name ---" >&2; timeout 10 ros2 topic info "$name" >&2 || true
    fi
  done
  echo "--- launch log ---" >&2; cat "$log" >&2
  [ "$sim_time" = false ] || { echo "--- stand-in clock log ---" >&2; cat "$clock_log" >&2; }
  exit 1
}

wait_for "${checks[@]}" || report
echo "ok  $profile: ${#checks[@]} checks in $SECONDS s"

# bt_navigator passes as configured whether it's waiting for the planner or
# failing to load its tree, so the launch log says which. lifecycle_up.sh
# should hold its activate until the planner is active, which with no TF is
# never, and so it should never try to load the tree.
if [ "$navigation" = true ]; then
  waiting_line="/$namespace/bt_navigator: waiting for /$namespace/planner_server to be active"
  for _ in $(seq 10); do grep -Fq "$waiting_line" "$log" && break; sleep 1; done
  if ! grep -Fq "$waiting_line" "$log" || grep -q "Error loading BT" "$log"; then
    echo "FAIL  $profile: bt_navigator should wait for the planner, with no 'Error loading BT'" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
  echo "ok  $profile: bt_navigator waits for the planner"
fi

# Each rover's TF stays on /<namespace>/tf and /<namespace>/tf_static (ADR
# 0006). A node without the remaps would use /tf, and a node in a nested
# namespace, such as a costmap, would use /<namespace>/<node>/tf. This runs
# once, after every node above is up, because a missing topic would pass at
# once and wait_for would never look again. The list must hold our own tf, so
# a list call that times out can't pass.
topics="$(timeout 10 ros2 topic list 2>/dev/null || true)"
# Another rover's /<its namespace>/tf is fine, so only the global topics and
# topics nested under our own namespace count as stray.
stray="$(grep -E "^/tf(_static)?\$|^/$namespace/.+/tf(_static)?\$" <<<"$topics" || true)"
if ! grep -Fxq "/$namespace/tf" <<<"$topics"; then
  echo "FAIL  $profile: /$namespace/tf isn't in the topic list" >&2
  echo "--- topics ---" >&2; echo "$topics" >&2
  exit 1
fi
if [ -n "$stray" ]; then
  echo "FAIL  $profile: global or nested TF topics, so a node is missing the TF remaps (ADR 0006):" >&2
  for topic in $stray; do
    echo "--- ros2 topic info -v $topic ---" >&2; timeout 10 ros2 topic info -v "$topic" >&2 || true
  done
  echo "--- topics ---" >&2; echo "$topics" >&2
  exit 1
fi
echo "ok  $profile: TF only on /$namespace/tf and /$namespace/tf_static"

# A command's header must reach cmd_vel unchanged (ADR 0007): twist_mux and
# the collision monitor pass it through, and the base checks the stamp's age.
# With no scan, the collision monitor sends a stop, but it still copies the
# header. The stamp is fixed so the check doesn't depend on either clock.
echo_log="$(mktemp)"
timeout 30 ros2 topic echo --once "/$namespace/cmd_vel" --field header >"$echo_log" 2>&1 &
echo_pid=$!
sleep 3
timeout 20 ros2 topic pub --times 30 --rate 10 "/$namespace/cmd_vel/teleop" geometry_msgs/msg/TwistStamped \
  "{header: {stamp: {sec: 4242, nanosec: 7}, frame_id: base_footprint}}" >/dev/null 2>&1 || true
wait "$echo_pid" || true
if ! grep -Eq '^[[:space:]]*sec: 4242$' "$echo_log" || ! grep -Eq '^frame_id: base_footprint$' "$echo_log"; then
  echo "FAIL  $profile: a stamped command on cmd_vel/teleop didn't reach cmd_vel with its header" >&2
  echo "--- ros2 topic echo cmd_vel --field header ---" >&2; cat "$echo_log" >&2
  echo "--- launch log ---" >&2; cat "$log" >&2
  exit 1
fi
echo "ok  $profile: a command's header reaches cmd_vel unchanged"

# lifecycle_up.sh brings the collision monitor back after a crash. Kill it
# once and check that it's active again.
killed=$SECONDS
if ! pkill -KILL -f "__node:=collision_monitor"; then
  missing=("/$namespace/collision_monitor|active")
  echo "no collision_monitor process to kill" >&2
  report
fi
sleep 3
wait_for "/$namespace/collision_monitor|active" || report
echo "ok  $profile: the collision monitor came back $((SECONDS - killed)) s after a crash"
if [ "$navigation" = true ]; then
  # slam_toolbox can't bond to a lifecycle manager yet, so lifecycle_up.sh
  # brings it back after a crash. Kill it once and check that it does.
  killed=$SECONDS
  if ! pkill -KILL -f async_slam_toolbox_node; then
    missing=("/$namespace/slam_toolbox|active")
    echo "no async_slam_toolbox_node process to kill" >&2
    report
  fi
  sleep 3
  wait_for "${slam_checks[@]}" || report
  echo "ok  $profile: slam_toolbox came back $((SECONDS - killed)) s after a crash"
  # No lifecycle manager runs the Nav2 servers either. Kill behavior_server,
  # which needs no TF to activate, and check that lifecycle_up.sh brings it
  # back to active.
  killed=$SECONDS
  if ! pkill -KILL -f "__node:=behavior_server"; then
    missing=("/$namespace/behavior_server|active")
    echo "no behavior_server process to kill" >&2
    report
  fi
  sleep 3
  wait_for "/$namespace/behavior_server|active" || report
  echo "ok  $profile: behavior_server came back $((SECONDS - killed)) s after a crash"
fi
