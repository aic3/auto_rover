#!/usr/bin/env bash
# The ROS side of CI's fleet drive: two rovers in one saved map (ADR 0010).
# tools/ci_nav2_courses.sh runs it for `fleet:COURSE`, after route_drive.sh has
# driven COURSE with ROUTE_SAVE_MAP=MAP. Unity plays the Course scene beside
# it with a second rover, through Nav2RouteTest. Run from ros2_ws after
# sourcing install/setup.bash:
#
#   scripts/fleet_drive.sh COURSE MAP OUT_DIR
#
# It starts the endpoint and waits for Unity's /clock, as route_drive.sh does.
# Then it reads where Unity put each rover from their ground_truth/pose, moved
# into the map, whose origin is the course start (fleet_check.py starts), and
# starts bringup with Nav2 for each rover with map:=MAP and that map_pose:=.
# Once both bt_navigators are active, it checks that each rover's pose on
# /fleet/poses is within 0.2 m of its true pose (fleet_check.py agree), drives
# the gate's goals with the first rover while the second stands beside the
# start, and checks the poses again. So the first rover plans around a rover
# its lidar can't see, from the second rover's mark on its costmaps.
#
# The first rover is the gate's profile. FLEET_PROFILE is the second's,
# variants/scout.yaml by default, which must be the profile Unity's
# WorldBuilder fleet clones (TWINROVER_ROUTE_FLEET in Nav2RouteTest). OUT_DIR
# works as for route_drive.sh: the done file, the stop file, the gate runner's
# log in OUT_DIR/COURSE.json, and a launch log per rover.
set -euo pipefail
# shellcheck source=smoke_lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/smoke_lib.sh"
scripts="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage="usage: fleet_drive.sh COURSE MAP OUT_DIR"
course="${1:?$usage}"
map="${2:?$usage}"
out="${3:?$usage}"
mkdir -p "$out"
rm -f "$out/done" "$out/stop"

profile="($course, fleet)"
endpoint_log="$out/endpoint.log"
sim_time=false
status=1
endpoint_pid=""
pids=()
logs=()

finish() {
  echo "$status" > "$out/done"
  if [ "$status" -eq 0 ] || [ -s "$out/$course.json" ]; then
    for _ in $(seq 1 "${ROUTE_STOP_WAIT_S:-600}"); do
      [ -e "$out/stop" ] && break
      sleep 1
    done
  fi
  for pid in "${pids[@]}" "$endpoint_pid"; do
    [ -n "$pid" ] || continue
    stop_session "$pid" || echo "::warning::processes from session $pid outlived a KILL"
    wait "$pid" 2>/dev/null || true
  done
  for log in "${logs[@]}"; do
    [ ! -s "$log" ] || crash_report
  done
  exit "$status"
}
trap finish EXIT

eval_share="$(ros2 pkg prefix twinrover_eval)/share/twinrover_eval"
course_file="$(find "$eval_share/courses" -mindepth 2 -maxdepth 2 -name "$course.json" | head -n 1)"
[ -n "$course_file" ] || { echo "no course $course in $eval_share/courses" >&2; exit 2; }
gate_file="$eval_share/gates/$(basename "$(dirname "$course_file")").yaml"
[ -f "$gate_file" ] || { echo "no gate file $gate_file for $course" >&2; exit 2; }
profiles="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles"
gate_profile="$(python3 -c 'import sys, yaml; print(yaml.safe_load(open(sys.argv[1]))["profile"])' "$gate_file")"
profile_files=("$profiles/$gate_profile" "$profiles/${FLEET_PROFILE:-variants/scout.yaml}")
namespaces=()
for file in "${profile_files[@]}"; do
  namespaces+=("$(python3 -m twinrover_description.profile "$file" --get namespace)")
done

( trap - INT
  exec setsid ros2 run ros_tcp_endpoint default_server_endpoint --ros-args -p ROS_IP:=127.0.0.1 >"$endpoint_log" 2>&1 ) &
endpoint_pid=$!

echo "waiting for Unity's /clock"
deadline=$((SECONDS + ${ROUTE_CLOCK_WAIT_S:-1200}))
until timeout -k 2 10 ros2 topic echo --once /clock >/dev/null 2>&1; do
  if [ "$SECONDS" -ge "$deadline" ]; then
    echo "FAIL  no /clock from Unity in ${ROUTE_CLOCK_WAIT_S:-1200} s" >&2
    echo "--- endpoint log ---" >&2; cat "$endpoint_log" >&2
    exit 1
  fi
  kill -0 "$endpoint_pid" 2>/dev/null || { echo "FAIL  the endpoint exited" >&2; cat "$endpoint_log" >&2; exit 1; }
  [ ! -e "$out/stop" ] || { echo "FAIL  Unity ended before its clock reached ROS" >&2; cat "$endpoint_log" >&2; exit 1; }
  sleep 2
done
echo "ok  /clock is running after $SECONDS s"

# Each rover's start in the map, from where Unity put it.
starts="$(python3 "$scripts/fleet_check.py" starts "$course_file" "${namespaces[@]}")"
echo "$starts" | sed 's/^/start in the map: /'

for i in "${!namespaces[@]}"; do
  ns="${namespaces[$i]}"
  pose="$(awk -v ns="$ns" '$1 == ns { print $2 }' <<<"$starts")"
  log="$out/launch_$ns.log"
  logs+=("$log")
  ( trap - INT
    exec setsid ros2 launch twinrover_bringup bringup.launch.py profile:="${profile_files[$i]}" \
      navigation:=true use_sim_time:=true map:="$map" map_pose:="$pose" >"$log" 2>&1 ) &
  pids+=($!)
done

checks=()
for ns in "${namespaces[@]}"; do checks+=("/$ns/bt_navigator|active"); done
log="${logs[0]}"
if ! SMOKE_WAIT_S="${ROUTE_NAV2_WAIT_S:-300}" wait_for "${checks[@]}"; then
  for other in "${logs[@]:1}"; do echo "--- $other ---" >&2; cat "$other" >&2; done
  report
fi
echo "ok  Nav2 is active on ${namespaces[*]} after $SECONDS s"

# slam_toolbox needs a few scans to lock on, so allow 30 s before the drive.
agreed=false
for _ in $(seq 1 6); do
  if python3 "$scripts/fleet_check.py" agree "$course_file" "${namespaces[@]}" > "$out/agree_before.txt"; then
    agreed=true
    break
  fi
done
cat "$out/agree_before.txt"
$agreed || { echo "FAIL  the rovers' poses in the shared map don't match where they are" >&2; exit 1; }

set +e
ros2 run twinrover_eval gate_runner --gate "$gate_file" --course "$course_file" \
  --out "$out/$course.json" --ros-args -p use_sim_time:=true
status=$?
set -e

# Both rovers stand still again: the first at its last goal, the second at its start.
if ! python3 "$scripts/fleet_check.py" agree "$course_file" "${namespaces[@]}" > "$out/agree_after.txt"; then
  status=1
fi
cat "$out/agree_after.txt"
exit "$status"
