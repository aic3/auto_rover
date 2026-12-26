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
# --base launches with base:=udp instead of joint_state_publisher, with a
# fake ESP32 (twinrover_base.fake_esp32) sending frames to UDP port 8888. It
# checks that base_bridge publishes joint_states, wheel/odom, battery,
# imu/data, bumper, e_stop, firmware and diagnostics from them, that tilt_guard clears tilt_lock on
# the fake's level IMU, that commands with an old stamp are dropped and fresh
# ones reach the fake ESP32 as WHEEL_CMD frames, and that bringup refuses
# base:=udp with joint_state_publisher:=true.
#
# The namespace comes from the profile. CI runs this against every buildable
# profile, with --navigation for twinrover_v1, --navigation --sim-time for
# variants/scout.yaml, and --base for variants/chassis.yaml. It needs no sim
# or hardware: joint_state_publisher or the fake ESP32 stands in for the
# wheel joints.
set -euo pipefail
# check_ok, wait_for and report live in smoke_lib.sh, so tools/test_smoke_lib.py
# can test them against a fake ros2.
# shellcheck source=smoke_lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/smoke_lib.sh"
need_fastdds_profile

profile="${1:-twinrover_v1.yaml}"
case "$profile" in
  -*) echo "the profile comes first, before any option: $profile" >&2; exit 2 ;;
esac
navigation=false
sim_time=false
base=false
for option in "${@:2}"; do
  case "$option" in
    --navigation) navigation=true ;;
    --sim-time) sim_time=true ;;
    --base) base=true ;;
    *) echo "unknown option: $option" >&2; exit 2 ;;
  esac
done
share="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles"
namespace="$(python3 -m twinrover_description.profile "$share/$profile" --get namespace)"
log="$(mktemp)"
clock_log="$(mktemp)"

fake_pid=""
fake_log="$(mktemp)"
if [ "$base" = true ]; then
  # Stand in for the ESP32 on UDP port 8888, in its own session like the clock.
  ( trap - INT
    exec setsid python3 -m twinrover_base.fake_esp32 --port 8888 --seconds 900 >"$fake_log" 2>&1 ) &
  fake_pid=$!
  base_args=(base:=udp joint_state_publisher:=false)
else
  base_args=(joint_state_publisher:=true)
fi

clock_pid=""
if [ "$sim_time" = true ]; then
  # Stand in for the sim: publish the wall clock on /clock at 100 Hz. It's an
  # rclpy node, so it could hang while it shuts down too. Start it in its own
  # session, with SIGINT restored as for launch below, so stop_session can stop it.
  ( trap - INT
    exec setsid python3 - <<'PY' >"$clock_log" 2>&1 ) &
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

# Launch in its own session, so stopping it also stops every node it started.
# Bash starts a background job with SIGINT ignored, and launch keeps it that way,
# so it would ignore our INT and wait 10 s for TERM, which skips its clean
# shutdown. A subshell can restore SIGINT before it runs launch, and $! is
# still the launch process, since setsid doesn't fork when it isn't a group
# leader.
# smoke_zenoh.sh sets TWINROVER_LAUNCH_ZENOH_CONFIG_OVERRIDE, so the launched
# nodes use another Zenoh router than the checks below.
launch_env=()
[ -z "${TWINROVER_LAUNCH_ZENOH_CONFIG_OVERRIDE:-}" ] || launch_env=(env "ZENOH_CONFIG_OVERRIDE=$TWINROVER_LAUNCH_ZENOH_CONFIG_OVERRIDE")
( trap - INT
  exec setsid "${launch_env[@]}" ros2 launch twinrover_bringup bringup.launch.py profile:="$share/$profile" "${base_args[@]}" \
    navigation:="$navigation" use_sim_time:="$sim_time" >"$log" 2>&1 ) &
launch_pid=$!

stop_launch() {
  # Never more than 10 s at each of INT, TERM and KILL. See stop_session.
  echo "stopping launch for $profile"
  stop_session "$launch_pid" || echo "::warning::$profile: processes from its launch outlived a KILL"
  wait "$launch_pid" 2>/dev/null || true
  if [ -n "$clock_pid" ]; then
    stop_session "$clock_pid" || echo "::warning::$profile: the stand-in clock outlived a KILL"
    wait "$clock_pid" 2>/dev/null || true
  fi
  if [ -n "$fake_pid" ]; then
    stop_session "$fake_pid" || echo "::warning::$profile: the fake ESP32 outlived a KILL"
    wait "$fake_pid" 2>/dev/null || true
  fi
  echo "stopped launch for $profile"
  crash_report
}
trap stop_launch EXIT

# A topic can exist with only subscribers (robot_state_publisher subscribes to
# joint_states), so check the count we expect. A subscriber on wheel/odom,
# cmd_vel/nav or e_stop shows that the EKF or twist_mux loaded its config
# file, and the cmd_vel_mux type shows that twist_mux follows the contract.
# The collision monitor reads cmd_vel_mux and publishes cmd_vel once it's
# configured, also as TwistStamped. smoke_lib.sh lists every kind of check.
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
  # The tilt guard publishes tilt_lock and twist_mux's tilt lock reads it.
  # With no IMU running here, the lock is on (off with --base, whose fake IMU
  # is level), which blocks Nav2 but not the teleop command the header check
  # below sends. The value is checked below.
  "/$namespace/tilt_lock|publisher"
  "/$namespace/tilt_lock|subscriber"
  # twist_mux's other locks.
  "/$namespace/bumper|subscriber"
  "/$namespace/battery_lock|subscriber"
)
if [ "$navigation" = true ]; then
  # The controller and planner servers' lifecycle services block while their
  # costmaps wait on TF, so we check their follow_path and compute_path_to_pose
  # actions instead. Each server creates its action at configure.
  # behavior_server's publishers alone would satisfy a cmd_vel/nav check, so we
  # don't use one. behavior_server and slam_toolbox need no TF, so they reach
  # active, and slam_toolbox only then publishes the per-rover map. bt_navigator
  # can't: loading its tree needs the planner's is_path_valid service, which the
  # planner only offers once active, so lifecycle_up holds its activate until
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
    # fleet_member starts with navigation. With no map -> base_footprint it
    # sends no poses, but it creates its publishers and subscription at start.
    "/fleet/poses|publisher"
    "/fleet/poses|subscriber"
    "/$namespace/fleet/peers|publisher"
  )
fi
if [ "$base" = true ]; then
  # base_bridge publishes the wheels and the battery from the fake ESP32's
  # frames, and reads cmd_vel from the collision monitor.
  checks+=(
    "/$namespace/battery|publisher"
    "/$namespace/wheel/odom|publisher"
    "/$namespace/imu/data|publisher"
    "/$namespace/bumper|publisher"
    "/$namespace/e_stop|publisher"
    "/$namespace/firmware|publisher"
    "/$namespace/diagnostics|publisher"
    "/$namespace/battery_lock|publisher"
    "/$namespace/cmd_vel|subscriber"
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
wait_for "${checks[@]}" || report
echo "ok  $profile: ${#checks[@]} checks in $SECONDS s"

# bt_navigator passes as configured whether it's waiting for the planner or
# failing to load its tree, so the launch log says which. lifecycle_up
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
topics="$(timeout -k 2 10 ros2 topic list 2>/dev/null || true)"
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
    echo "--- ros2 topic info -v $topic ---" >&2; timeout -k 2 10 ros2 topic info -v "$topic" >&2 || true
  done
  echo "--- topics ---" >&2; echo "$topics" >&2
  exit 1
fi
echo "ok  $profile: TF only on /$namespace/tf and /$namespace/tf_static"

# With no IMU, the tilt guard must say the lock is on. A publisher alone isn't
# enough: in the PR 135 review, a guard that crashed every time it logged the
# lock passed the publisher check while it respawned. With --base, the fake
# ESP32's IMU is level and still, so the lock must be off.
want_tilt=True
[ "$base" = false ] || want_tilt=False
tilt=""
for _ in $(seq 5); do
  tilt="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/tilt_lock" --field data 2>/dev/null | head -1 || true)"
  grep -qix "$want_tilt" <<<"$tilt" && break
  sleep 1
done
if ! grep -qix "$want_tilt" <<<"$tilt"; then
  echo "FAIL  $profile: tilt_lock should be $want_tilt, got '${tilt}'" >&2
  echo "--- launch log ---" >&2; cat "$log" >&2
  exit 1
fi
grep -q "tilt_guard.*Traceback\|tilt_guard.*Error" "$log" &&
  { echo "FAIL  $profile: tilt_guard crashed" >&2; grep -A20 "tilt_guard" "$log" | head -60 >&2; exit 1; }
echo "ok  $profile: tilt_lock is $want_tilt"

# A command's header must reach cmd_vel unchanged (ADR 0007): twist_mux and
# the collision monitor pass it through, and the base checks the stamp's age.
# With no scan, the collision monitor sends a stop, but it still copies the
# header. The stamp is fixed so the check doesn't depend on either clock.
echo_log="$(mktemp)"
timeout -k 2 30 ros2 topic echo --once "/$namespace/cmd_vel" --field header >"$echo_log" 2>&1 &
echo_pid=$!
sleep 3
timeout -k 2 20 ros2 topic pub --times 30 --rate 10 "/$namespace/cmd_vel/teleop" geometry_msgs/msg/TwistStamped \
  "{header: {stamp: {sec: 4242, nanosec: 7}, frame_id: base_footprint}}" >/dev/null 2>&1 || true
wait "$echo_pid" || true
if ! grep -Eq '^[[:space:]]*sec: 4242$' "$echo_log" || ! grep -Eq '^frame_id: base_footprint$' "$echo_log"; then
  echo "FAIL  $profile: a stamped command on cmd_vel/teleop didn't reach cmd_vel with its header" >&2
  echo "--- ros2 topic echo cmd_vel --field header ---" >&2; cat "$echo_log" >&2
  echo "--- launch log ---" >&2; cat "$log" >&2
  exit 1
fi
echo "ok  $profile: a command's header reaches cmd_vel unchanged"

if [ "$base" = true ]; then
  # The fake ESP32 sends 11.4 V, which is 60 % on the proposed curve, and
  # names no joints or frames, so these values show base_bridge filled them in.
  # Its wheels turn forward at 1 rad/s, 0.05 m/s at the rim.
  percentage="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/battery" --field percentage 2>/dev/null || true)"
  joints="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/joint_states" --field name 2>/dev/null || true)"
  speed="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/wheel/odom" --field twist.twist.linear.x 2>/dev/null || true)"
  imu_frame="$(timeout -k 2 20 ros2 topic echo --once --qos-reliability best_effort "/$namespace/imu/data" --field header.frame_id 2>/dev/null || true)"
  e_stop="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/e_stop" --field data 2>/dev/null || true)"
  # Latched, so a late subscriber still gets the version the fake sent first.
  # Any QoS flag makes echo start from the sensor-data profile, which is best
  # effort, so ask for reliable too or the latched sample never comes.
  firmware="$(timeout -k 2 20 ros2 topic echo --once --qos-durability transient_local --qos-reliability reliable \
    "/$namespace/firmware" --field data 2>/dev/null || true)"
  # The fake's HEALTH frames say its front left wheel stalled.
  drive_status="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/diagnostics" 2>/dev/null || true)"
  near() { python3 -c "import sys; sys.exit(0 if abs(float(sys.argv[1]) - float(sys.argv[2])) < 0.01 else 1)" "$(head -1 <<<"$1")" "$2" 2>/dev/null; }
  if ! near "$percentage" 0.6 || ! grep -q "front_left_wheel_joint" <<<"$joints" || ! near "$speed" 0.05 ||
     ! grep -qx "imu_link" <<<"$(head -1 <<<"$imu_frame")" || ! grep -qix "false" <<<"$(head -1 <<<"$e_stop")" ||
     ! grep -qx "0.0.0 (fake) on fake_esp32" <<<"$(head -1 <<<"$firmware")" ||
     ! grep -q "message: front left stalled" <<<"$drive_status"; then
    echo "FAIL  $profile: base_bridge should publish battery at 0.6, the wheel joints, wheel/odom at 0.05 m/s," \
      "imu/data in imu_link, e_stop false, the fake's firmware and its stalled wheel on diagnostics, got '${percentage}', '${joints}', '${speed}'," \
      "'${imu_frame}', '${e_stop}', '${firmware}' and '${drive_status}'" >&2
    echo "--- fake ESP32 ---" >&2; cat "$fake_log" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
  # The header check's commands carry a fixed old stamp, which base_bridge
  # rightly drops (ADR 0007). Send some with a zero stamp, which means now.
  # With no scan the collision monitor turns them into stops, which still
  # reach the fake ESP32 as WHEEL_CMD frames of 0 and 0.
  timeout -k 2 20 ros2 topic pub --times 20 --rate 10 "/$namespace/cmd_vel/teleop" geometry_msgs/msg/TwistStamped \
    "{header: {frame_id: base_footprint}, twist: {linear: {x: 0.1}}}" >/dev/null 2>&1 || true
  for _ in $(seq 10); do grep -q "^WHEEL_CMD " "$fake_log" && break; sleep 1; done
  if ! grep -q "^WHEEL_CMD " "$fake_log"; then
    echo "FAIL  $profile: no WHEEL_CMD reached the fake ESP32" >&2
    echo "--- fake ESP32 ---" >&2; cat "$fake_log" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
  # The header check's 30 commands, stamped sec: 4242, must have been dropped (PR 150 review, F5).
  if ! grep -Eq "base_bridge.*dropped a cmd_vel [0-9.]+ s old" "$log"; then
    echo "FAIL  $profile: base_bridge should drop the commands stamped 4242 as too old" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
  echo "ok  $profile: base_bridge publishes the fake ESP32's battery, wheels, odometry, IMU, e-stop and firmware," \
    "drops old commands, and sends it $(grep -c '^WHEEL_CMD ' "$fake_log") wheel commands"
  # A second fake ESP32 holds the RC sticks half forward and a quarter to the
  # right. The chassis allows 0.4 m/s and 1 rad/s, so that's 0.2 m/s and
  # -0.25 rad/s, and 4.505 rad/s on the left wheels and 3.495 on the right. It
  # has no lidar, so the collision monitor passes the command on.
  stop_session "$fake_pid" || true
  sleep 2   # base_bridge takes a new sender once the old one has been silent for 1 s
  ( trap - INT
    exec setsid python3 -m twinrover_base.fake_esp32 --port 8888 --seconds 900 --sticks 0.5 -0.25 >"$fake_log" 2>&1 ) &
  fake_pid=$!
  for _ in $(seq 20); do grep -q "left=4.50.* right=3.49" "$fake_log" && break; sleep 1; done
  lock="$(timeout -k 2 20 ros2 topic echo --once "/$namespace/battery_lock" --field data 2>/dev/null || true)"
  if ! grep -q "left=4.50.* right=3.49" "$fake_log" || ! grep -qix "false" <<<"$(head -1 <<<"$lock")"; then
    echo "FAIL  $profile: the RC sticks should reach the wheels as 4.5 and 3.5 rad/s, and battery_lock be false, got '$lock'" >&2
    echo "--- fake ESP32 ---" >&2; tail -20 "$fake_log" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
  echo "ok  $profile: the RC sticks reach the wheels, and the battery lock is off at 11.4 V"
  # Both would publish joint_states, so bringup must refuse the pair before
  # it starts anything.
  refused="$(timeout -k 2 60 ros2 launch twinrover_bringup bringup.launch.py profile:="$share/$profile" base:=udp \
    joint_state_publisher:=true 2>&1 || true)"
  if ! grep -q "leave joint_state_publisher:=false" <<<"$refused"; then
    echo "FAIL  $profile: bringup should refuse base:=udp with joint_state_publisher:=true" >&2
    echo "$refused" >&2
    exit 1
  fi
  echo "ok  $profile: bringup refuses base:=udp with joint_state_publisher:=true"
fi

# lifecycle_up brings the EKF and the collision monitor back after a
# crash. Kill both at once and check that both are active again. Each pattern
# ends at a space or the end of the command line, so a node whose name only
# starts the same, such as a later ekf_filter_node_global, isn't killed.
killed=$SECONDS
for node in ekf_filter_node collision_monitor; do
  if ! pkill -KILL -f "__node:=$node( |\$)"; then
    missing=("/$namespace/$node|active")
    echo "no $node process to kill" >&2
    report
  fi
done
sleep 3
wait_for "/$namespace/ekf_filter_node|active" "/$namespace/collision_monitor|active" || report
echo "ok  $profile: the EKF and the collision monitor came back $((SECONDS - killed)) s after a crash"
# twist_mux and robot_state_publisher have no lifecycle to ask. Their topics
# can stay listed for 20 s after a crash, so look for a new process instead.
for process in lib/twist_mux/twist_mux robot_state_publisher; do
  pattern="$process.*__ns:=/$namespace( |\$)"
  old="$(pgrep -f "$pattern" | sort | tr '\n' ' ')"
  if [ -z "$old" ] || ! pkill -KILL -f "$pattern"; then
    echo "FAIL  $profile: no $process process to kill" >&2
    ps -eo args >&2
    exit 1
  fi
  new=""
  for _ in $(seq 20); do
    sleep 1
    new="$(pgrep -f "$pattern" | sort | tr '\n' ' ')"
    [ -n "$new" ] && [ "$new" != "$old" ] && break
    new=""
  done
  if [ -z "$new" ]; then
    echo "FAIL  $profile: $process didn't start again within 20 s of a crash" >&2
    echo "--- launch log ---" >&2; cat "$log" >&2
    exit 1
  fi
done
wait_for "/$namespace/cmd_vel/nav|subscriber" "/$namespace/cmd_vel_mux|publisher" "/$namespace/robot_description|publisher" || report
echo "ok  $profile: twist_mux and robot_state_publisher came back after a crash"
# In CI gdb has now started the EKF twice, before and after the kill.
if ! gdb_check; then
  echo "--- launch log ---" >&2; cat "$log" >&2
  exit 1
fi

if [ "$navigation" = true ]; then
  # slam_toolbox can't bond to a lifecycle manager yet, so lifecycle_up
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
  # which needs no TF to activate, and check that lifecycle_up brings it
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
