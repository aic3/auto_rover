# Status review 0066: the EKF takes its yaw rate from the IMU only

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#118](https://github.com/aic3/auto_rover/pull/118), 2 commits besides this review, 4 files, +33 / -4 lines
- **Previous review:** [0065](0065-2026-12-07-coupon-animations.md)

## Accomplished

- **The local EKF no longer fuses the wheel yaw rate** (issue [#112](https://github.com/aic3/auto_rover/issues/112), item 4). `config/base/ekf.yaml` keeps `wheel/odom`'s forward velocity and takes the yaw rate from `imu/data` alone. In phase C a turn in place on `clutter_s1` read 10.150 rad on `wheel/odom` against 6.861 rad by ground truth, 48 % over, while the IMU's 0.654 rad/s matched ground truth. Fusing both would have pulled Nav2's heading off during the first gate run (issue [#9](https://github.com/aic3/auto_rover/issues/9)).
- **A test keeps it that way.** `test_ekf_takes_yaw_rate_from_the_imu_only` in `tools/test_ros_config_keys.py` fails if an EKF config fuses a wheel odometry yaw rate, fuses no IMU yaw rate, or has an `imu*_config` that isn't 15 flags. It fails on `main`'s `ekf.yaml` from before this PR.
- **Not verified in the sim yet.** The first phase E gate run on the owner's PC is running on `main` without this change. The rerun after this merge measures heading drift with it.

## Changes since the previous review

- Changed: `ros2_ws/src/twinrover_bringup/config/base/ekf.yaml`, `tools/test_ros_config_keys.py`, the header comment of `unity/Packages/com.twinrover.sim/Runtime/Core/Drive/WheelOdometry.cs`, and `CHANGELOG.md`.
- Tests on 7c34ac1, the last reviewed commit, in CI: all 6 `checks` jobs passed. 436 Python tests passed and 3 skipped. The tool tests passed 112 and skipped 22. The ROS 2 job's colcon tests ran 439 with 0 failures and 2 skipped. The Core tests passed 309 and the Bridge tests 15, and the sim demo passed every scenario.
- Review: one review and one re-review, 3 findings.
  - F1 (issue, non-blocking): the `WheelOdometry.cs` header still said the EKF reads the wheel yaw rate. Fixed in 7c34ac1.
  - F2 (suggestion): with the IMU as the only yaw-rate source, gyro bias becomes heading drift, and the sim IMU has no bias. Tracked as an iteration 1 item [on #9](https://github.com/aic3/auto_rover/issues/9#issuecomment-7473049922): measure the BNO085's yaw drift at rest alongside the slip.
  - F3 (nitpick): a short `imu0_config` raised an `IndexError` in the new test. Fixed in 7c34ac1.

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

1. Finish the first phase E gate run on the owner's PC, at `main` before this PR, and record where Nav2 fails.
2. Rerun the six iteration-0 courses once this PR and the `DriveTwin.ForceLimit` fix for #112 item 1 are on `main`, and compare the heading drift against ground truth.
3. Fix what the gate run turns up, then record the measured gate numbers on #9 and in the CHANGELOG.

## Risks and open questions

- The real rover's gyro bias isn't modeled in the sim, so the sim can't show the heading drift this change could cause at rest (F2).
- Until #112 item 1 merges, a Nav2 run that clips a post can flip the sim rover. The sim wheels make it 0.302 m wide against the 0.238 m footprint, so it clips more often than the real rover would.
