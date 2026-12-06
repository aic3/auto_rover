# Status review 0052: five ways wording and bringup timing

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#103](https://github.com/aic3/auto_rover/pull/103), 1 commit of comments and docs before this review, 2 files
- **Previous review:** [0051](0051-2026-12-06-tof-imu-and-bumper-params-checked.md)

## Accomplished

- **F4 and F5 from the PR 102 review are fixed.** `_check_optional_params()`'s docstring and the PR 102 CHANGELOG entry now say our check is stricter than Unity's in five ways, since each lists five. The `OPTIONAL_PARAMS` comment says Unity refuses a value that isn't a finite number above 0. The reviewer checked that against `TofSettings`, `ImuSettings` and `BumperTwin` with its `PeriodicSchedule`.
- **gdb doesn't slow the bringup step.** We answered 0051's question from CI runs we already had. Each commit on main ran CI twice, once for the push to `main` and once for the same commit on the work branch, which gives two samples per commit. The two runs of one commit differ by up to 21 s. With gdb, at ac71b3b, the "Launch bringup for each profile" step took 211 s and 232 s. Without it, at e0012e1, it took 231 s and 244 s. `twinrover_v1`'s own checks took 21 s in both runs with gdb, and 24 s and 23 s without.
- **The step grew at two earlier PRs instead.** It took 181 s and 190 s at 6977704 (#95), then 208 to 213 s from 926eb42 (#97) through 41ce9e2 (#99). The mean rose about 30 s at e0012e1 (#100), from 207.5 s to 237.5 s, when the EKF joined the crash check.

## Changes since the previous review

- Code: comments and a docstring only. No tests changed.
- Tests on 21bf849 in CI (run 47649768236): all 6 jobs passed. 396 Python tests passed and 3 skipped, 86 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, and 6 coupon tests passed in the `cad` job. The ROS 2 build job ran 403 tests with 2 skipped and 0 failures, then passed bringup in 243 s. gdb started the EKF 2 times on each of the 4 profiles, and no crash warning was printed.
- Review: one review, 2 findings, both optional.
  - F1 (nitpick): "five ways, as we are for the lidar" can read as five ways for the lidar too, which lists three. Carried into the next PR, for the docstring and the CHANGELOG.
  - F2 (nitpick): the PR description said each commit has two ros2-build jobs without saying why, and gave about 25 s for #100 where the means show about 30 s. Fixed in the PR description.
- The reviewer found two pre-existing issues in the Unity package, outside this PR. `BumperTwin.Init` lets an infinite `rate_hz` through, so `PeriodicSchedule` refuses it with an `ArgumentOutOfRangeException` that doesn't name the sensor. And `_check_lidar_params()`'s docstring says Unity lets a NaN or infinite rate through, but `LidarTwin`'s `PeriodicSchedule` refuses both.

## Risks

- **The bringup step now takes 211 to 244 s**, against 181 to 201 s before #97. That's well inside its 10-minute timeout. gdb isn't the cause, so turning it off wouldn't help.
- **No EKF crash has been caught under gdb yet.**
- **The `bt_navigator` hang fix from PR 98 isn't proven by repeat CI runs yet.** The smoke test passed on all 4 profiles again.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. [aic3/auto_rover#85](https://github.com/aic3/auto_rover/pull/85), from another session, is still open for the drive twin's force limit. Every other open iteration 0 item needs the Unity editor, a printer or the rover.

## Next

- Carry F1's wording into `profile.py` and the CHANGELOG.
- Give `BumperTwin` its own check for an infinite `rate_hz`, and fix the lidar docstring's note on NaN and infinite rates. These don't touch `DriveTwin.cs`, so they stay clear of #85.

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
