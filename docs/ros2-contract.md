# ROS 2 contract

**Version 2.11.** The topics, frames and units that the rover, the Unity sim and replays all share. Nav2, the policy and every tool depend only on this. Treat it like an API.

## Rules

- **Same names everywhere.** Sim and rover publish identical topics, types, frames and units. Code must not know which it is talking to.
- **Units:** SI (REP-103). **Frames:** `map` → `odom` → `base_footprint` → `base_link` (REP-105). `base_footprint` is on the ground directly below `base_link`, and it's the frame the EKF, slam_toolbox and Nav2 track.
- **Namespaces:** every rover topic is relative and lives under the profile's `namespace` (e.g. `/rover_1/scan`). Fleet-wide topics start with `/fleet/`.
- **TF is per rover** ([ADR 0006](adr/0006-per-rover-tf-topics.md)). Each rover publishes and reads TF on `/<namespace>/tf` and `/<namespace>/tf_static`, never on the global `/tf` or `/tf_static`, and every rover uses the same frame names. A rover never looks up another rover's frames. Fleet poses go on `/fleet/poses`.
- **Prefer standard messages.** Add a custom message to `twinrover_interfaces` only when nothing standard fits.
- **Sensor topics and frames come from the profile:** a sensor's `topic` and `<name>_link` frame are defined there.
- **Velocity commands are `TwistStamped`** ([ADR 0007](adr/0007-stamped-velocity-commands.md)). `header.frame_id` is `base_footprint`, and `header.stamp` is when the source made the command, on the ROS clock. twist_mux and the collision monitor pass the header through. The base (`twinrover_base` on the Pi, ADR 0011) and the Unity drive drop a command more than a limit old (proposed 0.3 s, set in iteration 1) or more than 0.1 s in the future, and treat a zero stamp as now. Every command source in the sim runs on sim time, and every machine that commands a real rover keeps its clock synced with the Pi.
- **Clock:** the sim, and a replay, publish `/clock`, and every node then runs with `use_sim_time:=true`. On the rover there's no `/clock`, and nodes use the wall clock.
- **Ground truth:** `ground_truth/pose` is where `base_footprint` really is, in frame `world`. In the sim, `world` is the course frame, with x and y as in the course file and z up. In a lab, it's the frame the mocap or AprilTag layout defines. It uses sensor-data QoS (best effort), as the gate runner reads it. Nothing on the rover reads it, and Nav2 never sees it.
- **Nav2 and slam_toolbox internals aren't part of the contract.** Their costmaps, plans and lifecycle services can change with a Nav2 release. Depend on `map`, `navigate_to_pose` and `cmd_vel/nav` only.

## Changing the contract

1. Open a pull request that edits this file first, using the "contract change" checkbox in the PR template.
2. **Additive** changes (new topic, new optional field) bump the minor version (1.0 → 1.1).
3. **Breaking** changes (rename, type change, unit change, removal) bump the major version and need an ADR. Keep the old topic for one iteration where practical.
4. Update firmware, Unity twins and the CHANGELOG in the same PR.

## Topics (per rover)

| Topic | Type | Real source | Sim source | Since |
| --- | --- | --- | --- | --- |
| `scan` | sensor_msgs/LaserScan | LD19 driver | Unity lidar twin | 1.0 |
| `tof/left`, `tof/right` | twinrover_interfaces/TofGrid | ESP32 | Unity ToF twin | 1.0, status 255 (no target) defined in 2.2 |
| `imu/data` | sensor_msgs/Imu | ESP32 (BNO085), published by `twinrover_base` | Unity IMU twin | 1.0. From 2.3 the orientation is required, because `tilt_guard` reads roll and pitch from it. Source named in 2.7 |
| `wheel/odom` | nav_msgs/Odometry | ESP32 encoders, integrated by `twinrover_base` | Unity wheel joints | 1.0, source named in 2.7 |
| `joint_states` | sensor_msgs/JointState | ESP32, published by `twinrover_base` ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md)) | Unity | 1.0, source named in 2.6 |
| `bumper` | std_msgs/Bool | ESP32, published by `twinrover_base`. While it's true, twist_mux's bumper lock blocks voice, Nav2 and the policy, not teleop or the RC sticks | Unity colliders | 1.0, source named in 2.7, lock added in 2.11 |
| `battery` | sensor_msgs/BatteryState | ESP32 (INA219), published by `twinrover_base`, which adds the charge from the profile's `power.battery` | Unity battery model | 1.0, source named in 2.6 |
| `e_stop` | std_msgs/Bool | ESP32 (hardware + RC), published by `twinrover_base` | Unity console | 1.0, source named in 2.7 |
| `firmware` | std_msgs/String | The ESP32 firmware's version, commit and board, from its `FIRMWARE` frame, published by `twinrover_base`. Latched (transient local), so a recording that starts later still gets it | None: the sim has no firmware | 2.8 |
| `diagnostics` | diagnostic_msgs/DiagnosticArray | Why the wheels are stopped, stalled wheels and missing sensors, from the ESP32's `HEALTH` frame, published by `twinrover_base` at 1 Hz and on each change. Under the rover's namespace, not the global `/diagnostics` | None: the sim has no firmware | 2.10 |
| `cmd_vel/rc` | geometry_msgs/TwistStamped | The RC transmitter's sticks, from `twinrover_base`, while its drive switch is on. twist_mux puts it ahead of every other source | None: the sim has no transmitter | 2.11 |
| `cmd_vel/teleop`, `cmd_vel/voice`, `cmd_vel/nav`, `cmd_vel/policy` | geometry_msgs/TwistStamped | Command sources | Same | 2.0 |
| `battery_lock` | std_msgs/Bool | `twinrover_base`: true once the pack's smoothed cell voltage falls under `cell_critical_v`, until it's back above `cell_low_v`, which takes a charge. Also true if the pack is already under `cell_low_v` when the node starts. twist_mux's battery lock then blocks voice, Nav2 and the policy, not teleop or the RC sticks | None: the sim's battery doesn't run down | 2.11 |
| `cmd_vel_mux` | geometry_msgs/TwistStamped | twist_mux output | Same | 2.0 |
| `tilt_lock` | std_msgs/Bool | `tilt_guard` from `imu/data`: true while the rover leans past its limit or the IMU is silent. twist_mux's tilt lock then blocks voice, Nav2 and the policy, not teleop or the RC sticks | Same | 2.3 |
| `cmd_vel` | geometry_msgs/TwistStamped | Collision monitor → `twinrover_base` → ESP32 | Collision monitor → Unity drive | 2.0, `twinrover_base` named in 2.6 |
| `odometry/filtered` | nav_msgs/Odometry | robot_localization | Same | 1.0 |
| `map` | nav_msgs/OccupancyGrid | slam_toolbox | Same | 1.1 |
| `initialpose` | geometry_msgs/PoseWithCovarianceStamped | An operator's pose estimate, read by slam_toolbox when the rover localizes in a saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)) | Same, or the drive scripts | 2.5 |
| `robot_description`, `tf_static` | URDF, TF | robot_state_publisher | Same | 1.0 |
| `tf` | TF | robot_state_publisher (wheels), robot_localization (`odom` → `base_footprint`), slam_toolbox (`map` → `odom`) | Same | 1.0, sources listed in 1.3 |
| `gnss/fix` | sensor_msgs/NavSatFix | GNSS driver | Unity GNSS twin | 1.0, reserved for the GNSS add-on |
| `audio/in`, `audio/out` | TBD (iteration 4) | Mic / speaker nodes | Unity text injection, spatial audio | planned |
| `ground_truth/pose` | geometry_msgs/PoseStamped | Mocap / AprilTags | Unity (`GroundTruthTwin`) | 1.0, frame and QoS defined in 2.1 |

## Global topics

| Topic | Type | Real source | Sim source | Since |
| --- | --- | --- | --- | --- |
| `/clock` | rosgraph_msgs/Clock | None (wall clock) | Unity, or the replay's recording | 1.2 |

## Fleet topics

| Topic | Type | Purpose | Since |
| --- | --- | --- | --- |
| `/fleet/poses` | twinrover_interfaces/RoverPose | Every rover's `base_footprint` in the shared `map`, with its name and circumscribed radius, from each rover's `fleet_member` at 2 Hz. A rover whose `map` → `base_footprint` is more than 2 s old (`stale_s`) publishes nothing. Each rover's costmaps mark the others from it | 2.4 |
| `/fleet/events` | twinrover_interfaces/FleetEvent | "found object", "need help", "blocked" from the rovers, and "lost contact" and "back in contact" from the coordinator | 2.4 |

Both are reliable and volatile, with a depth of 10, so a node that starts late gets no old poses or events. `/fleet/poses` only means something when every rover's `map` is the same place, so the rovers of a fleet localize in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)). Each `fleet_member` also publishes `fleet/peers` in its rover's namespace for that rover's costmaps. It's internal to the rover and not part of the contract.

## Services and actions

| Name | Type | Purpose | Since |
| --- | --- | --- | --- |
| `set_mode` | TBD (iteration 4) | autonomous, assisted, manual | planned |
| `navigate_to_pose` | nav2_msgs/action/NavigateToPose | Goals from Nav2 clients, voice, fleet. While `e_stop` is true, and for up to 2.5 s after it clears, or after the last goal it canceled in that time, `goal_guard` cancels every goal. Send a new one after that. A client that sends a series of goals must stop when one is canceled that it didn't cancel itself | 1.0, canceled on an e-stop from 2.9 |
