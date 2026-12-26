#!/usr/bin/env bash
# The ROS side of CI's Nav2 drive (the `sim` job in .github/workflows/unity.yml,
# through tools/ci_nav2_courses.sh, which runs it once per course). Unity plays the Course scene beside it, on the
# same host, and talks to ROS through ROS-TCP-Endpoint on port 10000. Run from
# ros2_ws after sourcing install/setup.bash:
#
#   scripts/route_drive.sh COURSE OUT_DIR
#
# It starts the endpoint and waits for Unity's /clock, then starts bringup with
# slam_toolbox and Nav2 on sim time, as for a gate run on your PC
# (twinrover_eval/README.md). Once bt_navigator is active, it runs the gate
# runner on COURSE, such as clutter_s1, which must be the course the scene
# builds. The run log goes to OUT_DIR/COURSE.json, the CPU each ROS process
# used while the rover drove goes to OUT_DIR/cpu.md, and bringup's MCAP
# recording goes to OUT_DIR/bag, which must hold the drive's topics.
#
# OUT_DIR is how the two sides talk. When the gate runner is done, this writes
# its exit code to OUT_DIR/done, and the Unity test stops once it sees that
# file. ROS keeps running until OUT_DIR/stop appears, so Unity never loses its
# endpoint mid-test, or for ROUTE_STOP_WAIT_S (600 s by default). The exit code
# is the gate runner's: 0 when the course passed. Any earlier failure writes
# done too, so Unity doesn't wait for its own timeout.
#
# With ROUTE_SAVE_MAP=PATH, a course that passed also saves the rover's map
# there with save_map.sh, for scripts/fleet_drive.sh (ADR 0010). The map's
# origin is the course start, where the rover started. A failed save fails
# the run.
set -euo pipefail
# shellcheck source=smoke_lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/smoke_lib.sh"
scripts="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

course="${1:?usage: route_drive.sh COURSE OUT_DIR}"
out="${2:?usage: route_drive.sh COURSE OUT_DIR}"
mkdir -p "$out"
rm -f "$out/done" "$out/stop"
# ros2 bag record won't start in a folder that exists, and the check would
# then read the last run's bag.
rm -rf "$out/bag"

# report() and crash_report() in smoke_lib.sh read these.
profile="($course)"
log="$out/launch.log"
endpoint_log="$out/endpoint.log"
sim_time=false
status=1
endpoint_pid=""
launch_pid=""

# Set before anything that can fail, so every exit writes the done file and
# Unity stops waiting (PR 124 review, F1).
finish() {
  echo "$status" > "$out/done"
  if [ "$status" -eq 0 ] || [ -s "$out/$course.json" ]; then
    # Keep ROS up while Unity ends its test, so it doesn't lose the endpoint.
    for _ in $(seq 1 "${ROUTE_STOP_WAIT_S:-600}"); do
      [ -e "$out/stop" ] && break
      sleep 1
    done
  fi
  for pid in "$launch_pid" "$endpoint_pid"; do
    [ -n "$pid" ] || continue
    stop_session "$pid" || echo "::warning::processes from session $pid outlived a KILL"
    wait "$pid" 2>/dev/null || true
  done
  [ ! -s "$log" ] || crash_report
  # The run's MCAP recording (issue 18). The recorder closes it when the
  # launch stops, so check it only now. A drive that reached the gate runner
  # must leave a recording with the drive's topics and its metadata.
  if [ -n "$launch_pid" ] && [ -s "$out/$course.json" ]; then
    python3 -m twinrover_description.recording --check "$out/bag" "$namespace" || status=1
  fi
  exit "$status"
}
trap finish EXIT
need_fastdds_profile

# A course belongs to the gate whose folder holds it, such as
# courses/iteration7/yard_s1.json. Course names are unique across gates.
eval_share="$(ros2 pkg prefix twinrover_eval)/share/twinrover_eval"
course_file="$(find "$eval_share/courses" -mindepth 2 -maxdepth 2 -name "$course.json" | head -n 1)"
[ -n "$course_file" ] || { echo "no course $course in $eval_share/courses" >&2; exit 2; }
gate_file="$eval_share/gates/$(basename "$(dirname "$course_file")").yaml"
[ -f "$gate_file" ] || { echo "no gate file $gate_file for $course" >&2; exit 2; }
# The rover is the gate's profile, as for the gate runner, and bringup gets it
# by path (PR 124 review, F4).
gate_profile="$(python3 -c 'import sys, yaml; print(yaml.safe_load(open(sys.argv[1]))["profile"])' "$gate_file")"
profile_file="$(ros2 pkg prefix twinrover_description)/share/twinrover_description/profiles/$gate_profile"
namespace="$(python3 -m twinrover_description.profile "$profile_file" --get namespace)"
profile="$gate_profile ($course)"

# Each in its own session, with SIGINT restored, as in smoke_bringup.sh, so
# stop_session can stop it and every node it started.
( trap - INT
  exec setsid ros2 run ros_tcp_endpoint default_server_endpoint --ros-args -p ROS_IP:=127.0.0.1 >"$endpoint_log" 2>&1 ) &
endpoint_pid=$!

# Unity imports the project and loads the scene before its clock starts, so
# this can take minutes. ROUTE_CLOCK_WAIT_S is the limit, 1200 s by default.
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

( trap - INT
  exec setsid ros2 launch twinrover_bringup bringup.launch.py profile:="$profile_file" navigation:=true use_sim_time:=true \
    record:=true record_dir:="$out" record_name:=bag >"$log" 2>&1 ) &
launch_pid=$!

# bt_navigator is the last Nav2 server to activate. It waits for the planner,
# controller and behavior servers (issue 131), and the planner waits for TF
# from the EKF and slam_toolbox.
SMOKE_WAIT_S="${ROUTE_NAV2_WAIT_S:-300}" wait_for "/$namespace/bt_navigator|active" || report
echo "ok  Nav2 is active after $SECONDS s"

python3 "$scripts/proc_cpu.py" snapshot > "$out/cpu_before.json"
set +e
ros2 run twinrover_eval gate_runner --gate "$gate_file" --course "$course_file" \
  --out "$out/$course.json" --ros-args -p use_sim_time:=true
status=$?
set -e
if [ "$status" -eq 0 ] && [ -n "${ROUTE_SAVE_MAP:-}" ]; then
  "$scripts/save_map.sh" "$namespace" "$ROUTE_SAVE_MAP" || status=1
fi
python3 "$scripts/proc_cpu.py" snapshot > "$out/cpu_after.json"
python3 "$scripts/proc_cpu.py" report "$out/cpu_before.json" "$out/cpu_after.json" > "$out/cpu.md" || true
cat "$out/cpu.md"
exit "$status"
