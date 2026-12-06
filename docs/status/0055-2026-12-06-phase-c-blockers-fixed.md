# Status review 0055: phase C blockers fixed, drive force limit still to raise

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#85](https://github.com/aic3/auto_rover/pull/85), 2 commits of code, tests and docs besides this review, 8 files, +135 / -10 lines. The branch also has merges from `main` that only touched `CHANGELOG.md`.
- **Previous review:** [0054](0054-2026-12-06-lidar-noise-and-masked-angles-checked.md)

## Accomplished

- **The EKF publishes `odom` to `base_footprint`.** `config/base/ekf.yaml` sets `base_link_frame_output: base_footprint`. robot_localization 3.11 on Lyrical defaults it to `base_link`, so `base_link` had two parents and the collision monitor stopped every command. A new test in `tools/test_ros_config_keys.py` checks that every config with `base_link_frame` sets `base_link_frame_output` to the same frame. On the owner's PC, at 842bd3f, transform failures went from 157 to 0. Teleop at 0.5 m/s on `twinrover_v1` drove 3.26 m, and the collision monitor stopped the rover with 0.169 m of lidar range left.
- **Ground truth reads the moving `base_link`.** `GroundTruthTwin` steps one wheel radius down `base_link`'s z axis to `base_footprint`, with the new `GroundTruth.FootprintPosition` in Core. The importer had left `base_footprint` as a static GameObject, so it read (0, 0, yaw 0). On the owner's PC, `ground_truth/pose` read (0.616, 2.640, yaw -0.001) at the `clutter_s1` start of (0.6, 2.64, 0). The scan matched the course with a median error of 0.006 m. Two dotnet tests cover the level and pitched cases, and `test_footprint_joint.py` checks that `chassis.xacro` keeps the offset this assumes.
- **Wheel damping goes from 0.05 to 2.0 N·m per rad/s, which only partly fixes the drive.** On the chassis profile, 0.1 m/s now moves the rover at 0.08 to 0.09 m/s. At 0.5 m/s the wheels reach about 450 of 573 deg/s, up from 380, and the rover stops in 0.44 s, down from 0.54 s. It still can't turn in place, and `twinrover_v1` doesn't move at 0.1 m/s. The 1 N·m `ForceLimit` is now the cap. The owner chose to merge this stage and raise the force limit in the next one.

## Changes since the previous review

- Tests on the reviewed commit ed6461b in CI (run 47603131889): all 6 jobs passed. 201 Python tests passed and 3 skipped, 78 tool tests passed and 5 skipped, 216 dotnet Core tests and 15 Bridge tests passed, and 6 coupon tests passed. The ROS 2 build job ran 206 tests with 2 skipped and 0 failures, then passed bringup.
- Tests on 3b2bcec, the last merge from `main` before this review (run 47660239424): all 6 jobs passed. 421 Python tests passed and 3 skipped, 94 tool tests passed and 5 skipped, 309 dotnet Core tests and 15 Bridge tests passed, and the ROS 2 build job ran 426 tests with 2 skipped and 0 failures.
- The owner ran phase C on the Unity editor at 842bd3f ([comment](https://github.com/aic3/auto_rover/pull/85#issuecomment-7450796040)). The numbers above come from that run.
- Review: one review and one re-review, 1 finding.
  - F1 (suggestion): nothing checked the `base_footprint_joint` offset that `GroundTruth` assumes. Fixed in ed6461b with `test_footprint_joint.py`. The reviewer changed `chassis.xacro` three ways, and the test failed each time.
- While the PR was open, every merge to `main` added a line at the top of the CHANGELOG, so the branch took 19 merges from `main` to keep up. Each one only kept both sides' CHANGELOG entries.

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

## Next up

- Raise the drive twin's force limit. The owner's run asks for more than 1 N·m: a 2 rad/s error at damping 2.0 asks for 4 N·m. Either raise `ForceLimit`, or take a stall torque from the profile. Then rerun phase C on the owner's PC: turn in place at 1.0 rad/s, start `twinrover_v1` at 0.1 m/s, and check the arc at 0.3 m/s and 1.0 rad/s.
- Find why the wheels creep at 13 to 22 deg/s with a target of 0. The wheels' convex mesh colliders may add rolling drag too.

## Risks and open questions

- **The drive twin can't yet turn in place or start the heavier profile slowly.** Anything that needs those in the sim, such as the first gate run, waits on the force limit fix.
- **The damping and force limit are placeholders.** Iteration 1 measures the gearmotor and replaces them.
- **The EKF and ground truth fixes are verified only at 842bd3f.** The later commits on this branch are a Python test and CHANGELOG merges, so they shouldn't change the Unity result.
