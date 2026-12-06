# Status review 0037: Course bounds stay within 1000 m of the origin, and Unity checks courses the same way

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#88](https://github.com/aic3/auto_rover/pull/88), 2 commits of code and docs before this review, 5 files
- **Previous review:** [0036](0036-2026-12-06-course-bounds-and-name.md)

## Accomplished

- **`course.validate` refuses bounds more than 1000 m from the origin.** On main, an empty 6 m room at `x: [1e20, 1e20 + 6]` passed `validate`, and then `check_clearance` said the start was too close to something, because floats near 1e20 are 16384 apart. Rooms out to 1e15 m still worked, so the 1000 m limit leaves a wide margin. The generator puts every course inside [0, 10] m.
- **Unity's `Course.cs` makes the same value checks as `validate`.** Each bound must be within 1000 m of the origin, each axis can span at most 100 m, and the start, goals and wall ends must lie inside the bounds, edges included. A hand-written course with a pose outside the bounds, or a 120 m span, no longer loads in the sim and then fails the gate runner's `load`.

## Changes since the previous review

- `ros2_ws/src/twinrover_eval/twinrover_eval/course.py` gains `MAX_COORD` (1000 m). Each bound is checked against it before the span, so the span is at most 2000 m and the exact-int span code from PR 87 is gone.
- `unity/Packages/com.twinrover.sim/Runtime/Core/World/Course.cs` gains `MaxSpan` and `MaxCoord`, checks them in `Range`, and checks wall ends and poses against the bounds.
- Both readers print a refused value in full, with `repr` in Python and `"R"` in C#. Before, bounds of `[-1000.0001, -999]` printed as `[-1000, -999]`.
- `test_course.py` gains 5 tests and has 5 changed. `WorldTests.cs` gains 12. One of them runs `check_clearance` on a room at the 1000 m limit, and one checks that a 400-digit integer gives a `CourseException` in C#. The new tests caught 8 planted mutants in `Course.cs` and 4 in `course.py`.
- Tests on ee497bd in CI (run 47608467541): all 6 jobs passed. 241 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 226 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 248 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and one re-review, 6 findings. None was blocking.
  - F1 (issue): the CHANGELOG said the sim now refuses every course the gate runner refuses. Newtonsoft still accepts comments, trailing commas, single quotes and a BOM, which Python's `json` refuses. The text now claims the same value checks only.
  - F2 (issue): messages rounded refused values to 6 digits until they looked legal. Fixed with `repr` and `"R"`. Newtonsoft reads the int 10^26 as 9.999999999999999E+25, so that test uses 2^90, which a double holds exactly.
  - F3 (suggestion): one folder of bad courses that both test suites read, so a limit changed on one side fails CI. Left for the next PR.
  - F4 and F6 (nitpicks): a huge int prints all its digits in Python, and C# says "min < max" for int bounds above 2^53 that round to the same double. Both readers refuse these courses. Left for the next PR.
  - F5 (nitpick): a stale sentence in the PR body. Fixed.
- The reviewer fed 45 hand-made course files to both readers. Every value case got the same accept or refuse answer from each.

## Risks

- **The two readers still parse JSON differently.** A hand-edited course with a comment or a trailing comma builds in Unity and then fails the gate runner's `load`. Every course goes through `generate` today, so none in the repo does this.
- **The limits are copied by hand.** Nothing fails if `MAX_COORD` or `MAX_SPAN` changes in one reader only. F3's shared folder of bad courses would catch that.
- **Obstacles aren't checked against the bounds in either reader.** Both accept a cylinder at `x: 1e300`, and Unity would place it at single-precision infinity.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- A shared folder of bad courses that `test_course.py` and CoreTests both read, with one case at each limit and the JSON syntax cases (F3).
- Check obstacle centers against the bounds in both readers, refuse a `format` too big for a long with a `CourseException` in `Course.cs`, and carry the F4 and F6 nitpicks.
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
