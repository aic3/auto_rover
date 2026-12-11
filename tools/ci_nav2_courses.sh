#!/usr/bin/env bash
# Drive courses in the sim with Nav2, for the `sim` job in
# .github/workflows/unity.yml:
#
#   tools/ci_nav2_courses.sh OUT_DIR COURSE...
#   tools/ci_nav2_courses.sh OUT_DIR gate
#   tools/ci_nav2_courses.sh OUT_DIR gate:iteration7
#   tools/ci_nav2_courses.sh OUT_DIR fleet:clutter_s1
#
# `gate` means every course of the iteration-0 gate, scored with score_gate at
# the end, as on your PC (ros2_ws/src/twinrover_eval/README.md), and
# `gate:NAME` every course of gates/NAME.yaml. A course named on its own can
# come from any gate's folder, such as yard_s1 from courses/iteration7, and
# Unity's rover gets that gate's profile, as the ROS side does.
#
# `fleet:COURSE` drives COURSE as usual and saves the rover's map, then drives
# it again with two rovers localized in that map (ADR 0010). FLEET_PROFILE,
# variants/scout.yaml by default, is the second rover's profile file: the ROS
# side gets its path, and Unity gets the `name` in it, so both sides always add
# the same rover (PR 143 review, F5). The second run is COURSE_fleet, in
# OUT_DIR/COURSE_fleet, through ros2_ws/scripts/fleet_drive.sh, and it's
# skipped when the first run saved no map.
#
# Run from the repo root. It needs two containers on the host's network, both
# with the repo at the same path as here: `ros`, in ros2_ws with the workspace
# built, and `unity`, in the repo root with a license seat taken. For each
# course it starts ros2_ws/scripts/route_drive.sh in `ros`, in a ROS domain of
# its own, and runs the Play mode test Nav2RouteTest in a fresh editor in
# `unity`, which builds that course. When the editor exits, it tells the ROS
# side to stop and waits for it, so the next course gets the endpoint's port.
#
# Unity gives each course NAV2_COURSE_TIMEOUT_S, 1200 s by default, from when
# the scene loads: route_drive.sh's 300 s for Nav2 to come up, 4 goals of up
# to 180 s each (the iteration-7 gate's limit, 120 s for iteration 0), and
# some room. Without it, a ROS side that never
# answered would hold the seat for the test's default of 1800 s per course.
#
# Each course's files go to OUT_DIR/COURSE: the gate runner's run log, the ROS
# logs, the CPU report and playmode.xml. editor.log stays there too, but don't
# upload it, since it names the Unity account. OUT_DIR/summary.md gets a
# report for the job's summary page. The exit code is 0 when every course
# passed, and for `gate` when score_gate passed too.
set -uo pipefail

out="${1:?usage: tools/ci_nav2_courses.sh OUT_DIR gate|COURSE...}"
shift
[ "$#" -gt 0 ] || { echo "usage: tools/ci_nav2_courses.sh OUT_DIR gate|COURSE..." >&2; exit 2; }
mkdir -p "$out"
out="$(cd "$out" && pwd)"
# The tests point these at a gate and profile of their own.
eval_dir="${NAV2_EVAL_DIR:-$PWD/ros2_ws/src/twinrover_eval}"
profiles_dir="${NAV2_PROFILES_DIR:-$PWD/ros2_ws/src/twinrover_description/profiles}"
# How long to wait for the ROS side to stop after Unity is done, in s.
stop_wait="${NAV2_STOP_WAIT_S:-120}"

# The gate a course belongs to: the name of the folder that holds it.
gate_of() {
  local file
  file="$(find "$eval_dir/courses" -mindepth 2 -maxdepth 2 -name "$1.json" | head -n 1)"
  [ -n "$file" ] && basename "$(dirname "$file")"
}

# The Unity profile name for a gate: the `name` in its profile file, such as
# twinrover_v1_outdoor, which names the profile's JSON in Unity's Resources.
# Plain or quoted values both work. It prints nothing if it can't find one,
# and the caller refuses the course then, so Unity never silently keeps its
# default profile while ROS drives another (PR 136 review, F4).
unity_profile() {
  local profile
  profile="$(sed -n 's/^profile: *["'"'"']\{0,1\}\([^"'"'"' #]*\).*/\1/p' "$eval_dir/gates/$1.yaml")"
  [ -n "$profile" ] && [ -f "$profiles_dir/$profile" ] || return 0
  profile_name "$profiles_dir/$profile"
}

# The `name` in a profile file, plain or quoted.
profile_name() {
  sed -n 's/^name: *["'"'"']\{0,1\}\([^"'"'"' #]*\).*/\1/p' "$1"
}

gate_name=""
if [ "$*" = gate ] || [[ "$*" =~ ^gate:[a-z0-9_]+$ ]]; then
  gate=true
  gate_name=iteration0
  [ "$*" = gate ] || gate_name="${1#gate:}"
  courses_dir="$eval_dir/courses/$gate_name"
  courses=()
  for file in "$courses_dir"/*.json; do
    [ -e "$file" ] && courses+=("$(basename "$file" .json)")
  done
  [ "${#courses[@]}" -gt 0 ] || { echo "no courses in $courses_dir" >&2; exit 2; }
else
  gate=false
  courses=()
  for arg in "$@"; do
    if [[ "$arg" == fleet:* ]]; then
      courses+=("${arg#fleet:}" "${arg#fleet:}_fleet")
    else
      courses+=("$arg")
    fi
  done
fi
# The course a run drives: a fleet run COURSE_fleet drives COURSE.
course_of() { echo "${1%_fleet}"; }
# A course name goes into a bash -c string, so it must be a committed course.
for run in "${courses[@]}"; do
  course="$(course_of "$run")"
  if ! [[ "$course" =~ ^[a-z0-9_]+$ ]] || [ -z "$(gate_of "$course")" ]; then
    echo "::error::no course $course in $eval_dir/courses" >&2
    exit 2
  fi
  if [ -z "$(unity_profile "$(gate_of "$course")")" ]; then
    echo "::error::no profile name for gate $(gate_of "$course") of $course" >&2
    exit 2
  fi
done
gate_file="$eval_dir/gates/${gate_name:-iteration0}.yaml"
# The second rover of a fleet run. Its path goes into a bash -c string, so it
# must be a committed profile with a name Unity knows.
fleet_profile="${FLEET_PROFILE:-variants/scout.yaml}"
fleet_name=""
if [[ " ${courses[*]} " == *_fleet\ * ]]; then
  if [[ "$fleet_profile" =~ ^[a-z0-9_/]+\.yaml$ ]] && [ -f "$profiles_dir/$fleet_profile" ]; then
    fleet_name="$(profile_name "$profiles_dir/$fleet_profile")"
  fi
  if [ -z "$fleet_name" ]; then
    echo "::error::no profile with a name at $profiles_dir/$fleet_profile for the second rover (FLEET_PROFILE)" >&2
    exit 2
  fi
fi

summary="$out/summary.md"
{
  if $gate; then echo "## Nav2 gate $gate_name: ${#courses[@]} courses"; else echo "## Nav2 route: ${courses[*]}"; fi
  echo
  echo "| Course | Gate runner | Unity test | Time |"
  echo "| --- | --- | --- | --- |"
} > "$summary"

failed=()
logs=()
domain=0
for run in "${courses[@]}"; do
  course="$(course_of "$run")"
  domain=$((domain + 1))
  dir="$out/$run"
  rm -rf "$dir"
  mkdir -p "$dir"
  start=$SECONDS
  echo "::group::$run"

  # A fleet run drives in the map that its course's first run saved.
  fleet_env=()
  script=route_drive.sh
  ros_cmd="scripts/route_drive.sh '$course' '$dir'"
  if [ "$run" != "$course" ]; then
    map="$out/$course/map/$course"
    if [ ! -s "$map.posegraph" ]; then
      echo "::error::$run: skipped, because $course saved no map"
      echo "::endgroup::"
      echo "| $run | skipped: $course saved no map | not run | 0 s |" >> "$summary"
      failed+=("$run")
      continue
    fi
    script=fleet_drive.sh
    ros_cmd="FLEET_PROFILE='$fleet_profile' scripts/fleet_drive.sh '$course' '$map' '$dir'"
    fleet_env=(-e TWINROVER_ROUTE_FLEET="$fleet_name")
  elif [[ " ${courses[*]} " == *" ${course}_fleet "* ]]; then
    ros_cmd="ROUTE_SAVE_MAP='$dir/map/$course' $ros_cmd"
  fi

  # Its own ROS domain, as in the bringup smoke test (issue 116), so nothing
  # the last course left behind reaches this one.
  if docker exec -d -e ROS_DOMAIN_ID="$domain" ros bash -c \
    "source install/setup.bash && $ros_cmd > '$dir/route.log' 2>&1; echo \$? > '$dir/exit'"; then
    # Unity exits with 2 when a test fails and 1 when it can't run the tests.
    docker exec -e TWINROVER_ROUTE_DIR="$dir" -e TWINROVER_ROUTE_COURSE="$course" \
      -e TWINROVER_ROUTE_PROFILE="$(unity_profile "$(gate_of "$course")")" "${fleet_env[@]}" \
      -e TWINROVER_ROUTE_TIMEOUT_S="${NAV2_COURSE_TIMEOUT_S:-1200}" unity \
      unity-editor -batchmode -nographics \
        -projectPath unity/TwinRoverSim \
        -runTests -testPlatform PlayMode -testFilter Nav2RouteTest \
        -testResults "$dir/playmode.xml" \
        -logFile "$dir/editor.log"
    unity=$?
  else
    # No ROS side, so don't start Unity to wait for it.
    echo "::error::$run: couldn't start $script in the ros container"
    echo "couldn't start" > "$dir/exit"
    unity=1
  fi

  # Tell the ROS side to stop, and wait for it.
  touch "$dir/stop"
  for _ in $(seq 1 "$stop_wait"); do [ -e "$dir/exit" ] && break; sleep 1; done
  if [ -e "$dir/exit" ]; then
    route="$(cat "$dir/exit")"
  else
    route=missing
    echo "::warning::$run: the ROS side didn't stop in $stop_wait s, so its processes were killed"
    docker exec ros pkill -KILL -f 'route_drive.sh|fleet_drive.sh|ros2 launch|default_server_endpoint|gate_runner' || true
  fi
  took=$((SECONDS - start))

  grep -m1 'Initialize engine version' "$dir/editor.log"
  grep -E 'error CS[0-9]+' "$dir/editor.log"
  grep 'route: ' "$dir/editor.log"
  grep -o '<test-case [^>]*' "$dir/playmode.xml" 2>/dev/null | grep -o 'fullname="[^"]*"\|result="[^"]*"'
  # A failed assert's message, so a run shows why without the artifact.
  sed -n '/<failure>/,/<\/failure>/p' "$dir/playmode.xml" 2>/dev/null | grep -v '^\s*$' | head -n 60
  if [ "$unity" -ne 0 ]; then
    # Without lines that could name the Unity account.
    echo "--- end of the editor log ---"
    tail -n 80 "$dir/editor.log" | grep -viE 'password|token|@'
  fi
  echo "--- ROS side ---"
  cat "$dir/route.log" 2>/dev/null
  if [ "$route" != 0 ]; then
    # Why Nav2 gave up, so a failed goal shows its cause without the
    # artifact (issue 126): the Nav2 servers' warnings and errors, without
    # the loop-rate jitter and the start-up notes they print on every course.
    # It matches the server's process, not its node, so a helper's own logger
    # in it shows too, such as transformPoseInTargetFrame's TF errors, which
    # could explain issue 129's "0 poses".
    echo "--- Nav2 warnings and errors ---"
    grep -E '\[(bt_navigator|planner_server|controller_server|behavior_server|collision_monitor)-[0-9]+\] \[(WARN|ERROR)\]' \
      "$dir"/launch*.log 2>/dev/null |
      grep -vE 'loop missed|Control loop|error_code_name_prefixes|No (goal checker|progress checker|path handler) was specified' |
      tail -n 80
  fi
  echo "::endgroup::"

  verdict="$(grep -E "^$course: " "$dir/route.log" 2>/dev/null | tail -n 1)"
  [ -n "$verdict" ] || verdict="$course: the gate runner didn't finish"
  case "$unity" in 0) test_result=passed ;; 2) test_result="failed (exit 2)" ;; *) test_result="couldn't run (exit $unity)" ;; esac
  echo "| $run | ${verdict#"$course: "} (exit $route) | $test_result | $took s |" >> "$summary"
  echo "$run: gate runner exit $route, Unity exit $unity, $took s"
  [ -s "$dir/$course.json" ] && logs+=("$dir/$course.json")
  if [ "$route" != 0 ] || [ "$unity" -ne 0 ]; then
    failed+=("$run")
    echo "::error::$run failed: gate runner exit $route, Unity exit $unity"
  fi
done

{
  echo
  for run in "${courses[@]}"; do
    course="$(course_of "$run")"
    dir="$out/$run"
    grep -qE "^  - " "$dir/route.log" 2>/dev/null || [ -s "$dir/cpu.md" ] || continue
    echo "<details><summary>$run</summary>"
    echo
    echo '```'
    grep -E "^$course: |^  - |/fleet/poses has|on /fleet/poses|ground_truth/pose" "$dir/route.log" 2>/dev/null
    echo '```'
    echo
    cat "$dir/cpu.md" 2>/dev/null
    echo
    echo "</details>"
  done
} >> "$summary"

status=0
[ "${#failed[@]}" -eq 0 ] || status=1
if $gate; then
  # score_gate reports a course with no run log as failed, so it covers the
  # courses that never got that far.
  docker exec ros bash -c 'source install/setup.bash && ros2 run twinrover_eval score_gate "$@"' \
    score_gate "$gate_file" "${logs[@]}" > "$out/score.txt" 2>&1
  score=$?
  cat "$out/score.txt"
  {
    echo
    echo '```'
    cat "$out/score.txt"
    echo '```'
  } >> "$summary"
  [ "$score" -eq 0 ] || status=1
fi
[ "$status" -eq 0 ] || echo "::error::failed: ${failed[*]:-score_gate}"
exit "$status"
