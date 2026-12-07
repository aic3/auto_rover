# Status review 0067: Fix the rover flipping in DriveTwin and close out issue 112

- **Date:** 2026-12-07
- **Stage:** [PR 119](https://github.com/aic3/auto_rover/pull/119), 6 commits before this review, 9 files, +237 / -15 lines
- **Previous review:** [0066](0066-2026-12-07-ekf-imu-yaw-rate.md)

## Accomplished

- **The sim rover no longer flips against an obstacle (#112, item 1).** `DriveTwin.ForceLimit` drops from 4 to 0.25 N·m per wheel. A CI sweep on `clutter_s1` pushed the rover into a wall at 0.3 m/s at six caps. It went over backward at 0.4 N·m (up axis −0.29 after 0.80 s), stayed upright at 0.3 N·m and below, and couldn't turn in place at 0.15 N·m and below. From 0.2 to 0.4 N·m it drove at 0.509 m/s when told 0.5 and turned at 0.65 rad/s when told 1.0, the same as at 4 N·m. 0.25 N·m is the middle of that window.
- **The bumper is retested (#112, item 2).** The new Play mode test `RoverPushingIntoAWallStaysUprightAndPressesTheBumper` builds a wall 0.30 m ahead, pushes for 4 s, and checks the rover reached it, stayed above 0.85 on its up axis, ended upright and pressed `BumperTwin.Touching` the whole time it pushed.
- **No creep at a target of 0 (#112, item 3).** A wheel whose target is 0 is held at its angle once it turns slower than 0.05 rad/s, as the TB6612 brakes at 0. `RoverHoldsStillWithNoCommand` checks the rover moves less than 1 mm in 10 s. Before, it crept about 3 mm in that time.
- **The lower cap still drives.** `RoverStillDrivesAndTurnsInPlace` checks at least 0.45 m/s when told 0.5 and 0.5 rad/s when told 1.0.
- **Wheel colliders on the rover's layer (#112, item 9).** Each wheel's sphere is now a child on the importer collider's layer, Ignore Raycast in `Course`.
- **URDF Importer pinned (#112, item 5)** to commit 90f353e in `manifest.json`, the one the lock already held.
- `DriveTwin.Command(linear, angular)` drives without ROS, through the same stale check as a real `cmd_vel`.
- All 5 Play mode tests passed in the `unity` job on 0f0aab6 (job 146428769440). The other six jobs passed on the merge f253edf.

## Changes since the previous review

- #112's other items: item 4 (EKF yaw from the IMU only) merged in PR 118, items 6 and 7 in PR 114. Item 8 needs no change, since the smoke test runs in the editor and player builds are blocked on the owner's PC.
- The `unity` workflow prints a failed test's message, so a failure shows in the log without the artifact.
- Review findings: F1 (wall test failed at 0.4 N·m) fixed by the sweep and the 0.25 N·m cap. F2 (no drive check) fixed with the new test. F3 (weight 32 N, not 27 N), F4 (print failures), F7 (changelog hedge) and F8 (an unsourced stall torque range in a comment) fixed. F5 (move the hold into Core) and F6 (stall torque in the profile) are deferred to [#121](https://github.com/aic3/auto_rover/issues/121).

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 7 | 5 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

### Roadmap changes since the previous review

- No checklist items changed.

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [x] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [x] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [x] Import the URDF generated from `twinrover_v1.yaml`
- [x] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [x] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

#### Iteration 1 — Rolling chassis

- [ ] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA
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

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [ ] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`
- [ ] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

1. Rerun the phase E gate on the owner's PC with this PR and PR 118 on `main`, and record where Nav2 fails (#9).
2. Fix what the gate run turns up, then record the gate numbers on #9 and in the CHANGELOG.
3. In iteration 1, measure the gearmotor's stall torque and put it in the profile (#121).

## Risks and open questions

- The safe window is narrow: 0.2 to 0.3 N·m in the sim. The real gearmotor's stall torque is unmeasured. If it's above 0.3 N·m, the real rover may go over backward against an obstacle the same way.
- The sweep and tests used one wall on `clutter_s1` at 0.3 m/s. A faster hit or a lower obstacle could still flip the rover.
- The sim wheels still make the rover 0.302 m wide against the 0.238 m footprint, so it clips more than the real rover would.
