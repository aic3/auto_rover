# Check helpers for smoke_bringup.sh, which sources this file. They're apart
# so tools/test_smoke_lib.py can run them against a fake ros2 without a launch.
#
# report reads these globals from the caller: profile, log, sim_time and
# clock_log. wait_for sets missing, which report reads too.

# Stop every process in the session that launch leads (issue 116). Send INT,
# then TERM, then KILL, each to the whole session, and wait after each until
# no process in it is left: SMOKE_STOP_WAIT_S seconds, 10 by default. We used
# to wait only for launch itself. When a node ignored INT for 10 s, TERM made
# launch exit at once, so we never sent the KILL, and the stuck node lived on
# into the next profile's launch. Each time that happened in CI, the next
# launch's nodes never answered at all, even without the daemon: runs
# 47691144303 and 47703339516. A node that hangs while it shuts down is likely
# stuck inside Fast DDS, holding its shared memory ports, and new nodes on the
# same host talk over those ports. We kill by session, not by process group,
# because `timeout` puts each command it runs in a group of its own. Zombies don't
# count: the container's PID 1 doesn't reap orphans, and a zombie holds
# nothing. Returns 1 if anything is left.
session_running() {
  ps -s "$1" -o stat= 2>/dev/null | grep -qv '^Z'
}
stop_session() {
  local leader="$1" signal
  for signal in INT TERM KILL; do
    session_running "$leader" || return 0
    pkill -"$signal" -s "$leader" 2>/dev/null || true
    for _ in $(seq 1 "${SMOKE_STOP_WAIT_S:-10}"); do
      session_running "$leader" || return 0
      sleep 1
    done
    # Look once more after the last sleep, or a session that stopped during
    # it is reported as still running (CI run on PR 123).
    session_running "$leader" || return 0
    # Name what ignored the signal, so a log shows which node hangs.
    echo "still running ${SMOKE_STOP_WAIT_S:-10} s after SIG$signal:"
    ps -s "$leader" -o pid=,stat=,etime=,args= 2>/dev/null | grep -v '^ *[0-9]* Z' | cut -c1-200 || true
  done
  return 1
}

# Sourcing the workspace points Fast DDS at twinrover_bringup's fastdds.xml.
# Without it nodes can miss each other at startup (issue 116).
need_fastdds_profile() {
  [ -f "${FASTDDS_DEFAULT_PROFILES_FILE:-}" ] && return
  echo "FASTDDS_DEFAULT_PROFILES_FILE isn't set to a file. Source install/setup.bash first" >&2
  exit 2
}

# The PIDs whose command line matches PATTERN, sorted, on one line. Empty, and
# still a success, when none does: pgrep's 1 would end a `set -e` script.
pids_of() {
  { pgrep -f -- "$1" || true; } | sort | tr '\n' ' '
}

# wait_for_new_process PATTERN OLD_PIDS SECONDS: wait for a process that
# matches and isn't one of the old ones, for example after a KILL.
wait_for_new_process() {
  local new
  for _ in $(seq "$3"); do
    sleep 1
    new="$(pids_of "$1")"
    if [ -n "$new" ] && [ "$new" != "$2" ]; then return 0; fi
  done
  return 1
}

# Print what `ros2 "$@"` prints about one node. A daemon
# whose cached graph misses the node answers "Node not found" until it catches
# up, so on that answer we ask again with --no-daemon. stderr stays out of the
# answer. In CI run 47654762899, `ros2 param get` answered "Node not found" for
# 90 s for four scout nodes that were running.
ask_node() {
  local info errors
  errors="$(mktemp)"
  info="$(timeout -k 2 10 ros2 "$@" 2>"$errors" || true)"
  if grep -q "Node not found" "$errors"; then
    info="$(timeout -k 2 10 ros2 "$@" --no-daemon 2>/dev/null || true)"
  fi
  rm -f "$errors"
  printf '%s\n' "$info"
}

# A node's lifecycle state.
lifecycle_state() {
  ask_node lifecycle get "$1"
}

# Each check is "<name>|<what>". For a topic, <what> is publisher, subscriber
# or TwistStamped (the exact message type). For a lifecycle node, it is active: a
# configured but inactive collision monitor has its topics yet drops every
# command. configured accepts inactive too, for bt_navigator, which waits on
# the planner and so on TF.
# action checks that an action server exists, and sim_time that a node has
# use_sim_time set.
# Capture the output first: with pipefail, `ros2 topic info | grep -q` fails
# whenever grep exits early and ros2 gets SIGPIPE.
check_ok() {
  local info pattern
  if [ "$2" = active ]; then
    info="$(lifecycle_state "$1")"
    grep -Eq '^active' <<<"$info"
    return
  fi
  if [ "$2" = configured ]; then
    info="$(lifecycle_state "$1")"
    grep -Eq '^(inactive|activating|active)' <<<"$info"
    return
  fi
  if [ "$2" = sim_time ]; then
    info="$(ask_node param get "$1" use_sim_time)"
    grep -Eq 'value is: True' <<<"$info"
    return
  fi
  if [ "$2" = action ]; then
    info="$(timeout -k 2 10 ros2 action list 2>/dev/null || true)"
    grep -Fxq "$1" <<<"$info" && return
    # As for topics below, the daemon's graph can miss an action server for
    # the whole wait. In CI runs on PR 138 and PR 140, a planner and a
    # controller that had configured, and so created their actions, were
    # missing from the daemon's list for 90 s. Neither `ros2 action list` nor
    # `ros2 action info` takes --no-daemon on lyrical (job 148063558929), so
    # look for the server's own status publisher on the hidden topic instead.
    info="$(timeout -k 2 10 ros2 topic info "$1/_action/status" --no-daemon 2>/dev/null || true)"
    grep -Eq '^[[:space:]]*Publisher count:[[:space:]]*[1-9]' <<<"$info"
    return
  fi
  case "$2" in
    publisher) pattern='Publisher count:[[:space:]]*[1-9]' ;;
    subscriber) pattern='Subscription count:[[:space:]]*[1-9]' ;;
    TwistStamped) pattern='Type: geometry_msgs/msg/TwistStamped$' ;;
    *) echo "unknown check: $2" >&2; return 1 ;;
  esac
  info="$(timeout -k 2 10 ros2 topic info "$1" 2>/dev/null || true)"
  grep -Eq "^[[:space:]]*$pattern" <<<"$info" && return
  # The daemon's cached graph can miss a launch's topics for the whole wait.
  # In CI run 47704633780 every node of twinrover_v1_outdoor was up, yet the
  # daemon answered "Unknown topic" or a count of 0 for its publishers, and its
  # topic list still held the previous launch's Nav2 topics. So when the daemon
  # says no, ask again without it. A direct answer only adds what's really on
  # the graph.
  info="$(timeout -k 2 10 ros2 topic info "$1" --no-daemon 2>/dev/null || true)"
  grep -Eq "^[[:space:]]*$pattern" <<<"$info"
}

# Run the given checks until they all pass or SMOKE_WAIT_S seconds go by (90
# by default), leaving any that never passed in `missing`. Each pass re-runs
# only the checks still missing. A check can take up to 12 s when a service
# doesn't answer, counting the KILL 2 s after the timeout, or 24 s for a
# check that tries again without the daemon. Lifecycle and sim_time checks do
# that on "Node not found", and topic and action checks on every miss. So the loop stops
# at a deadline instead of after a count of passes.
wait_for() {
  local deadline=$((SECONDS + ${SMOKE_WAIT_S:-90})) check still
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
  echo "--- topics ---" >&2; timeout -k 2 10 ros2 topic list >&2 || true
  case " ${missing[*]} " in
    *"|action "*) echo "--- actions ---" >&2; timeout -k 2 10 ros2 action list >&2 || true ;;
  esac
  for check in "${missing[@]}"; do
    name="${check%%|*}" what="${check#*|}"
    case "$what" in
      active|configured)
        # Both ways, so a log shows whether the daemon's graph disagrees with a fresh look.
        echo "--- ros2 lifecycle get $name --no-daemon ---" >&2; timeout -k 2 10 ros2 lifecycle get "$name" --no-daemon >&2 || true
        echo "--- ros2 lifecycle get $name, through the daemon ---" >&2; timeout -k 2 10 ros2 lifecycle get "$name" >&2 || true ;;
      sim_time)
        echo "--- ros2 param get $name use_sim_time --no-daemon ---" >&2; timeout -k 2 10 ros2 param get "$name" use_sim_time --no-daemon >&2 || true
        echo "--- ros2 param get $name use_sim_time, through the daemon ---" >&2; timeout -k 2 10 ros2 param get "$name" use_sim_time >&2 || true ;;
      action)
        # An action isn't a topic, so `ros2 topic info` would only say it's unknown.
        echo "--- ros2 action info $name ---" >&2; timeout -k 2 10 ros2 action info "$name" >&2 || true
        echo "--- ros2 topic info $name/_action/status --no-daemon ---" >&2; timeout -k 2 10 ros2 topic info "$name/_action/status" --no-daemon >&2 || true ;;
      *)
        echo "--- ros2 topic info $name --no-daemon ---" >&2; timeout -k 2 10 ros2 topic info "$name" --no-daemon >&2 || true
        echo "--- ros2 topic info $name, through the daemon ---" >&2; timeout -k 2 10 ros2 topic info "$name" >&2 || true ;;
    esac
  done
  echo "--- launch log ---" >&2; cat "$log" >&2
  [ "$sim_time" = false ] || { echo "--- stand-in clock log ---" >&2; cat "$clock_log" >&2; }
  exit 1
}

# Print gdb's report of each crash in the launch log $log. In CI the EKF runs
# under gdb (TWINROVER_EKF_PREFIX in checks.yml), which prints "Program
# received signal", the crashing thread's backtrace and then every thread's.
# Bringup respawns the EKF, so the smoke test still passes, and only this
# report shows the crash. The ::warning:: line puts it on the CI run's summary
# page. Only signals that mean a crash count, not the smoke test's own KILL.
# From each crash on, we print every line from the crashed process, which
# launch tags with the same "[name-N]" as the signal line, so other nodes'
# lines are left out and a long report isn't cut short. A respawn keeps the
# same tag, so we stop at gdb's first line in the new process.
crash_report() {
  local crash="received signal SIG(SEGV|ABRT|BUS|FPE|ILL)"
  grep -Eq "$crash" "$log" || return 0
  echo "::warning::$profile: a node crashed during the smoke test. gdb's report follows."
  awk -v crash="$crash" '
    $0 ~ crash { tag = substr($0, 1, index($0, "]")); on = 1 }
    on && $0 == tag " gdb is running ekf_node" { on = 0 }
    on && (tag == "" || index($0, tag) == 1) { print }
  ' "$log"
}

# When the EKF runs under gdb, check that gdb's first line reached $log, so a
# crash report can too. Launch's default output="log" once kept it away. The
# whole line must match, because launch's "process has died" line quotes
# gdb's command line, echo command included.
gdb_start='^\[[^]]+\] gdb is running ekf_node$'
gdb_check() {
  [ -n "${TWINROVER_EKF_PREFIX:-}" ] || return 0
  local starts
  starts="$(grep -cE "$gdb_start" "$log" || true)"
  if [ "$starts" -eq 0 ]; then
    echo "FAIL  $profile: TWINROVER_EKF_PREFIX is set, but gdb's first line isn't in the launch log" >&2
    return 1
  fi
  echo "ok  $profile: gdb started the EKF $starts times"
}
