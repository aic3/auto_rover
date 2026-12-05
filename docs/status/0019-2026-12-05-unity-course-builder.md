# Status review 0019: Building the test courses in Unity

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#68](https://github.com/aic3/auto_rover/pull/68), 4 commits (3 of code, tests and docs, and this review), 15 files, +262 and -17 lines before this review
- **Previous review:** [0018](0018-2026-12-05-course-reader.md)

## Accomplished

- **Unity builds a course.** `Runtime/World/WorldBuilder.cs` reads `<courseFolder>/<courseName>.json` from the courses committed in `ros2_ws` (or a `TextAsset`), builds a floor 1 m past the bounds, a box for each wall and box obstacle, and a cylinder with a convex mesh collider for each cylinder obstacle. It marks course solids with `CourseSolid`, for the bumper twin, and teleports the rover's root articulation to the start pose. With [0018](0018-2026-12-05-course-reader.md)'s reader, this is the code for the iteration 0 item "Unity builds the seeded worlds from the course files". We'll tick it once it has run in Unity.
- **The sim publishes ground truth.** `GroundTruthTwin` publishes `ground_truth/pose` at 30 Hz on a `PeriodicSchedule`: the pose of `base_footprint` in frame `world`, the course frame. It stops with an error if the rover has no `base_footprint` link, so it never publishes a pose that doesn't move. The bridge maps `PoseStamped`.
- **Contract 2.1.** `ground_truth/pose` had been in the topic table since 1.0 with no frame or QoS, which status review [0001](0001-2026-12-03-iteration-0-courses-gate-ci.md) (F5) left to the sim bridge. The contract now gives frame `world` and sensor-data QoS, which is what the gate runner already reads.
- **Block sizes convert in one place.** `RosFrames.SizeToUnity` turns a size into a Unity scale. A test builds a box at yaws 0.3, 1.2 and -2.5 rad the way `WorldBuilder` does, and checks its length, width and height in ROS axes. The reviewer broke the conversion 9 ways, and each break fails all 3 cases.
- **The first-run checklist has a course step.** Step 8 of `unity/README.md` builds `clutter_s1` and checks the ground-truth pose against the course's start.

## Changes since the previous review

- New: `Runtime/World` (`WorldBuilder.cs`, `GroundTruthTwin.cs`, the asmdef) and its compile-check project. `PoseStampedMsg` in `Core/Messages.cs`.
- `RoverRig.FindLink` replaces the copies in `SensorRig` and `GroundTruthTwin`.
- `docs/ros2-contract.md` is at version 2.1, with a ground-truth rule. The `twinrover_eval` README points to `WorldBuilder`.
- Tests on f573851 in CI (run 47564484981): 158 Python tests passed and 3 skipped, 46 tool tests passed, 133 dotnet tests passed, the compile check built with 0 warnings and 0 errors, and the ROS 2 build job's tests passed (88, 35, 27 with 2 skipped, 6 and 3).
- Review: one review and one re-review, 5 findings. The re-review approved f573851.
  - F1: the size conversion was written by hand outside `RosFrames`, with no test. It's `RosFrames.SizeToUnity` now, with the yawed-box test.
  - F2: without a `base_footprint` link, ground truth fell back to the rig root, which doesn't move. It logs and stops instead.
  - F3: a copied `FindLink`. It's on `RoverRig` now.
  - F4: an execution-order comment was wrong, and a bad course name gave two errors. Both fixed.
  - F5: a built player can't reach `ros2_ws` by relative path, and a headless run can't pick the course. Deferred to the headless Unity smoke test: read `-course` and `-courseFolder` from the command line.

## Risks

- Nothing in `Runtime/World` has run in Unity. Step 8 of the checklist is the first test of the floor, the solids and the start pose.
- A built player can't read the courses by relative path, and the course is picked in the Inspector only (F5). Both need settling before a headless gate run.
- `GroundTruthTwin` publishes at most once per physics step, like every `PeriodicSchedule` twin. At the default 0.02 s step that's well above its 30 Hz.

## Blocked on the owner

Step 8 of the first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), can start once this merges. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 0 | 8 |
| Iteration 3 — Near-field safety | 0 | 4 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- Import the URDF generated from `twinrover_v1.yaml`
- Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print tolerance coupons in PLA and TPU; record offsets in the profile
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

### Roadmap changes since the previous review

- No checklist items changed.

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [ ] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [ ] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [ ] Import the URDF generated from `twinrover_v1.yaml`
- [ ] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [ ] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print tolerance coupons in PLA and TPU; record offsets in the profile
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

#### Iteration 1 — Rolling chassis

- [ ] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19; P06 tires in TPU
- [ ] Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, micro-ROS
- [ ] `twinrover_base` package: micro-ROS agent, joint_states, battery
- [ ] Measure command latency over Wi-Fi and set the stale-command limit `drive.cmd_max_age_s` in the profile (proposed 0.3 s, [ADR 0007](adr/0007-stamped-velocity-commands.md))
- [ ] Set the firmware watchdog timeout as `drive.cmd_timeout_s` in the profile and read it in the Unity drive twin (proposed 0.5 s, `DriveCommand.DefaultArrivalTimeout`), along with measured wheel drive damping and force limit
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- [ ] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [ ] Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract
- [ ] Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921). `lifecycle_up.sh` stays for the collision monitor
- [ ] If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too
- [ ] Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- [ ] MCAP recording with metadata; Foxglove layout
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

#### Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches
- [ ] `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
- [ ] Curb detection from the lower ToF row
- [ ] Unity Hybrid mode with virtual obstacles

#### Iteration 4 — Voice, remote, shell

- [ ] Print P07 shell, P08 fenders, P14–P17, P21 latches, P23 light pipe
- [ ] `twinrover_voice`: wake word, speech-to-text, grammar, TTS, earcons
- [ ] `twinrover_teleop`: gamepad, web panel, mode service
- [ ] Light pipe shows mode; control changes announced

#### Iteration 5 — Learned policy

- [ ] Randomization ranges from measured system-ID values
- [ ] Train with ML-Agents; export ONNX; `twinrover_policy` node
- [ ] Evaluate on held-out worlds and real courses against Nav2

#### Iteration 6 — Second rover, fleet

- [ ] Write a variant profile; print and build the second rover
- [ ] `rmw_zenoh` with routers; namespaces from profiles
- [ ] Decide how the rovers share one `map` frame: localize in one saved map, or merge the rovers' maps ([ADR 0006](adr/0006-per-rover-tf-topics.md))
- [ ] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events`
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

#### Iteration 7 — Outdoor

- [ ] Enclosed printer; ASA tolerance coupon
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [ ] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`
- [ ] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $250, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>
