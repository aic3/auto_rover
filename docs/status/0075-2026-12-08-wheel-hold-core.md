# Status review 0075: the drive twin's wheel hold moves into Core

- **Date:** 2026-12-08
- **Stage:** [aic3/auto_rover#132](https://github.com/aic3/auto_rover/pull/132), 2 commits besides this review, 5 files, +129 / -16 lines
- **Previous review:** [0073](0073-2026-12-08-smac-2d-planner.md). Number 0074 is taken by PR 130's review, which hadn't merged when this was written

## Accomplished

- **The hold at a target of 0 is engine-free now** ([issue 121](https://github.com/aic3/auto_rover/issues/121), item 2, review F5 from PR 119). `WheelHold.Next` in `unity/Packages/com.twinrover.sim/Runtime/Core/Drive/WheelHold.cs` takes the drive's current stiffness and hold angle, the commanded rate and the wheel's angle and speed, and returns the next stiffness and hold angle. `DriveTwin.SetRate` calls it for each wheel and copies the result into the `ArticulationDrive`. The rule is the same as before: a wheel told 0 is held with a 10 N·m per rad spring once it turns slower than 0.05 rad/s, and until then the hold angle follows the wheel. Both numbers are marked proposed until iteration 1.
- **Tests.** `DriveTests.cs` gains `WheelHoldTests`, 10 cases: a forward and a reverse command let a held wheel go, a stopping wheel's hold angle follows it, the 0.05 rad/s threshold on both sides and at the value itself, a held wheel keeps its angle when pushed, and a new stop takes the new angle. CI at 47eaf13 passed all 7 push jobs. `unity-core` ran 319 of 319 dotnet tests, up from 309 on `main`. In the `sim` job, the Play mode test `RoverHoldsStillWithNoCommand` passed and the `clutter_s1` Nav2 drive reached 4 of 4 goals, so the hold still works in Unity.

## Changes since the previous review

- New `Runtime/Core/Drive/WheelHold.cs` and its `.meta`. `DriveTwin.HoldStiffness` and `HoldBelowRadiansPerSecond` are gone, and nothing else used them.
- Iteration-0 issues 2, 3, 4, 5, 6, 8 and 9 were closed as done, since `docs/iterations.md` already ticks them and the gate passed.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/132#pullrequestreview-6250426115), [re-review](https://github.com/aic3/auto_rover/pull/132#pullrequestreview-6250536300)):
  - F1 (nitpick): test a reverse command too. The test is a theory over 2.0 and -2.0 rad/s in 47eaf13.
  - F2 (nitpick): say the hold's numbers are proposed, and name `DriveTwin.ForceLimit`. Done in 47eaf13.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)

### Roadmap changes since the previous review

- No checklist items changed.

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [x] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [x] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [x] Import the URDF generated from `twinrover_v1.yaml`
- [x] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [x] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [x] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [x] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [x] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [x] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test; headless Unity smoke test (the `unity` workflow loads both scenes without ROS, issue #112); a short Nav2 route in the sim (the `sim` job drives `clutter_s1` with ROS beside Unity) and the whole gate every night

#### Iteration 1 — Rolling chassis

- [ ] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA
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

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [ ] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`
- [ ] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Fix `rooms_s2` goal 0 aborting while it turns to its heading at the goal ([issue 129](https://github.com/aic3/auto_rover/issues/129)), once PR 130 merges, since both change `nav2.yaml`.
- Fix the CI runs that fail before driving ([issue 131](https://github.com/aic3/auto_rover/issues/131)). The job logs show `bt_navigator` activating before `controller_server` and `behavior_server`, and once failing for 2 min to find `compute_path_through_poses`, which we don't use.
- Item 1 of issue 121, the gearmotor's stall torque as `drive.stall_torque`, waits for iteration 1's measurement.

## Risks and open questions

- The hold's 10 N·m per rad and 0.05 rad/s are proposed. The real TB6612 brake may hold the wheel differently.
