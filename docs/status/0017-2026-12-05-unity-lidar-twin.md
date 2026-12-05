# Status review 0017: The Unity lidar twin and the sensor rig

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#66](https://github.com/aic3/auto_rover/pull/66), 5 commits (3 of code, tests and docs, a merge from `main`, and this review), 13 files, +499 and -7 lines before this review
- **Previous review:** [0016](0016-2026-12-05-rviz-description-launch.md)

## Accomplished

- **The lidar twin.** `LidarTwin` casts one ray per sample in the `lidar_link` plane and publishes `<ns>/scan` with sensor-data QoS. The bridge publishes it reliable, which best-effort subscribers still receive.
- **Scan building is tested without Unity.** `Core/Sensors/LidarScan.cs` builds the `LaserScan` from the profile: 450 samples counterclockwise from -pi, 10 Hz, 0.02 to 12 m, Gaussian noise with a 0.010 m spread, seeded so runs repeat. Per REP 117, no hit reads +Inf, a hit closer than `range_min` reads -Inf, and a masked ray reads NaN. The reviewer's 8 one-line breaks of this file each fail at least one test.
- **Scans come at `rate_hz`.** The first version rescheduled from the current step in `float`, which the reviewer's model put at 9.3 to 9.7 Hz. `Core/PeriodicSchedule.cs` keeps a fixed grid in double instead. Tests count 6000 ± 1 scans over 600 s at fixed steps of 0.02 s, 1/60 s and 0.03 s, and every mutation the reviewer tried now fails a test. The ToF and IMU twins can reuse it.
- **`SensorRig` adds the twins.** It adds a twin for each enabled sensor in the profile, reuses one already on the link, and logs the sensor types that have no twin yet. A `LidarTwin` with no `Init` logs once instead of staying silent.
- **`masked_angles_deg` is defined.** Each entry is a `[from, to]` arc in degrees, counterclockwise from `from` to `to`, so `[-10, 10]` masks 20° across the front. The list is still empty until the hood is built.
- **The first-run checklist has a lidar step.** Step 7 of `unity/README.md` switches to `twinrover_v1`, adds `SensorRig`, and checks the rate and the scan in RViz.

## Changes since the previous review

- New: `Runtime/Core/Sensors/LidarScan.cs`, `Runtime/Core/PeriodicSchedule.cs`, `Runtime/Sensors` (`LidarTwin.cs`, `SensorRig.cs`, the asmdef), its compile-check project, `LidarTests.cs` and `PeriodicScheduleTests.cs`.
- `RoverRig` exposes its bridge for `SensorRig`.
- `docs/iterations.md` has a new iteration 2 item: check that the LD19 driver publishes the same scan layout as the twin.
- Tests on 8bb3ab1 in CI (run 47559551675): 158 Python tests passed and 3 skipped, 46 tool tests passed, 103 dotnet tests passed, the compile check built with 0 warnings, and the ROS 2 build job's tests passed (88, 27 with 2 skipped, and 6).
- Review: one review and two re-reviews, 11 findings. Re-review 2 approved 8bb3ab1.
  - F1 (blocking): the tests missed 8 one-line breaks of `LidarScan.cs`. New tests cover the header, angle and range fields, every profile param, bad params, and an arc across straight ahead.
  - F2: a comment named the wrong wrap case. Fixed.
  - F3: scans came at 9.3 to 9.7 Hz. `PeriodicSchedule` fixes it.
  - F4: a hand-placed `LidarTwin` did nothing. `SensorRig` reuses it, and it logs without `Init`.
  - F5: the arc direction in `base.yaml` is now exact.
  - F6: we haven't checked the LD19 driver's scan layout. It's an iteration 2 item.
  - F7: README wording.
  - F8: four `PeriodicSchedule` mutations passed the tests. New tests catch each one.
  - F9 and F10: a test comment, a test file of its own, and the PR description's test counts.
  - F11: a nitpick that the CHANGELOG says 20 new dotnet tests, not 24. The course reader PR corrects it, since it edits the CHANGELOG next.

## Risks

- Nothing in `Runtime/Sensors` has run in Unity. A mirrored scan or a wrong layer mask only shows there, in step 7 of the checklist.
- The twin casts every ray at once, while the LD19 sweeps over 0.1 s. That's fine below about 1 m/s and 2 rad/s, but the scan doesn't skew with motion as the real one will.
- The LD19 driver's `angle_min`, direction and sample count aren't checked. If they differ, a replay or any code indexing `ranges` by position differs between sim and rover.
- `PeriodicSchedule` fires at most once per physics step. A twin whose rate is above the physics rate, such as a 100 Hz IMU with a 0.02 s step, would publish at 50 Hz. The IMU twin needs to handle that.

## Blocked on the owner

The lidar step of the first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), can start once this merges. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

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

- Added to Iteration 2 — Lidar autonomy: Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract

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
