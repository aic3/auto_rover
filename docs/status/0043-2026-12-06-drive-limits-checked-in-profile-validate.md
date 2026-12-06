# Status review 0043: The profile validator checks the drive limits

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#94](https://github.com/aic3/auto_rover/pull/94), 2 commits of code and docs before this review, 3 files
- **Previous review:** [0042](0042-2026-12-06-sensor-poses-checked-in-profile-validate.md)

## Accomplished

- **`drive.max_speed` and `drive.max_yaw_rate` are required, and each must be a finite number above 0**, in meters per second and radians per second. `twinrover_navigation/params.py` caps Nav2's speeds at these limits, and Unity's `SkidSteer.FromProfile` already refused a bad value. Now Python refuses it too. What main did, with `twinrover_v1.yaml` and one limit changed:
  - `max_speed: -0.6` passed `validate()` and gave `max_linear_vel: -0.6` and `min_linear_vel: 0.6`.
  - `max_speed: 0` gave `max_linear_vel: 0`, so the controller couldn't drive forward.
  - `max_speed: .nan` left `max_linear_vel` at 0.5, so the cap was silently off.
  - `max_yaw_rate: "2.0"` made `params.merged()` raise `TypeError`.
- **The `mass` and `geometry` messages name text as text.** The shared `_check_positive` helper now adds "(text, not a number)", as the sensor pose and encoder checks do.

## Changes since the previous review

- The `minimal()` fixture in `test_profile.py` gains a `drive` section. The encoder cases now update it instead of replacing it.
- `test_profile.py` gains 7 tests, from 86 to 93. (Corrected in the next stage: this review first said 89 to 96.) Planted mutants in `profile.py`, counted in `test_profile.py` and all caught:
  - Dropping the drive check fails 7 tests.
  - Checking only `max_speed` fails 3.
  - Dropping the hint from `_check_positive` fails 3.
  - The reviewer added one: testing `> 0` without the finite check fails 1.
- All 5 profiles that `--check profiles` reads still pass, so the URDF, the Nav2 parameters and Unity's profile JSON don't change.
- Tests on ea424a2 in CI (run 47620242280): all 6 jobs passed. 329 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 336 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review, verdict Approve with suggestions, 2 nitpicks. Both threads are resolved, and both fixes carry into the next PR.
  - F1 (nitpick): the new drive-limit block sits between the encoder comment and the encoder check it explains.
  - F2 (nitpick): no drive case checks that `true` is refused. A mutant that lets `True` through for the drive limits passes all 93 tests. The shared helper is tested for bools through `mass` and `geometry`, so this matters only if the drive check stops using it.

## Risks

- **`validate()` doesn't check the sensor parameters past the pose**, such as the lidar's `range_min` and `range_max`, which `twinrover_navigation/params.py` copies into slam_toolbox. The Unity twins do check theirs, at load time:
  - `LidarScan` needs `samples_per_scan` of at least 2, `rate_hz` above 0, and 0 <= `range_min` < `range_max`. It's written with `<` and `<=`, so a NaN passes.
  - `TofGrid` needs `zones` of 4 or 8, `fov_deg` between 0 and 180, and `range_max` and `rate_hz` above 0.
  - `ImuModel` needs `rate_hz` and the three noise values above 0 and finite.
- **0042 got this wrong.** It said the Unity sensor twins check none of their parameters. This review corrects that line in 0042 too.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Fix the two nitpicks from this review: move the encoder comment, and add a `max_speed: true` case.
- `validate()` checks the lidar's `range_min` and `range_max` as `LidarScan` does, and refuses NaN, which `LidarScan` lets through.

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
