# Status review 0036: Course poses and walls must lie inside the bounds, and the course size is limited

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#87](https://github.com/aic3/auto_rover/pull/87), 3 commits of code and docs before this review, 4 files
- **Previous review:** [0035](0035-2026-12-06-course-field-values.md)

## Accomplished

- **`course.validate` refuses three more kinds of bad course.** A start, goal or wall end outside the bounds, a bounds axis that spans more than 100 m, and a `name` that isn't a non-empty string. On main, a start at `x: 1e308`, a wall from `x0: -10**308`, or bounds of `[0, 1e308]` passed `validate` and then made `check_clearance` raise `OverflowError`. Each now gives a `CourseError` that names the entry and field.

## Changes since the previous review

- `ros2_ws/src/twinrover_eval/twinrover_eval/course.py` gains `MAX_SPAN` (100 m) and a `_check_inside` helper that poses and wall ends share. A point is compared only with bounds that passed their own checks, and only once its own fields are numbers, so one problem gives one message. The span is compared exactly and converted to a float only for the message, where a span too big for a float shows as "inf". `name` must be a non-empty string, as Unity's `Course.cs` already requires.
- The comment on `MAX_SPAN` gives the reviewer's timings for `check_clearance` on one room with 4 walls and 10 posts: 0.2 s at 10 m, 5.1 s at 50 m, and 22.3 s with 656 MB at 100 m. The committed iteration-0 courses span at most 8.9 m, and the generator makes at most 10 m.
- `test_course.py` gains 17 tests: 13 cases in `test_validation_names_the_problem`, one where a pose on the edge and a 100 m span pass, two where bad bounds don't add an "outside" error, and one where a missing name is reported once. The 6 committed courses still pass, and the reviewer's sweep of generator seeds 1 to 60 for each kind found none the new checks refuse.
- An extra blank line in `test_lifecycle_up.py` is gone (PR 84 review F5).
- Tests on b1d03ad in CI (run 47606273608): all 6 jobs passed. 236 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 214 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 243 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and two re-reviews, 8 findings, all resolved.
  - F1 (blocking): two huge int bounds made the span message raise `OverflowError` inside `validate`. Fixed in d96a10d by computing the span in floats.
  - F7 (blocking): that fix rounded away the difference between large ints, so `[10**20, 10**20 + 1000]` passed as 0 m and a 1e9 m span near 1e308 hung `check_clearance`. Fixed in b1d03ad by comparing the exact span. This is the one regression the review loop caught in its own fixes.
  - F2 (issue): wall ends weren't checked against the bounds and could overflow `check_clearance`. Fixed.
  - F3 (issue): the docs said the courses span at most 6 m. They span up to 8.9 m. Fixed.
  - F4 (suggestion): put the grid's cost next to `MAX_SPAN`. Done.
  - F5 (suggestion): Unity's `Course.cs` doesn't check the span or that poses and walls lie inside the bounds. Noted in the CHANGELOG and left for the next PR.
  - F6 and F8 (nitpicks): three guards had no test that needed them. Each now has one.

## Risks

- **Python and Unity disagree on these checks.** A hand-written course with a pose outside the bounds, or a span over 100 m, loads in the sim and then fails the gate runner's `load`. Every course goes through `generate` today, so none in the repo does this.
- **Bounds far from the origin still give a wrong answer.** `[10**20, 10**20 + 50]`, or a mix like `[10**20 - 1000, 1e20]`, passes `validate`, and `check_clearance` then wrongly says the start is too close, because floats there can't hold a 5 cm step. It doesn't raise or hang. A limit on each bound's size would fix it.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Limit each bound's size in `course.py`, and add the span, inside-the-bounds and size checks to Unity's `Course.cs`, so both readers accept the same courses.
- `validate()` in `profile.py` checks the shape of `mass`.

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
