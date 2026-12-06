# Status review 0054: lidar noise and masked angles checked

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#105](https://github.com/aic3/auto_rover/pull/105), 2 commits of code, tests and docs besides this review, 5 files
- **Previous review:** [0053](0053-2026-12-06-lidar-and-bumper-rates-refused-in-unity.md)

## Accomplished

- **Both sides check the lidar's `noise_std`.** Before, neither `profile.py` nor `LidarSettings.FromSpec` checked it. A NaN made every in-range hit NaN, which reads as a masked ray, while misses stayed +Inf and too-close hits -Inf. Now both need a finite value at or above 0. Python also refuses one a 32-bit float can't hold, since Unity reads it as a float.
- **Both sides check `masked_angles_deg` for finite degrees.** Before, a NaN or infinite angle passed both, and Unity wraps it to NaN. `IsMasked()` then masked from the arc's other end to straight ahead. In the reviewer's 36-ray probe, `[10, NaN]` masked 35 rays, and only `[NaN, NaN]` masked nothing. Now each entry must be a `[from, to]` pair of finite degrees. Any finite angle still works, and an arc may wrap past 180°.
- **Unity names the sensor for a `[null]` arc.** It threw a `NullReferenceException` before. `profile.py` already refused it, so only the error message changes.
- **We looked for other unchecked profile values, as 0053 asked.** `Course.Value()` already refuses non-finite course values. `DriveCommand`'s `arrivalTimeout` lets infinity through, but it doesn't come from the profile yet. Reading it from the profile is an iteration 1 item that touches `DriveTwin.cs`, which [aic3/auto_rover#85](https://github.com/aic3/auto_rover/pull/85) is changing, so we left it alone.

## Changes since the previous review

- The dotnet Core tests go from 303 to 307: 4 bad `noise_std` cases. The masked-angles test now also covers NaN, infinity, minus infinity and `[null]`. `test_profile.py` goes from 149 to 167. Taking out the null check fails 1 of the 307 dotnet tests.
- Tests on 27df72e in CI (run 47658557255): all 6 jobs passed. 419 Python tests passed and 3 skipped, 88 tool tests passed and 5 skipped, 307 dotnet Core tests and 15 Bridge tests passed, the compile check had 0 warnings and 0 errors, and 6 coupon tests passed in the `cad` job. The ROS 2 build job ran 426 tests with 2 skipped and 0 failures, then passed bringup in 224 s. No EKF crash backtrace was printed.
- Locally, `test_profile.py` passed 167 tests on each of Python 3.11, 3.12 and 3.13.
- Review: one review and one re-review, 3 findings, all fixed in 27df72e.
  - F1 (issue, non-blocking): the PR body, the CHANGELOG and two comments said a NaN or infinite arc masked nothing. It masked from its other end to straight ahead.
  - F2 (nitpick): a NaN noise makes every in-range hit NaN, not every range.
  - F3 (nitpick): Unity threw a `NullReferenceException` on a `[null]` arc.

## Risks

- **`LidarTwin` itself only runs in Unity.** The compile check builds it, and the settings it reads are tested with dotnet.
- **Python is stricter than Unity in a few places.** For example, Unity reads the text `"10"` as 10, and `profile.py` refuses it. The reviewer passed 23 edge values that Python accepts through Unity's reader, and all 23 loaded, so a profile that passes `--check` still loads in Unity.
- **No EKF crash has been caught under gdb yet.**

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. [aic3/auto_rover#85](https://github.com/aic3/auto_rover/pull/85), from another session, is still open for the drive twin's force limit. Every other open iteration 0 item needs the Unity editor, a printer or the rover.

## Next

- Pick the next open iteration 0 item that doesn't need the Unity editor or the rover, and stay clear of `DriveTwin.cs` while #85 is open.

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
