#!/usr/bin/env bash
# Save the map a rover's slam_toolbox has built, so every rover can localize
# in it (ADR 0010). Run it while bringup runs with navigation:=true and no
# map:=, after the rover has driven the whole site:
#
#   scripts/save_map.sh rover_1 ~/maps/house
#
# slam_toolbox writes two files, ~/maps/house.posegraph and ~/maps/house.data.
# Then start each rover with map:=~/maps/house map_pose:=x,y,yaw. The map's
# origin is where the mapping rover started, facing its +x. The path is
# resolved here, because slam_toolbox would resolve a relative one against
# its own working folder.
set -euo pipefail

if [[ $# -ne 2 || $1 == -* ]]; then
  echo "usage: $0 NAMESPACE PATH   (PATH without a suffix, such as ~/maps/house)" >&2
  exit 2
fi
namespace=${1#/}
path=$(realpath -m -- "${2%.posegraph}")
if [[ $path == *"'"* ]]; then
  echo "FAIL  $path has a ' in it, which the service request can't carry" >&2
  exit 2
fi
mkdir -p -- "$(dirname -- "$path")"

service=/$namespace/slam_toolbox/serialize_map
echo "saving $service to $path"
# Serializing a big map takes a while, so give it 60 s.
reply=$(timeout 60 ros2 service call "$service" slam_toolbox/srv/SerializePoseGraph "{filename: '$path'}") || {
  echo "FAIL  no answer from $service. Is bringup running with navigation:=true and no map:=?" >&2
  exit 1
}
for suffix in .posegraph .data; do
  if [[ ! -s $path$suffix ]]; then
    echo "FAIL  $service answered, but $path$suffix is missing or empty:" >&2
    echo "$reply" >&2
    exit 1
  fi
done
echo "ok    $path.posegraph and $path.data"
