# Status review 0070: the iteration-0 gate passes in the sim

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#123](https://github.com/aic3/auto_rover/pull/123), 4 commits besides this review, 7 files, +56 / -10 lines
- **Previous review:** [0069](0069-2026-12-07-nav2-turns-in-place.md)

## Accomplished

- **The iteration-0 gate passes** (issue [#9](https://github.com/aic3/auto_rover/issues/9)). Nav2 reached 24 of 24 goals on all six courses, with no collisions, flips or aborts, in two runs on the owner's PC at 60bb2ed. `score_gate` reported `Gate iteration0: PASS` both times. Goals took 10.9 to 22.8 s on average per course and ended 0.09 to 0.18 m from the goal, inside the gate's 0.25 m. The rover's center came no closer than 0.223 m to any obstacle and stayed within 0.142 m of its plan. EKF heading stayed within 4.3° of ground truth and map heading within 4.6°. [The per-course numbers are on #9](https://github.com/aic3/auto_rover/issues/9#issuecomment-7476217482).
- **Three Nav2 changes got it there** from 19 of 24 after PR 122, all in `twinrover_navigation/config/base/nav2.yaml`:
  - NavFn plans with Dijkstra (`use_astar: false`). With A*, it failed to trace a path to rooms_s2 goal 0 through unmapped space.
  - RPP's lookahead is 0.2 to 0.45 m and 0.9 s, from 0.25 to 0.8 m and 1.5 s. The long lookahead cut corners, and the rover stopped 0.19 to 0.26 m from posts and door jambs, where RPP refused every move as a collision.
  - The local costmap's cells are 2.5 cm, from 5 cm, so the collision check can resolve the few cm the rover leaves.
  - One run can't separate the lookahead's effect from the finer costmap's. A softer inflation (`cost_scaling_factor` 2.0) was tried on its own branch, reached 17 of 24, and was dropped.
- **A test keeps the three settings.** `test_tight_spots_settings_that_passed_the_gate` in `test_params.py` checks them indoors and outdoors, and fails on `main`'s config.
- **`stop_session` in `smoke_lib.sh` looks once more after its last wait.** It didn't, so a session that stopped during the last 1 s sleep was reported as still running and the function returned 1. That failed `python-tests` on this PR's first commit. `test_stop_session_looks_again_after_its_last_wait` fails on the old loop and passes on the new one.
- `docs/iterations.md` ticks the first gate run, Nav2 with slam_toolbox and the EKF against the sim, and Unity building the seeded worlds.

## Changes since the previous review

- Changed: `ros2_ws/src/twinrover_navigation/config/base/nav2.yaml`, `config/base/slam_toolbox.yaml` (a comment), `test/test_params.py`, `ros2_ws/scripts/smoke_lib.sh`, `tools/test_smoke_lib.py`, `docs/iterations.md` and `CHANGELOG.md`.
- Tests on 43f03f0, the last reviewed commit, in CI: all 6 `checks` jobs passed. 440 Python tests passed and 3 skipped. The tool tests passed 116 and skipped 22. The ROS 2 job's colcon tests ran 443 with 0 failures and 2 skipped. The Core tests passed 309 and the Bridge tests 15, and the sim demo passed every scenario.
- Review: one review and two re-reviews, 7 findings.
  - F1 (issue, non-blocking): the `slam_toolbox.yaml` comment said its resolution matched both costmaps. Fixed in c34f432.
  - F2 (nitpick): two `nav2.yaml` comments didn't match the measured numbers. Fixed in c34f432.
  - F3 (question): NavFn's step limit wasn't confirmed. The comment no longer gives a number.
  - F4 (suggestion): `planner_server` also needs measuring on the Pi 5, since Dijkstra searches more of the map. Added to the CHANGELOG.
  - F5 (nitpick): the test copies the course margin by hand. Kept, so `twinrover_navigation`'s tests don't depend on `twinrover_eval` for one number. The reviewer withdrew it.
  - F6 (issue, non-blocking): the CHANGELOG and PR body gave run-1 numbers only. Fixed in 43f03f0.
  - F7 (nitpick): a comment line ran long. Fixed in 43f03f0.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 10 | 2 |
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
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

### Roadmap changes since the previous review

- Done in Iteration 0 — Sim first: Unity builds the seeded worlds from the course files
- Done in Iteration 0 — Sim first: First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Done in Iteration 0 — Sim first: Nav2 + slam_toolbox + EKF running against the sim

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

1. Close #9 and tell the owner the gate passed.
2. Iteration 0 still has two items open: the PLA coupon offsets (phase D, on the owner's printer) and a short Nav2 route in CI, which needs ROS running beside Unity in the `unity` job.
3. Iteration 1 follow-ups from phase E: measure the BNO085's yaw drift at rest and the real rover's turn-in-place breakaway rate, then move the breakaway rate into the profile.

## Risks and open questions

- The tightest spot is rooms_s2 by box 0, about 5 cm outside the footprint's corner in both runs. A change to the rover's turning or a wider footprint will show there first.
- The 2.5 cm local costmap and Dijkstra's CPU cost on the Pi 5 aren't measured. On the owner's PC they used about 3 % and 2 % of a core.
- The sim wheels make the rover 0.302 m wide against the 0.238 m footprint, so the sim is stricter than the real rover here, not looser.
- Every number here is from the sim. Iteration 1 measures the real rover's slip, breakaway rate and gyro drift.
