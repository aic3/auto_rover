# Status review 0027: The Unity encoder twin

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#76](https://github.com/aic3/auto_rover/pull/76), 2 commits of code, tests and docs before this review, 9 files
- **Previous review:** [0026](0026-2026-12-05-wheel-odometry-core.md)

## Accomplished

- **The sim publishes wheel odometry and wheel joints.** `RoverRig` adds `EncoderTwin` next to `DriveTwin`. Each physics step it reads the four wheel joints' `jointPosition`, times `RoverRig.wheelSign`, and `WheelOdometry` from [PR 75](https://github.com/aic3/auto_rover/pull/75) turns them into `wheel/odom` and `joint_states`. That's about 50 Hz at the default physics rate. The EKF now has wheel odometry in the sim, and robot_state_publisher has the wheel joints.
- **All four sensor twins have code.** Lidar, ToF, IMU and encoders each have a twin. The iteration 0 item stays open until the first Unity run checks them ([aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60)).
- **A first-run check that can't mislead.** `unity/README.md` step 12 drives 1 m at 0.1 m/s with `ros2 topic pub` and expects about 20 rad on each joint. At that speed a sign error reads about -20 and a degree mix-up about 1150. At the keyboard teleop's 0.5 m/s, a degree mix-up would have read about -111 and looked like a sign error (F1).

## Changes since the previous review

- New `Runtime/Robot/EncoderTwin.cs`. It gets the wheels in `WheelOdometry.JointNames` order from `RoverRig`, checks each one's authored `jointType` is `RevoluteJoint`, and publishes both topics with `Qos.Default`.
- `MessageMap` maps `OdometryMsg` and `JointStateMsg` to the connector's `nav_msgs/Odometry` and `sensor_msgs/JointState`. The compile check builds those two connector classes, and the `ArticulationBody` stub gains `jointPosition`, `jointType`, `ArticulationReducedSpace` and `ArticulationJointType`.
- `unity/README.md`: new step 12, so the Newtonsoft and `.meta` steps are now 13 and 14. Step 3 names `EncoderTwin`, and the layout lists it under `Runtime/Robot`.
- Carry-over from the PR 75 review, F5: `RejectsAStdThatIsntAbove0` covers the standard deviation checks, and the helper is named `PositiveFinite`.
- Tests on 20c14d9 in CI (run 47586400066): all 6 jobs passed. 214 dotnet tests passed (1 new), 164 Python tests passed and 3 skipped, 51 tool tests passed and 5 skipped, 6 coupon tests passed in the `cad` job, the compile check built with 0 warnings and 0 errors, and the ROS 2 build job ran 171 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and one re-review, 3 findings.
  - F1: step 12's degree check aliased at normal driving speeds and pointed the tester at `wheelSign`, which also reverses the drive. Step 12 now drives at 0.1 m/s and says to leave `wheelSign` alone for an encoder-only sign error.
  - F2 (question): `jointPosition.dofCount` might not be valid in `RoverRig.Awake`, before the articulation joins the physics scene, and a 0 would turn the twin off on every run. The twin checks the authored `jointType` instead, and step 12 names its error.
  - F3: step 3 didn't name `EncoderTwin`. It does now.

## Risks

- **Nothing has run in Unity.** That `jointPosition` is in rad, that forward is positive with `wheelSign`, and that the URDF Importer makes the wheel joints `RevoluteJoint` all come from Unity's API as we know it. The reviewer couldn't reach docs.unity3d.com to check. Step 12 is built to show each of these.
- **Step 12 logs a warning once a second.** `DriveTwin.OnCommand` warns for every verdict other than `Use`, so step 12's zero-stamp command logs `cmd_vel: UseZeroStamp`, though the rover still drives. A tester might take it for a failure.
- The yaw rate from the geometric track reads high on a skid-steer rover. Step 12 compares it with `ground_truth/pose` after a full turn, and iteration 1 measures the effective track.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. Step 12 joins the run's checklist after this merges. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Add step 12 to [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60) and the runbook.
- Warn in `DriveTwin` only for dropped commands, so a zero stamp doesn't log a warning.
- A Bridge round-trip test for `MessageMap`, so a swapped argument fails.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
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
- [x] If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too (it did in run 47577188645)
- [ ] Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- [ ] MCAP recording with metadata; Foxglove layout
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

#### Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches
- [ ] `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
- [ ] Check whether the VL53L5CX reports distance along each zone's ray or perpendicular to the sensor: point it square at a flat wall and compare the corner and middle zones. The ToF twin reports along the ray.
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
