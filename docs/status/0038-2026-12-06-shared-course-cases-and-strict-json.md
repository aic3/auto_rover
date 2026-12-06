# Status review 0038: Both course readers run one shared set of cases, and Unity reads JSON as strictly as Python

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#89](https://github.com/aic3/auto_rover/pull/89), 4 commits of code and docs before this review, 42 files
- **Previous review:** [0037](0037-2026-12-06-course-bounds-limit-and-unity-checks.md)

## Accomplished

- **One set of course cases for both readers.** `ros2_ws/src/twinrover_eval/test/course_cases/` holds 32 files: 3 that must load, 14 with bad values and 15 that aren't UTF-8 JSON as `course.load` reads it. `test_course.py` runs each through `course.load`, and CoreTests runs each file's bytes through Unity's `Course.FromUtf8`. A limit changed in one reader only, or a case one reader starts to accept, now fails CI.
- **Unity reads course files as strictly as Python.** A new `StrictJson` class checks the syntax before Newtonsoft parses it. Before, Newtonsoft accepted comments, trailing commas, single quotes, unquoted keys, `0x4`, `.6`, `04` and `+4`, which Python's `json` refuses. `StrictJson` gave the same answer as `json.loads` on 31,481 mutated JSON strings. `WorldBuilder` now passes the file's bytes to `Course.FromUtf8`, which decodes strict UTF-8 and drops at most one BOM. `File.ReadAllText` used to turn bad bytes into U+FFFD and also read UTF-16.
- **Both readers refuse nesting deeper than 64**, Newtonsoft's own limit. `StrictJson` counts depth, so a deep file can't overflow Unity's stack. `course.load` walks the parsed value without recursion, so the answer doesn't depend on the stack size.

## Changes since the previous review

- `course.load` reports bad JSON, bad UTF-8, an int over Python's 4300-digit limit and too-deep nesting as a `CourseError` naming the file. Before, these escaped as `JSONDecodeError`, `UnicodeDecodeError`, `ValueError` or `RecursionError`.
- `validate`'s messages show values from the file through `reprlib`, 3 levels deep and at most 40 characters per value. A course that isn't an object is named by its type.
- From the PR 88 review:
  - `Course.cs` refuses a `format` too big for a long with a `CourseException`, not an `OverflowException`.
  - It converts an int too big for a long by parsing its digits, since Newtonsoft's own conversion turns 10^26 into 9.999999999999999E+25.
  - Both readers check the 1000 m limit before min < max.
  - Python prints an int above 1e15 as a float.
- `test_course.py` gains 42 tests and `WorldTests.cs` gains 60. The new tests caught 7 planted mutants in `Course.cs`, 6 in `StrictJson.cs` and 7 in `course.py`.
- Tests on fe6dd34 in CI (run 47611597557): all 6 jobs passed. 283 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 286 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 290 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and three re-reviews, 5 findings, all resolved.
  - F1 (issue): `StrictJson` recursed with no depth limit, so about 50,000 levels of `[` crashed the process. Fixed with `MaxDepth` 64.
  - F2 (issue): Unity still decoded files more loosely than `course.load`: two BOMs, bad UTF-8 and UTF-16 loaded. Fixed with `Course.FromUtf8`.
  - F3 (issue): `course.load` let bad UTF-8 and a 5000-digit int escape as a `ValueError`. Fixed.
  - F5 (blocking): `ros2-build` failed twice on the deep-nesting test. Python 3.14's `json.load` parses 100,000 levels when the stack allows it, so the result depended on the machine. On 055df6f, `validate`'s repr then overflowed the stack. On 25d63c7, after the reprs were shortened, the test got a different message. Fixed in fe6dd34 with the depth check in `load`, which the reviewer confirmed at stack sizes from 8 MB to 64 MB.
  - F4 (nitpick): three places still described Unity's old reading path. Fixed.
- The reviewer's final differential ran 18 files through both readers, and they agreed on every one.

## Risks

- **Unity itself hasn't run this code.** `StrictJson`, `FromUtf8` and `TextAsset.bytes` are checked against .NET 8 and the compile-check stubs, not the Unity Editor or Mono. For an int too big for a long, Mono's `double.Parse` could round differently from .NET 8. Every such value is past the 1000 m limit, so only the message would change.
- **Obstacles aren't checked against the bounds in either reader.** Both accept a cylinder at `x: 1e300`, and Unity would place it at single-precision infinity.
- **The shared cases check only which kind of refusal each reader gives**, not the message.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Check obstacle centers against the bounds in both readers, with shared cases.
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
