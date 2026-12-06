# Status review 0059: the Unity twin drives, turns and starts slowly

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#107](https://github.com/aic3/auto_rover/pull/107), 7 commits besides this review, 5 files, +134 / -12 lines. The branch also has one clean merge from `main`.
- **Previous review:** [0058](0058-2026-12-06-pla-everywhere.md)

## Accomplished

- **The twin no longer falls asleep.** `DriveTwin.Init` sets `sleepThreshold` to 0 on every body of the rover. PhysX had put the still articulation to sleep, and new drive targets didn't wake it, so `twinrover_v1` never started at 0.1 m/s. In the owner's run at 7916127 the rover never slept.
- **The wheels are round.** `DriveTwin.MakeRound` turns off the importer's convex mesh colliders on each wheel and adds a sphere of the profile's wheel radius. The mesh rolled like a polygon. In the owner's run at 87b7c91, `twinrover_v1` went 1.030 m by ground truth in 10 s at 0.1 m/s with each wheel turning 20.6 rad, and the chassis reached 0.503 m/s when told 0.5. The bumper read `true` for the 5 s the rover pressed an obstacle, and the lidar saw nothing closer than 0.29 m on open floor, so it doesn't see the wheels.
- **The rover turns in place.** `DriveTwin.Init` sets 32 position and 16 velocity solver iterations on every rover body, up from Unity's 6 and 1. In the owner's run at 37ff541, with the project settings at Unity's defaults, the chassis turned 1.90 rad in 3 s when told 1.0 rad/s, and `twinrover_v1` turned 1.92 rad by ground truth. Every drive step passed: 0.999 m by ground truth at 0.1 m/s on `twinrover_v1`, 0.500 m/s on the chassis with the wheels at 573 of 573 deg/s, stops under 0.1 s, and no creep at a target of 0.
- **Sensor frames have a token mass.** `sensor_frames.xacro` gives each sensor link a 0.01 kg inertial. Without one, the URDF Importer made each 1 kg with 1 kg·m² of inertia, 7 kg extra on `twinrover_v1`. All seven imported at 0.01 kg at 87b7c91. The new `test_inertials.py` fails on any link but `base_footprint` without an inertial.
- **`ForceLimit` is 4 N·m, and the wheel drives are set to the `Force` type.** Neither changed anything measurable: limits of 4, 8 and 16 gave the same results, and the drives were already `Force`. Both stay as placeholders.
- **`DriveTwin.logWheelDrive`**, off by default, logs each wheel's target, speed and `driveForce` once a second. It's how the runs told the force limit apart from the real causes.

## Changes since the previous review

- `DriveTwin.cs` sets sleep, solver iterations and round wheels in `Init`. The compile check's Unity stubs gained the properties it uses.
- `sensor_frames.xacro` and the new `ros2_ws/src/twinrover_description/test/test_inertials.py`.
- Four Unity runs on the owner's PC, through a Remote Control session, each posted on the PR: [2fe5ce2](https://github.com/aic3/auto_rover/pull/107#issuecomment-7463986301), [7916127](https://github.com/aic3/auto_rover/pull/107#issuecomment-7464309440), [87b7c91](https://github.com/aic3/auto_rover/pull/107#issuecomment-7464680619) and [37ff541](https://github.com/aic3/auto_rover/pull/107#issuecomment-7464781673). The PR started as only the force limit change, and grew as the runs found the real causes.
- Tests on 0798033, the last reviewed commit, in CI ([run 47701039698](https://github.com/aic3/auto_rover/actions/runs/47701039698)): all 6 jobs passed. 423 Python tests passed and 3 skipped, 94 tool tests passed and 5 skipped, 309 dotnet Core tests and 15 Bridge tests passed, and 6 coupon tests passed. The ROS 2 build job ran 426 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and four re-reviews, 6 findings.
  - F1 (suggestion): log each wheel's drive force for the rerun. Added as `logWheelDrive` in 2fe5ce2.
  - F2 (issue, non-blocking): the sphere wheels make the sim rover 0.302 m wide at axle height against the 0.238 m footprint. Documented in the `MakeRound` comment and the CHANGELOG in 8d2ec4b, to check before the first gate run.
  - F3 (issue, non-blocking): the extra mass was 7 kg, not 5, and two speeds were measured on the chassis, not `twinrover_v1`. Fixed in 8d2ec4b.
  - F4 (issue, non-blocking): nothing caught a link with no inertial. `test_inertials.py` added in 8d2ec4b.
  - F5 (issue, non-blocking): the quoted turn rate was the wheel odometry rate, from an older run. Fixed in 0798033 with the per-body run's numbers.
  - F6 (nitpick): the CHANGELOG entry says "two runs". Left as it is, since this review gives the run history.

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
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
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
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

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

- [ ] Buy an RTK GNSS board + antenna (about $250, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Finish phase C on the owner's PC: commit the `.meta` files and the `unity/TwinRoverSim` project, as the runbook's last step says. Nothing in the drive blocks it now.
- Phase E, the first gate run. It needs Nav2 driving the twin through the iteration-0 courses, which the drive now allows.
- Check the sphere wheels against the footprint (F2) before that gate run, since a wheel touching a post counts as a collision.

## Risks and open questions

- **Wheel odometry overstates turns by 48%.** A full turn on `clutter_s1` gave 6.42 rad by ground truth, 6.44 rad from the IMU and 9.51 rad from wheel odometry. The EKF fuses both yaw rates, so Nav2's heading may drift in the sim until we weight the IMU more or add a track multiplier. Iteration 1 measures the real slip.
- **The sim rover is wider than its footprint at the wheels** (F2). That only makes the gate stricter, but it could fail a course the real rover would pass.
- **The CPU cost of 32 and 16 iterations isn't measured.** One rover in batch mode stayed faster than real time. Iteration 6's second rover may need a look.
- **The drive values are placeholders.** Damping, the force limit and the solver iterations were tuned for the sim. Iteration 1 measures the gearmotor.
