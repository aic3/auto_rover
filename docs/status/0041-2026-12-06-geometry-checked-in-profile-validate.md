# Status review 0041: The profile validator checks every geometry value the URDF reads

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#92](https://github.com/aic3/auto_rover/pull/92), 2 commits of code and docs before this review, 3 files
- **Previous review:** [0040](0040-2026-12-06-mass-checked-in-profile-validate.md)

## Accomplished

- **Each geometry value must be a finite number of meters above 0.** That covers `wheel_radius`, `wheel_width`, `wheelbase`, `track`, `ground_clearance`, `lid_thickness`, the 3 `tub` sizes and the 4 `shell` sizes, `z_bottom` included. `tub` and `shell` must be mappings. Before, the top-level keys only had to exist, and `ground_clearance` and `shell.z_bottom` weren't required, though `chassis.xacro` reads both. What main did, with `twinrover_v1.yaml` resolved and one value changed:
  - `track: -0.202` passed `--check`. xacro put `front_left_wheel_joint` at y -0.101, on the right, and `footprint()` gave a width of 0.16 m instead of 0.238 m.
  - `tub.height: 0` rendered `<box size="0.19 0.16 0"/>`.
  - `wheel_radius: "0.05"` rendered, because xacro reads the text as a number, but `footprint()` raised `TypeError`.
  - `ground_clearance: null` failed with a `TypeError` inside xacro.
- **Two checks compare values that are each fine alone.** Once every value passes, the shell's top, `shell.z_bottom + shell.height`, must be above `ground_clearance`. `chassis.xacro` sizes the body's collision box and inertia by the difference, and a `ground_clearance` of 0.2 gave a box -0.078 m tall. `track` must also be above `wheel_width`, or the left and right wheels overlap.

## Changes since the previous review

- `mass` and `geometry` share one helper, `_check_positive`, with the unit in its message.
- `test_profile.py` gains 16 tests: 14 cases in `test_validation_names_the_problem`, `test_a_box_that_isnt_a_mapping_gets_one_error` and `test_the_fit_checks_wait_for_each_value_to_pass`. The fixture `minimal()` gains `ground_clearance` and `shell.z_bottom`.
- Planted mutants in `profile.py`, all caught:
  - Dropping the value check in `_check_positive` fails 13 tests.
  - Skipping the box sizes fails 5.
  - Dropping the shell fit check fails 2, and dropping the track fit check fails 1.
  - `>=` in place of `>` fails 1 in either fit check.
  - Running the fit checks when a value is already bad fails 8.
- All 5 profiles that `--check profiles` reads still pass, so the URDF and Unity's profile JSON don't change.
- Tests on 644966c in CI (run 47616791909): all 6 jobs passed. 313 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 320 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and one re-review, 3 findings, all resolved.
  - F1 (issue): `ground_clearance: 0.2` still passed and rendered a negative collision box. Fixed in 644966c with the shell fit check, and the track check alongside it.
  - F2 (suggestion): the `mass` loop and the new `_check_length` were the same code with a different unit. Fixed in 644966c with `_check_positive`.
  - F3 (issue): after the fix commit, three mutant counts in the PR body were stale. Fixed in the body to 13, 5 and 2.

## Risks

- **Sensor poses aren't checked for values.** `xyz` and `rpy` must be lists of 3, but nothing checks that the items are numbers, and `twinrover_navigation/params.py` reads `xyz[2]` directly.
- **Other cross-value fits aren't checked.** For example, the tub could be wider than the shell, or the wheels could reach into the tub. Nothing we render goes negative from those, so we left them.
- **Unity reads geometry but nothing checks it there.** The Unity package reads the profile JSON that `profile.py` writes, after `validate()`, so it only sees values that passed.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- `validate()` checks that each sensor's `xyz` and `rpy` items are finite numbers.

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
