#!/usr/bin/env bash
# Run the bringup smoke test on rmw_zenoh_cpp across two Zenoh routers
# (issue 36). Run from ros2_ws after sourcing install/setup.bash:
#
#   scripts/smoke_zenoh.sh                       # twinrover_v1 with Nav2
#   scripts/smoke_zenoh.sh variants/scout.yaml   # any profile, with smoke_bringup.sh's options
#
# It starts two routers with router.launch.py, the way the fleet runs them:
# a "base station" router on port 7447 and a "rover" router on 7448 that
# connects to it. The launched nodes connect to the rover's router, with
# twinrover_fleet.zenoh.NODE_OVERRIDE, so they don't connect to the base
# station's router even when gossip names it. Every check's ros2 call runs in
# Zenoh client mode on the base station's router, and a client talks only to
# the router it names. Routers don't connect on their own either, so a check
# can only pass through the link between the two routers (PR 140 review).
#
# First it checks that ros2 really runs on rmw_zenoh_cpp: a client pointed
# at a port with no router must fail, where Fast DDS would just answer.
# With no profile it runs twinrover_v1.yaml with --navigation, so the fleet
# topics are among the checks.
set -euo pipefail
# shellcheck source=smoke_lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/smoke_lib.sh"

export RMW_IMPLEMENTATION=rmw_zenoh_cpp
base_log="$(mktemp)"
rover_log="$(mktemp)"

start_router() {
  # Its own session, with SIGINT restored, so stop_session can stop it, as
  # smoke_bringup.sh does for launch. Sets router_pid.
  local log="$1"; shift
  ( trap - INT
    exec setsid ros2 launch twinrover_fleet router.launch.py "$@" >"$log" 2>&1 ) &
  router_pid=$!
}

start_router "$base_log" listen:=tcp/127.0.0.1:7447
base_pid=$router_pid
start_router "$rover_log" listen:=tcp/127.0.0.1:7448 connect:=tcp/127.0.0.1:7447
rover_pid=$router_pid

stop_routers() {
  local status=$?
  for pid in "$rover_pid" "$base_pid"; do
    stop_session "$pid" || echo "::warning::a Zenoh router outlived a KILL"
    wait "$pid" 2>/dev/null || true
  done
  if [ "$status" -ne 0 ]; then
    echo "--- base station router ---" >&2; cat "$base_log" >&2
    echo "--- rover router ---" >&2; cat "$rover_log" >&2
  fi
}
trap stop_routers EXIT

# Wait for both routers to listen, at most 20 s.
for port in 7447 7448; do
  for _ in $(seq 20); do
    (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null && break
    sleep 1
  done
  if ! (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "FAIL  no Zenoh router on port $port after 20 s" >&2
    exit 1
  fi
done
echo "ok  Zenoh routers on 7447 (base station) and 7448 (rover, connected to 7447)"

# A client with no router to reach fails at start on rmw_zenoh_cpp. Port
# 7449 has nothing on it.
if ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:7449"]' \
    timeout -k 2 20 ros2 topic list --no-daemon >/dev/null 2>&1; then
  echo "FAIL  a Zenoh client with no router answered, so ros2 isn't running on rmw_zenoh_cpp" >&2
  exit 1
fi
echo "ok  ros2 runs on rmw_zenoh_cpp: a client with no router fails"

node_override="$(python3 -c 'from twinrover_fleet import zenoh; print(zenoh.NODE_OVERRIDE)')"
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:7447"]'
export TWINROVER_LAUNCH_ZENOH_CONFIG_OVERRIDE="connect/endpoints=[\"tcp/127.0.0.1:7448\"];$node_override"
# A node checks once for its router and then carries on, so give it a few
# tries in a slow container.
export ZENOH_ROUTER_CHECK_ATTEMPTS=5
# The ros2 daemon takes its Zenoh settings from whoever starts it, and every
# ros2 call in this domain then shares it. lifecycle_up.sh calls it from
# inside the launch, on the rover's side, so start it here first, as a client
# on the base station's router (PR 140 re-review).
ros2 daemon stop >/dev/null 2>&1 || true
ros2 daemon start
if [ "$#" -eq 0 ]; then
  set -- twinrover_v1.yaml --navigation
fi
"$(dirname "${BASH_SOURCE[0]}")/smoke_bringup.sh" "$@"
