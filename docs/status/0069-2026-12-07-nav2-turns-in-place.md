# Status review 0069: Nav2 can turn the rover in place

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#122](https://github.com/aic3/auto_rover/pull/122), 2 commits besides this review, 3 files
- **Previous review:** [0068](0068-2026-12-07-stop-every-launch-process.md)

## Accomplished

- **The first gate runs in the sim** (issue [#9](https://github.com/aic3/auto_rover/issues/9), phase E). All six iteration-0 courses ran on the owner's PC, with Unity 6000.3.30f1 in the batch-mode editor and ROS 2 Lyrical in WSL 2. At 014f83c the rover reached 1 of 24 goals, and at c8c66fb, with PRs 118 to 120, it reached 0 of 24. There were no collisions or flips. [The results are on #9](https://github.com/aic3/auto_rover/issues/9#issuecomment-7474693722).
- **The cause was turning in place.** RPP's `rotateToHeading()` lets each command go at most `max_angular_accel` × 0.05 s above the measured yaw rate. At 3.0 rad/s² that was 0.15 rad/s. The sim rover doesn't turn in place below 0.2 rad/s and turns at about 0.6 rad/s from 0.4 rad/s up, so the measured rate stayed 0 and the progress checker aborted each goal after 10 s.
- **The fix.** `max_angular_accel` and `max_angular_decel` go from ±3.0 to ±10.0 rad/s² in `twinrover_navigation/config/base/nav2.yaml`, so the first step reaches 0.5 rad/s. `test_the_first_turn_command_breaks_the_rover_loose` in `test_params.py` checks that the first step and `rotate_to_heading_angular_vel` reach 0.4 rad/s, indoors and outdoors. Both cases fail on `main`'s config.
- **Verified in the sim on 1d45c34.** The rover reached 19 of 24 goals, each in 9 to 26 s and 0.13 to 0.18 m from the goal. clutter_s1, clutter_s2 and rooms_s1 pass. There were no collisions or flips. Time spent still while commanded fell from 260 to 317 s per course to 0.1 to 0.6 s. The first turn command was about 0.52 rad/s, and 158 of 162 turns in place were turning within 1 s. EKF and map heading stayed within about 4° of ground truth, and the map position error stayed under 6.4 cm. The review commit 44b077b changed only comments and the CHANGELOG, so this run covers it.

## Changes since the previous review

- Changed: `ros2_ws/src/twinrover_navigation/config/base/nav2.yaml`, `ros2_ws/src/twinrover_navigation/test/test_params.py` and `CHANGELOG.md`.
- Tests on 44b077b, the last reviewed commit, in CI: all 6 `checks` jobs passed. 438 Python tests passed and 3 skipped. The tool tests passed 115 and skipped 22. The ROS 2 job's colcon tests ran 441 with 0 failures and 2 skipped. The Core tests passed 309 and the Bridge tests 15, and the sim demo passed every scenario.
- Review: one review and one re-review, 5 findings.
  - F1 (issue, non-blocking): the comments and CHANGELOG blamed the dynamic window, but the limit is in `rotateToHeading()`. Fixed in 44b077b.
  - F2 (question): does the higher limit make path tracking weave? Answered with the sim run above. Weaving wasn't measured directly, and no goal aborted for oscillation or lack of progress.
  - F3 (suggestion): the 0.4 rad/s breakaway rate belongs in the profile. Tracked [on #9](https://github.com/aic3/auto_rover/issues/9#issuecomment-7474887773) for after iteration 1 measures the real rover.
  - F4 (nitpick): the CHANGELOG left out `max_angular_decel`. Fixed in 44b077b.
  - F5 (nitpick): the CHANGELOG entry gives only the numbers from before the fix. This review carries the 1d45c34 result instead.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 7 | 5 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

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
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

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

1. Fix the 5 goals that still abort. Four are "collision ahead" refusals in tight spots: clutter_s3 goal 0, rooms_s2 goals 1 and 3, and slalom_s1 goal 3. In each, the rover's center ended 0.19 to 0.23 m from an obstacle, 2 to 6 cm past the footprint's corner, and every move was refused. The bumper never fired. The fifth is a NavFn A* planning failure at rooms_s2 goal 0, through space the map hadn't seen yet. Candidates are more inflation, a shorter `min_lookahead_dist`, and NavFn without A* or Smac 2D.
2. Rerun the six courses and record the gate numbers on #9 and in the CHANGELOG.
3. Tick "Nav2 + slam_toolbox + EKF running against the sim" in `docs/iterations.md`, which these runs show.

## Risks and open questions

- The 0.4 rad/s breakaway rate is the sim's. The real rover's could differ, and iteration 1 measures it.
- The sim wheels make the rover 0.302 m wide against the 0.238 m footprint. That may add to the tight-spot refusals.
- Weaving on a path at the higher limit wasn't measured directly.
