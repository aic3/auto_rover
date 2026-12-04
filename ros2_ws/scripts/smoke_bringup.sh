#!/usr/bin/env bash
# Launch bringup for one profile, check its topics under the profile's
# namespace (publishers, subscribers that show each config file loaded, and
# message types), then shut it down. Run from ros2_ws after sourcing
# install/setup.bash:
#
#   scripts/smoke_bringup.sh                          # twinrover_v1
#   scripts/smoke_bringup.sh variants/scout.yaml
#   scripts/smoke_bringup.sh twinrover_v1.yaml --navigation
#
# --navigation also starts slam_toolbox and Nav2 and checks that each node
# configured. With no sim there is no scan or odom TF, so the costmaps never
# finish activating, and this can't check that Nav2 drives.
#
# The namespace comes from the profile. CI runs this against every buildable
# profile, with --navigation for twinrover_v1. It needs no sim or hardware:
# joint_state_publisher stands in for the wheel joints.
set -euo pipefail

profile="${1:-twinrover_v1.yaml}"
navigation=false
[ "${2:-}" = --navigation ] && navigation=true
share="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles"
namespace="$(python3 -m twinrover_description.profile "$share/$profile" --get namespace)"
log="$(mktemp)"

# Launch in its own process group, so stopping it also stops every node it started.
setsid ros2 launch twinrover_bringup bringup.launch.py profile:="$share/$profile" joint_state_publisher:=true navigation:="$navigation" >"$log" 2>&1 &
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
  echo "stopped launch for $profile"
}
trap stop_launch EXIT

# A topic can exist with only subscribers (robot_state_publisher subscribes to
# joint_states), so check the count we expect. A subscriber on wheel/odom,
# cmd_vel/nav or e_stop shows that the EKF or twist_mux loaded its config
# file, and the cmd_vel_mux type shows that twist_mux follows the contract.
# The collision monitor reads cmd_vel_mux and publishes cmd_vel once it's
# configured, also as Twist.
# Each check is "<name>|<what>". For a topic, <what> is publisher, subscriber
# or Twist (the exact message type). For a lifecycle node, it is active: a
# configured but inactive collision monitor has its topics yet drops every
# command. configured accepts inactive too, for the Nav2 nodes that wait on TF.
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
  if [ "$2" = action ]; then
    info="$(timeout 10 ros2 action list 2>/dev/null || true)"
    grep -Fxq "$1" <<<"$info"
    return
  fi
  case "$2" in
    publisher) pattern='Publisher count:[[:space:]]*[1-9]' ;;
    subscriber) pattern='Subscription count:[[:space:]]*[1-9]' ;;
    Twist) pattern='Type: geometry_msgs/msg/Twist$' ;;
    *) echo "unknown check: $2" >&2; return 1 ;;
  esac
  info="$(timeout 10 ros2 topic info "$1" 2>/dev/null || true)"
  grep -Eq "^[[:space:]]*$pattern" <<<"$info"
}

checks=(
  "/$namespace/robot_description|publisher"
  "/$namespace/joint_states|publisher"
  "/$namespace/odometry/filtered|publisher"
  "/$namespace/wheel/odom|subscriber"
  "/$namespace/cmd_vel/nav|subscriber"
  "/$namespace/e_stop|subscriber"
  "/$namespace/cmd_vel_mux|Twist"
  "/$namespace/cmd_vel_mux|subscriber"
  "/$namespace/cmd_vel|publisher"
  "/$namespace/cmd_vel|Twist"
  "/$namespace/collision_monitor|active"
)
if [ "$navigation" = true ]; then
  # controller_server's lifecycle service blocks while its costmap waits on
  # TF, so we check its follow_path action instead. Each server creates its
  # action at configure. behavior_server's publishers alone would satisfy a
  # cmd_vel/nav check, so we don't use one.
  checks+=(
    "/$namespace/slam_toolbox|configured"
    "/$namespace/planner_server|configured"
    "/$namespace/behavior_server|configured"
    "/$namespace/bt_navigator|configured"
    "/$namespace/follow_path|action"
    "/$namespace/compute_path_to_pose|action"
    "/$namespace/navigate_to_pose|action"
  )
fi
# Each pass re-runs only the checks still missing. A check can take up to 10 s
# when a service doesn't answer, so the loop stops at a deadline instead of
# after a count of passes, and the report below always prints.
deadline=$((SECONDS + 90))
missing=("${checks[@]}")
while :; do
  still=()
  for check in "${missing[@]}"; do
    check_ok "${check%%|*}" "${check#*|}" || still+=("$check")
  done
  missing=("${still[@]}")
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "ok  $profile: ${#checks[@]} checks in $SECONDS s"
    exit 0
  fi
  [ "$SECONDS" -lt "$deadline" ] || break
  sleep 1
done

echo "FAIL  $profile:" >&2
for check in "${missing[@]}"; do
  name="${check%%|*}" what="${check#*|}"
  case "$what" in
    active|configured) echo "  $name is not $what" >&2 ;;
    action) echo "  $name is not an action server" >&2 ;;
    *) echo "  $name needs a $what" >&2 ;;
  esac
done
echo "--- topics ---" >&2; timeout 10 ros2 topic list >&2 || true
for check in "${missing[@]}"; do
  name="${check%%|*}"
  if [ "${check#*|}" = active ] || [ "${check#*|}" = configured ]; then
    echo "--- ros2 lifecycle get $name ---" >&2; timeout 10 ros2 lifecycle get "$name" >&2 || true
  else
    echo "--- ros2 topic info $name ---" >&2; timeout 10 ros2 topic info "$name" >&2 || true
  fi
done
echo "--- launch log ---" >&2; cat "$log" >&2
exit 1
