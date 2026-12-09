# 0010. The rovers of a fleet localize in one saved map

- **Status:** Accepted (by the repo owner on 2026-12-09)
- **Date:** 2026-12-09

## Context

Each rover publishes `map` → `odom` on its own TF ([ADR 0006](0006-per-rover-tf-topics.md)). Today slam_toolbox runs in mapping mode on every rover, and a new map's origin is wherever that rover started. Two rovers that start 0.44 m apart, as the Unity fleet does, have two `map` frames 0.44 m apart, and a rover that starts facing another way has one rotated too.

The fleet layer needs one `map`. Each `fleet_member` publishes its rover's pose in `map` on `/fleet/poses` (contract 2.4), and every other rover's costmaps mark that pose as an obstacle. With two `map` frames, a rover marks its peer in the wrong place, and the coordinator can't hand out goals that mean the same spot to every rover.

We looked at two ways to get one frame:

1. **Localize in one saved map.** One rover maps the site once, we save its map, and every rover loads that map and only tracks itself in it. slam_toolbox has a localization mode that does this with the same node and config.
2. **Merge the rovers' maps.** Every rover keeps mapping, and something joins their maps into one, either a map merger on the base station or slam_toolbox's multi-robot mode.

## Decision

We use option 1, which the owner chose on 2026-12-09.

- **Making the map.** One rover drives the site with bringup's `navigation:=true` and no map, as today. Then `ros2_ws/scripts/save_map.sh <namespace> <path>` calls that rover's `slam_toolbox/serialize_map`, which writes `<path>.posegraph` and `<path>.data`. The map's origin is where the mapping rover started, facing its +x.
- **Using it.** Each rover starts with `map:=<path> map_pose:=x,y,yaw`. With a map, `navigation.launch.py` runs `localization_slam_toolbox_node` in place of `async_slam_toolbox_node`, with `mode: localization`, `map_file_name` and `map_start_pose`. It loads the map when it's configured and publishes `map` → `odom` in the saved map's frame. The launch checks both files and the pose before anything starts, so a typo stops it with the missing file's name.
- **The start pose comes from outside.** slam_toolbox needs to know roughly where the rover is in the map. On a real site that's a marked start spot, or an operator's pose estimate on the rover's `initialpose` topic, which the localization node reads in its namespace. In the sim, Unity knows every rover's start, so the drive scripts can pass it.
- **No map keeps today's behavior.** Without `map:=`, a rover maps from its own start, so single-rover runs, the gates and CI don't change.

Option 2 needs no saved map and lets the rovers explore new ground together, which fits the Scout's "explorer, mapping lead" role in [design.md](../design.md). But it's more to build and test. A merger has to find where the maps overlap, which fails when the rovers haven't seen the same walls, and we haven't tried slam_toolbox's multi-robot mode. Both would run more SLAM work on each Pi 5, and every rover's `map` would still jump each time a merge moves it. We can still add merging later, since a merged map can be saved and loaded the same way.

We also looked at Nav2's AMCL with `map_server` in place of slam_toolbox's localization mode. AMCL is well tested and light on CPU, but it needs the map as an image, a second set of parameters, and a different node from the one that built the map. slam_toolbox's mode reuses `slam_toolbox.yaml`, and its rolling scan buffer keeps matching against the saved graph. If the Pi 5's CPU turns out to be tight, AMCL is the first thing to try.

## Consequences

- **Contract 2.5** adds `initialpose` (geometry_msgs/PoseWithCovarianceStamped) per rover. slam_toolbox reads it in localization mode, to put a lost rover back on the map. The note on `/fleet/poses` now names this ADR as how the rovers share `map`.
- **A site needs a map before a fleet runs on it.** The map is a file on each rover, so it has to be copied to every rover, and a changed site means a new map. A map from a rover with another lidar should still work, since the graph holds scans, but we haven't tried it.
- **A crashed localization node stays down.** In localization mode slam_toolbox doesn't respawn, because a new process would load the map at the launch's `map_pose`, wherever the rover is by then, and could lock onto the wrong spot. With it gone, `map` → `odom` stops, so Nav2 stops. `fleet_member` stops publishing the rover's pose once its `map` → `base_footprint` is older than `stale_s` (2 s), so the other rovers stop marking it and the coordinator reports it lost. To recover, restart navigation with the rover's pose as `map_pose`. Mapping mode still respawns, as before.
- **The start pose has to be right to within slam_toolbox's search.** We haven't measured how far off it can be. A rover started in the wrong place may lock onto the wrong spot, and its `fleet_member` then publishes a wrong pose to every other rover.
- **The saved map doesn't change.** In localization mode slam_toolbox doesn't add the rover's new scans to the saved map for good. Moved furniture stays in the map until someone saves a new one. The costmaps' obstacle layers still see it.
- **Tested end to end in the sim, not on hardware.** Since PR 143, CI's sim job maps `clutter_s1` with `rover_1`, saves the map with `save_map.sh`, and then starts `rover_1` and `scout` in it with their Unity start poses (`ros2_ws/scripts/fleet_drive.sh`). In run 48407156930, both rovers' poses on `/fleet/poses` were within 0.001 m of ground truth (0.000 m as printed) at the start, `rover_1` drove all 4 goals with `scout` beside the start, and `rover_1` was 0.013 m off after the drive. That start check can't show that scan matching works, because `map_pose` comes from the same ground truth. The check after the drive does, for `rover_1`. The two bringups have to start one after the other on CI's 4-core runner, and bt_navigator waits up to 10 s for each server (`wait_for_service_timeout`).
