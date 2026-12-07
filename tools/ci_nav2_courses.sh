#!/usr/bin/env bash
# Drive courses in the sim with Nav2, for the `sim` job in
# .github/workflows/unity.yml:
#
#   tools/ci_nav2_courses.sh OUT_DIR COURSE...
#   tools/ci_nav2_courses.sh OUT_DIR gate
#
# `gate` means every course of the iteration-0 gate, scored with score_gate at
# the end, as on your PC (ros2_ws/src/twinrover_eval/README.md).
#
# Run from the repo root. It needs two containers on the host's network, both
# with the repo at the same path as here: `ros`, in ros2_ws with the workspace
# built, and `unity`, in the repo root with a license seat taken. For each
# course it starts ros2_ws/scripts/route_drive.sh in `ros`, in a ROS domain of
# its own, and runs the Play mode test Nav2RouteTest in a fresh editor in
# `unity`, which builds that course. When the editor exits, it tells the ROS
# side to stop and waits for it, so the next course gets the endpoint's port.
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
gate_file="$PWD/ros2_ws/src/twinrover_eval/gates/iteration0.yaml"
courses_dir="$PWD/ros2_ws/src/twinrover_eval/courses/iteration0"
# How long to wait for the ROS side to stop after Unity is done, in s.
stop_wait="${NAV2_STOP_WAIT_S:-120}"

if [ "$*" = gate ]; then
  gate=true
  courses=()
  for file in "$courses_dir"/*.json; do
    [ -e "$file" ] && courses+=("$(basename "$file" .json)")
  done
  [ "${#courses[@]}" -gt 0 ] || { echo "no courses in $courses_dir" >&2; exit 2; }
else
  gate=false
  courses=("$@")
fi

summary="$out/summary.md"
{
  if $gate; then echo "## Nav2 gate: ${#courses[@]} courses"; else echo "## Nav2 route: ${courses[*]}"; fi
  echo
  echo "| Course | Gate runner | Unity test | Time |"
  echo "| --- | --- | --- | --- |"
} > "$summary"

failed=()
logs=()
domain=0
for course in "${courses[@]}"; do
  domain=$((domain + 1))
  dir="$out/$course"
  rm -rf "$dir"
  mkdir -p "$dir"
  start=$SECONDS
  echo "::group::$course"

  # Its own ROS domain, as in the bringup smoke test (issue 116), so nothing
  # the last course left behind reaches this one.
  docker exec -d -e ROS_DOMAIN_ID="$domain" ros bash -c \
    "source install/setup.bash && scripts/route_drive.sh '$course' '$dir' > '$dir/route.log' 2>&1; echo \$? > '$dir/exit'"

  # Unity exits with 2 when a test fails and 1 when it can't run the tests.
  docker exec -e TWINROVER_ROUTE_DIR="$dir" -e TWINROVER_ROUTE_COURSE="$course" unity \
    unity-editor -batchmode -nographics \
      -projectPath unity/TwinRoverSim \
      -runTests -testPlatform PlayMode -testFilter Nav2RouteTest \
      -testResults "$dir/playmode.xml" \
      -logFile "$dir/editor.log"
  unity=$?

  # Tell the ROS side to stop, and wait for it.
  touch "$dir/stop"
  for _ in $(seq 1 "$stop_wait"); do [ -e "$dir/exit" ] && break; sleep 1; done
  if [ -e "$dir/exit" ]; then
    route="$(cat "$dir/exit")"
  else
    route=missing
    echo "::warning::$course: the ROS side didn't stop in $stop_wait s, so its processes were killed"
    docker exec ros pkill -KILL -f 'route_drive.sh|ros2 launch|default_server_endpoint|gate_runner' || true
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
  echo "::endgroup::"

  verdict="$(grep -E "^$course: " "$dir/route.log" 2>/dev/null | tail -n 1)"
  [ -n "$verdict" ] || verdict="$course: the gate runner didn't finish"
  case "$unity" in 0) test_result=passed ;; 2) test_result="failed (exit 2)" ;; *) test_result="couldn't run (exit $unity)" ;; esac
  echo "| $course | ${verdict#"$course: "} (exit $route) | $test_result | $took s |" >> "$summary"
  echo "$course: gate runner exit $route, Unity exit $unity, $took s"
  [ -s "$dir/$course.json" ] && logs+=("$dir/$course.json")
  if [ "$route" != 0 ] || [ "$unity" -ne 0 ]; then
    failed+=("$course")
    echo "::error::$course failed: gate runner exit $route, Unity exit $unity"
  fi
done

{
  echo
  for course in "${courses[@]}"; do
    dir="$out/$course"
    grep -qE "^  - " "$dir/route.log" 2>/dev/null || [ -s "$dir/cpu.md" ] || continue
    echo "<details><summary>$course</summary>"
    echo
    echo '```'
    grep -E "^$course: |^  - " "$dir/route.log" 2>/dev/null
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
