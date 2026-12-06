# Status review 0026: The engine-free wheel odometry

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#75](https://github.com/aic3/auto_rover/pull/75), 2 commits of code, tests and docs before this review, 7 files
- **Previous review:** [0025](0025-2026-12-05-nav2-lifecycle-up.md)

## Accomplished

- **The encoder twin has its model.** `WheelOdometry` (Core) takes the four wheel joint angles after each physics step and fills `wheel/odom` (nav_msgs/Odometry, `odom` to `base_footprint`) and `joint_states` for `front_left_wheel_joint`, `front_right_wheel_joint`, `rear_left_wheel_joint` and `rear_right_wheel_joint`. Encoders are the last of the four sensors in the iteration 0 twins item. The EKF fuses `wheel/odom`, and robot_state_publisher turns `joint_states` into the wheel TF.
- **Any engine angle convention reads the same.** The model sums each angle's change wrapped to ±π, so a joint angle that wraps gives the same pose and joint positions as one that doesn't. A test drives 10 m, about 32 wheel turns, both ways.
- **Encoder counts are ready for iteration 1.** Once `drive.encoder_counts_per_wheel_rev` is set, the angles are rounded down to whole counts, as a quadrature counter reads them. It's null today, so the angles are exact.
- **One kinematics formula.** The odometry and the drive both call `SkidSteer.FromWheels`. When iteration 1 measures the effective track, there's one place to change.

## Changes since the previous review

- New `Runtime/Core/Drive/WheelOdometry.cs` with `EncoderSettings` and `WheelOdometry`. `EncoderSettings.Problem()` checks the track, the wheel radius, the count and the four standard deviations, for both the constructor and `FromProfile`.
- `SkidSteer.FromWheels(wheels, track)` is a new static, and the instance method calls it.
- `Core/Messages.cs` adds `OdometryMsg` and `JointStateMsg`. `RobotProfile`'s `DriveSpec` reads `encoder_counts_per_wheel_rev` as a nullable double, since a gear ratio can make it fractional.
- Covariances, proposed: 0.03 m/s on vx and 0.1 rad/s on the yaw rate, which the EKF fuses. Everything the wheels don't measure gets a variance of 1e3, vy included. The pose covariance is a fixed placeholder of 0.1 m and 0.2 rad that nothing fuses.
- Carry-overs: the CHANGELOG now says `lifecycle_up.sh` sleeps 4 s between passes while it waits (PR 74 F11). The `.asmref` message in `tools/test_unity_compile_check.py` now says to give the code its own asmdef in `Runtime/<folder>` (PR 63 F8).
- Tests on 1f93e45 in CI (run 47584314356): all 6 jobs passed. 213 dotnet tests passed (17 new), 164 Python tests passed and 3 skipped, 51 tool tests passed and 5 skipped, 6 coupon tests passed in the `cad` job, and the ROS 2 build job ran 171 tests with 2 skipped and 0 failures, then passed bringup. Half a circle at 0.3 m/s and 0.5 rad/s ends within 0.1 mm of the exact arc. Of 11 one-line breaks of `WheelOdometry.cs`, 10 fail a test. The one that passes is F5.
- Review: one review and one re-review, 5 findings.
  - F1 (blocking): every test drove each front wheel like the rear wheel on its side, so the side means were untested. A test now stalls the rear-left wheel and checks the pose, the twist, and each joint by index.
  - F2: the odometry repeated `SkidSteer.FromWheels`, and the encoder settings needed the drive's speed limits. Both are fixed.
  - F3: settings built without the profile could make NaN, such as a count of 0. The constructor checks them now.
  - F4: vy had a small variance although the comment said unmeasured values get 1e3. vy gets 1e3, and a test pins the covariances.
  - F5 (nit): no test covers the standard deviation checks, and the helper `Finite` also requires a value above 0. It's carried into the next PR.

## Risks

- **The yaw rate reads high on the real rover.** It uses the 0.202 m geometric track, and a skid-steer's wheels slip sideways in a turn. The iteration 1 item to measure the effective track covers it. Until then the EKF's 0.1 rad/s on the yaw rate is a guess.
- **Nothing has run in Unity.** Whether `ArticulationBody.jointPosition` turns forward for a forward wheel, and whether `RoverRig.wheelSign` covers it if not, is for the Unity twin and the first run to show.
- `profile.py` doesn't check `drive.encoder_counts_per_wheel_rev`, so `--check` passes a 0 or a negative count, and only Unity rejects it. It matters once iteration 1 sets the value.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- The Unity encoder twin: it reads the four wheel joints each physics step and publishes `wheel/odom` and `joint_states`. That completes the sensor twins item. It carries F5.
- A Bridge round-trip test for `MessageMap`, so a swapped argument fails.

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
