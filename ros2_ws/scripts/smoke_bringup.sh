#!/usr/bin/env bash
# Launch bringup for one profile, check that its topics come up under the
# profile's namespace and that each has a publisher, then shut it down. Run
# from ros2_ws after sourcing install/setup.bash:
#
#   scripts/smoke_bringup.sh                          # twinrover_v1
#   scripts/smoke_bringup.sh variants/scout.yaml
#
# The namespace comes from the profile. CI runs this against every buildable
# profile. It needs no sim or hardware: joint_state_publisher stands in for
# the wheel joints.
set -euo pipefail

profile="${1:-twinrover_v1.yaml}"
share="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles"
namespace="$(python3 -m twinrover_description.profile "$share/$profile" --get namespace)"
log="$(mktemp)"

# Launch in its own process group, so stopping it also stops every node it started.
setsid ros2 launch twinrover_bringup bringup.launch.py profile:="$share/$profile" joint_state_publisher:=true >"$log" 2>&1 &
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
# joint_states), so check that each one has a publisher.
# Capture the output first: with pipefail, `ros2 topic info | grep -q` fails
# whenever grep exits early and ros2 gets SIGPIPE.
has_publisher() {
  local info
  info="$(timeout 10 ros2 topic info "$1" 2>/dev/null || true)"
  grep -Eq '^[[:space:]]*Publisher count:[[:space:]]*[1-9]' <<<"$info"
}

expected=("/$namespace/robot_description" "/$namespace/joint_states" "/$namespace/cmd_vel_mux" "/$namespace/odometry/filtered")
for _ in $(seq 1 30); do
  missing=()
  for topic in "${expected[@]}"; do
    has_publisher "$topic" || missing+=("$topic")
  done
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "ok  $profile: ${expected[*]}"
    exit 0
  fi
  sleep 1
done

echo "FAIL  $profile: no publisher on ${missing[*]}" >&2
echo "--- topics ---" >&2; timeout 10 ros2 topic list >&2 || true
for topic in "${missing[@]}"; do
  echo "--- ros2 topic info $topic ---" >&2; timeout 10 ros2 topic info "$topic" >&2 || true
done
echo "--- launch log ---" >&2; cat "$log" >&2
exit 1
