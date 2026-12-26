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
# starts bringup with Nav2 for each rover with map:=MAP and that map_pose:=,
# one rover at a time. Once both bt_navigators are active, it checks that each rover's pose on
# /fleet/poses is within 0.2 m of its true pose (fleet_check.py agree), drives
# the gate's goals with the first rover while the second stands beside the
# start, and checks the poses again. So the first rover plans around a rover
# its lidar can't see, from the second rover's mark on its costmaps.
#
# The first check shows that both rovers share the map frame, not that
# slam_toolbox found them by scan matching: map_pose comes from the same
# ground truth, so the poses agree before any scan is matched (PR 143 review,
# F2). The check after the drive is the one scan matching has to pass for the
# first rover. A rover standing still isn't corrected, so a start offset
# wouldn't test the second one either.
#
# The bringups start one after the other. In CI run 148648010997, two at once
# on the runner's 4 cores beside Unity never got Nav2 active in 300 s: 71
# lifecycle calls got no answer in 5 s, and neither EKF reached active. Each
# bringup also gets LIFECYCLE_UP_TIMEOUT=300 (FLEET_LIFECYCLE_WAIT_S), so a
# node keeps being asked for as long as this script waits for it.
#
# The first rover is the gate's profile. FLEET_PROFILE is the second's,
# variants/scout.yaml by default, which must be the profile Unity's
# WorldBuilder fleet clones (TWINROVER_ROUTE_FLEET in Nav2RouteTest). OUT_DIR
# works as for route_drive.sh: the done file, the stop file, the gate runner's
# log in OUT_DIR/COURSE.json, a launch log per rover, the CPU each ROS process
# used while the first rover drove in OUT_DIR/cpu.md, and the first rover's
# MCAP recording in OUT_DIR/bag, as route_drive.sh does.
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
# ros2 bag record won't start in a folder that exists.
rm -rf "$out/bag"

profile="($course, fleet)"
endpoint_log="$out/endpoint.log"
sim_time=false
status=1
endpoint_pid=""
pids=()
logs=()
log_names=()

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
  # crash_report names the rover (PR 143 review, F7).
  for i in "${!logs[@]}"; do
    log="${logs[$i]}" profile="${log_names[$i]} ($course, fleet)"
    [ ! -s "$log" ] || crash_report
  done
  # The first rover's MCAP recording, checked once the launch has closed it.
  if [ "${#pids[@]}" -gt 0 ] && [ -s "$out/$course.json" ]; then
    python3 -m twinrover_description.recording --check "$out/bag" "${namespaces[0]}" || status=1
  fi
  exit "$status"
}
trap finish EXIT
need_fastdds_profile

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

# One rover at a time: the next bringup starts once the last one's Nav2 is
# active. The first rover records the run, as in route_drive.sh.
export LIFECYCLE_UP_TIMEOUT="${FLEET_LIFECYCLE_WAIT_S:-${ROUTE_NAV2_WAIT_S:-300}}"
for i in "${!namespaces[@]}"; do
  ns="${namespaces[$i]}"
  pose="$(awk -v ns="$ns" '$1 == ns { print $2 }' <<<"$starts")"
  log="$out/launch_$ns.log"
  logs+=("$log")
  log_names+=("$ns")
  record=()
  [ "$i" -gt 0 ] || record=(record:=true record_dir:="$out" record_name:=bag)
  ( trap - INT
    exec setsid ros2 launch twinrover_bringup bringup.launch.py profile:="${profile_files[$i]}" \
      navigation:=true use_sim_time:=true map:="$map" map_pose:="$pose" "${record[@]}" >"$log" 2>&1 ) &
  pids+=($!)
  profile="$ns ($course, fleet)"
  if ! SMOKE_WAIT_S="${ROUTE_NAV2_WAIT_S:-300}" wait_for "/$ns/bt_navigator|active"; then
    for other in "${logs[@]}"; do
      [ "$other" = "$log" ] || { echo "--- $other ---" >&2; cat "$other" >&2; }
    done
    # Without the daemon, so this shows what a new participant discovers.
    echo "--- ros2 node list --no-daemon ---" >&2
    timeout -k 2 20 ros2 node list --no-daemon 2>&1 | grep "^/$ns/" >&2 || true
    echo "--- ros2 service list --no-daemon, $ns planner ---" >&2
    timeout -k 2 20 ros2 service list --no-daemon 2>&1 | grep "^/$ns/.*\(is_path_valid\|planner_server\)" >&2 || true
    report
  fi
  echo "ok  Nav2 is active on $ns after $SECONDS s"
done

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

python3 "$scripts/proc_cpu.py" snapshot > "$out/cpu_before.json"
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
python3 "$scripts/proc_cpu.py" snapshot > "$out/cpu_after.json"
python3 "$scripts/proc_cpu.py" report "$out/cpu_before.json" "$out/cpu_after.json" > "$out/cpu.md" || true
cat "$out/cpu.md"
exit "$status"
