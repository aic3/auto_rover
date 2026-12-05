# Status review 0020: The Unity bumper twin

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#69](https://github.com/aic3/auto_rover/pull/69), 3 commits (2 of code, tests and docs, and this review), 14 files, +218 and -10 lines before this review
- **Previous review:** [0019](0019-2026-12-05-unity-course-builder.md)

## Accomplished

- **The sim has a bumper.** `Runtime/Sensors/BumperTwin.cs` publishes `bumper` (`std_msgs/Bool`) at the profile's `rate_hz`, 20 Hz in `base.yaml`. It reads true while any rover collider touches something that isn't the rover or the floor, so it's stricter than the real bumper's two front microswitches. That suits the gate, which needs 0 collisions. It tells the floor by contact normal, within about 45° of vertical, so it works without `WorldBuilder`.
- **Each hit counts once.** `Core/Sensors/ContactLatch.cs` keeps the state without Unity. A hit shorter than one 50 ms message still reads as one press, and each (rover body, other collider) pair is its own contact, so the bumper stays pressed until the last body leaves a wall. The gate runner counts rising edges, so a wheel leaving a wall while the shell still touches it doesn't make a second press. The reviewer's 12 one-line breaks of the file each fail a test or the build.
- **The bumper rate is in the profile.** `rate_hz: 20` is in the bumper's `params`, where the firmware can read the same number later (ADR 0003).
- **The first-run checklist has a bumper step.** Step 9 of `unity/README.md` drives into a wall and watches `bumper`.

## Changes since the previous review

- New: `Runtime/Core/Sensors/ContactLatch.cs`, `Runtime/Sensors/BumperTwin.cs` (with `ContactRelay`), `BoolMsg` in `Core/Messages.cs` and its bridge mapping, and `Tests/CoreTests~/BumperTests.cs`.
- `SensorRig` adds a `BumperTwin` for a `contact` sensor, on the rover root.
- `profiles/base.yaml` gives the bumper `rate_hz: 20`, and the 4 Unity profile JSON files are regenerated.
- The `CourseSolid` comment in `WorldBuilder.cs` no longer says the bumper uses it.
- Tests on 9b99e51 in CI (run 47566601822): 158 Python tests passed and 3 skipped, 46 tool tests passed, 138 dotnet tests passed, the compile check built with 0 warnings and 0 errors, and the ROS 2 build job's tests passed (88, 35, 27 with 2 skipped, 6 and 3).
- Review: one review and one re-review, 4 findings. The re-review approved 9b99e51.
  - F1: two rover bodies on one wall shared one latch entry, so the first to leave released the bumper. Contacts are keyed by the pair now.
  - F2: a test passed even if `End` cleared every contact. It now samples once first, so only the contacts keep the bumper pressed, and it checks `Touching`.
  - F3: the rate was fixed in the script. It's `rate_hz` in the profile now.
  - F4: a comment gave the wrong reason for `OnCollisionStay`. Fixed.

## Risks

- Nothing in `BumperTwin` has run in Unity. Whether Unity reports contacts on each `ArticulationBody`'s GameObject is checked only in step 9 of the checklist.
- A contact with a floor-like normal is ignored, so the shell landing on top of a low obstacle wouldn't read as a hit. The reviewer measured that no iteration 0 course has one: the lowest obstacle is 0.301 m and the shell top is at 0.122 m.
- The sim bumper feels the sides and back, and the real one only the front. A gate run in the sim is stricter than on the rover, and the difference is on purpose.

## Blocked on the owner

Step 9 of the first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), can start once this merges. With the bumper on `main`, the first gate run, [aic3/auto_rover#9](https://github.com/aic3/auto_rover/issues/9), waits only on that Unity run. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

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
