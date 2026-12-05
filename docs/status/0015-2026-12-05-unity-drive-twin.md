# Status review 0015: The Unity drive twin, sim clock and ROS bridge

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#64](https://github.com/aic3/auto_rover/pull/64), 4 commits (3 of code, tests and docs, plus this review), 17 files, +542 and -3 lines before this review
- **Previous review:** [0014](0014-2026-12-05-unity-compile-check.md)

## Accomplished

- **The first Unity code that talks to ROS.** `RosTcpBridge` implements `IRosBridge` on ROS-TCP-Connector v0.7.0. It subscribes once per topic and fans messages out to handlers, because the connector unsubscribes a whole topic at once. It logs each QoS it can't meet once, per direction.
- **The drive twin.** `DriveTwin` reads `cmd_vel` as `TwistStamped` and sets each wheel's articulation drive to a velocity drive: stiffness 0, damping 0.05 N·m per deg/s and force limit 1.0 N·m. Both gains are proposed until iteration 1 measures the gearmotor.
- **Command handling is tested without Unity.** `Core/Drive/DriveCommand.cs` holds the ADR 0007 stale rule and the 0.5 s arrival stop, on sim time. New dotnet tests cover a dropped command not resetting the timer, a zero stamp being used, and the stop at exactly 0.5 s and 1 ns after. The reviewer checked that two mutations of the logic fail the tests.
- **`/clock` from the sim.** `SimClock` publishes `Time.timeAsDouble` on `/clock`, so ROS nodes run with `use_sim_time:=true` follow Unity.
- **`RoverRig` sets it all up from a profile.** It loads the profile JSON, creates the bridge, reuses or adds `SimClock` and `DriveTwin`, and finds the wheels by link name. `wheelSign` is on `RoverRig`, so you can set it before Play.
- **A first-run checklist.** `unity/README.md` lists 8 steps, from creating the `TwinRoverSim` project to driving with the keyboard teleop and checking the stop. It uses `twinrover_v1_chassis` until the lidar twin lands, because the collision monitor stops a rover that has a lidar but no scan.
- **ROS-TCP-Endpoint's QoS is now known.** On `main-ros2` (54c1a64) its publishers and subscribers are reliable and volatile, and it ignores the latch flag. This answers the open ADR 0006 check about `tf_static`: Unity must republish it about once a second. We'll record that in the first PR that publishes `tf_static`.

## Changes since the previous review

- New: `Runtime/Bridge` (`MessageMap.cs`, `RosTcpBridge.cs`), `Runtime/Robot` (`DriveTwin.cs`, `RoverRig.cs`, `SimClock.cs`, `UnityFrames.cs`), `Runtime/Core/Drive/DriveCommand.cs`, and the Bridge and Robot projects in `Tests/CompileCheck~`.
- `.gitignore` covers a `ros2_ws/src/ros_tcp_endpoint` clone.
- `docs/iterations.md` has a new iteration 1 item for `drive.cmd_timeout_s` and the measured drive gains.
- Tests on 588e946 in CI (run 47556420915): 155 Python tests passed and 3 skipped, 46 tool tests passed, 79 dotnet tests passed, the compile check built with 0 warnings, and the ROS 2 build job's tests passed (88, 27 with 2 skipped, and 6).
- Review: one review and two re-reviews, 10 findings. Re-review 2 approved 588e946.
  - F1: the wheel drives had no damping or force limit, so they made no force. They're velocity drives now, and the stub has the fields.
  - F2: command handling had no tests. It moved to `DriveCommand` in Core, with tests.
  - F3: the checklist couldn't reach the driving step. It now creates the project, resolves the profile before `xacro`, removes the importer's `Controller`, and starts the endpoint and bringup on sim time.
  - F4: `wheelSign` couldn't be set before Play. It's on `RoverRig` now.
  - F5: QoS warnings missed transient local and read wrong for subscribers. They're per direction now.
  - F6: the 0.5 s timeout is marked proposed, with an iteration 1 item.
  - F7: a hand-placed `SimClock` never got a bridge. `RoverRig` now gives it one.
  - F8: the checklist told Unity to connect to `0.0.0.0`. It now says to use the ROS machine's IP.
  - F9: text fixes in the README, CHANGELOG and `.gitignore`.
  - F10: the bridge states the endpoint's QoS plainly, with the endpoint commit.

## Risks

- Nothing here has run in Unity. The compile check only shows the code agrees with the stubs and the connector's source. The checklist in `unity/README.md` is the real test, so the drive twin item in `docs/iterations.md` stays open.
- The drive gains are guesses. Too little damping makes the rover sluggish in the sim, and the 1.0 N·m force limit may not match the gearmotor's stall torque.
- The wheel direction is unverified. All four URDF wheels turn about +y, so `wheelSign` 1 should drive forward, but only Unity shows it.
- The endpoint can't keep `tf_static` for late joiners, so the TF and lidar twins must republish static transforms.

## Blocked on the owner

The first Unity run needs the owner, as step 5 of the checklist. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 0 | 7 |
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

- Added to Iteration 1 — Rolling chassis: Set the firmware watchdog timeout as `drive.cmd_timeout_s` in the profile and read it in the Unity drive twin (proposed 0.5 s, `DriveCommand.DefaultArrivalTimeout`), along with measured wheel drive damping and force limit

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
