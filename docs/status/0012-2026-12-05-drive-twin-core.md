# Status review 0012: the drive twin's core, tested without Unity

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#59](https://github.com/aic3/auto_rover/pull/59), 5 commits (4 of code and docs, plus this review), 5 files, +262 lines before this review, all new
- **Previous review:** [0011](0011-2026-12-05-unity-core.md)

## Accomplished

- **The ADR 0007 stale-command rule, in code.** `StaleCommandFilter` in `TwinRover.Sim.Core.Drive` uses a command whose stamp is at most 0.3 s old and at most 0.1 s in the future, and treats a zero stamp as now. It works out the age in whole nanoseconds on `long`, so the limit is exact at wall-clock times, where a difference of doubles is off by about 0.2 µs. A source left on the wall clock against the sim's clock reads as 1.8e9 s in the future and is dropped.
- **Skid-steer kinematics.** `SkidSteer` caps a command at the profile's `max_speed` (0.6 m/s) and `max_yaw_rate` (2.0 rad/s), then gives left = v - ω·track/2 and right = v + ω·track/2 with the 0.202 m track. A command with a NaN or infinite part stops the rover. `FromWheels` is the inverse, for odometry.
- **Checked in review:** the reviewer probed the exact limits (0.3 s used and 1 ns more dropped, the same at -0.1 s), negative seconds, and the extremes of `long`, with the largest age about 4.3e18 ns against a maximum of 9.2e18. The sign matches diff_drive_controller and the wheel axes in `wheel.xacro`.
- The Unity scripts that use these (`DriveTwin`, `SimClock`, the ROS-TCP bridge) come in the next PR.

## Changes since the previous review

- New: `Runtime/Core/Drive/StaleCommandFilter.cs`, `Runtime/Core/Drive/SkidSteer.cs` and `Tests/CoreTests~/DriveTests.cs`.
- `docs/iterations.md` gains three iteration 1 items from the review: an effective-track multiplier, a wheel-speed cap that keeps the turn radius, and the firmware port with shared test vectors.
- Tests on a34e737 in CI: 153 Python tests passed and 3 skipped, 41 tool tests passed, and 72 dotnet tests passed, 24 of them for the drive core.
- Review: one review and two re-reviews, 8 findings, all handled. The last re-review found nothing new and checked the new tests with two mutations, both caught.
  - F1: a NaN or infinite part of a command was zeroed alone, so the other part still drove the rover. Now the whole command stops.
  - F2: a profile missing `drive.max_speed` threw an `ArgumentOutOfRangeException` naming `track`. Now a `ProfileException` names the key, and the constructor names its own bad parameter and rejects infinity.
  - F3 and F5: suggestions for iteration 1, now on its checklist.
  - F4: the wheels aren't capped, as in diff_drive_controller. A comment says so, with the 0.80 m/s outer-wheel case.
  - F6 and F7: tests mark the exact -0.1 s limit, check the 0.3 s limit with negative seconds, and cover all four drive keys.
  - F8: the iteration 1 item says the track effect is expected, not measured.

## Blocked on the owner

Nothing in this PR needs Unity. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt):

- Tracking issue: [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).
- Install ROS 2 Lyrical, build `ros2_ws`, and add ROS-TCP-Endpoint.
- Create the Unity project and check the Newtonsoft.Json DLL version.
- Once the next two PRs merge, run the drive and lidar first-run checklist and commit the `.meta` files ([aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60)).
- Print and measure the tolerance coupons once that PR merges.
- The first gate run waits on the world builder and the bumper and ground-truth twins.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 10 |
| Iteration 2 — Lidar autonomy | 0 | 6 |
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

- Added to Iteration 1 — Rolling chassis: Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- Added to Iteration 1 — Rolling chassis: Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- Added to Iteration 1 — Rolling chassis: Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.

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
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- [ ] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [ ] Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`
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
