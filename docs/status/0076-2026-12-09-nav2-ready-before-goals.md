# Status review 0076: Nav2 waits for every server before it takes goals

- **Date:** 2026-12-09
- **Stage:** [aic3/auto_rover#133](https://github.com/aic3/auto_rover/pull/133), 3 commits besides this review (one is a merge from `main`), 8 files, +117 / -23 lines
- **Previous review:** [0075](0075-2026-12-08-wheel-hold-core.md)

## Accomplished

- **`bt_navigator` comes up last** ([issue 131](https://github.com/aic3/auto_rover/issues/131)). `lifecycle_up.sh` now takes any number of nodes to wait for, and `navigation.launch.py` has `bt_navigator` wait for `planner_server`, `controller_server` and `behavior_server`. Before, it waited only for the planner, and in run 48142905586 two `rooms_s2` goals were rejected within 0.5 s because the controller wasn't active yet.
- **`bt_navigator` loads only `navigate_to_pose`.** In run 48130579476 it spent 2 min looking for `compute_path_through_poses`, for a navigator we don't use, and never activated.
- **`default_server_timeout` is 100 ms, up from 20 ms**, after a goal aborted with error 107 in run 48152555144.
- **A turn in place counts as progress** ([issue 129](https://github.com/aic3/auto_rover/issues/129)). The progress checker is `nav2_controller::PoseProgressChecker` with `required_movement_angle: 0.5` rad beside the 0.3 m radius.
- **Tests.** `test_lifecycle_up.py` gains a test that a node waits for all three servers, counted by lookups, not by the clock. `test_params.py` checks the navigator list, the timeout and the progress checker. CI at 6cae993 passed all 6 required jobs: `python-tests` ran 451 passed and 3 skipped in the packages and 138 passed and 22 skipped in `tools`, `unity-core` ran 319 of 319 Core and 15 of 15 Bridge tests, and `ros2-build` passed its colcon tests and the bringup smoke test.
- **Measured in the sim.** Dispatch run 48185989093 on 8b8810c drove `rooms_s2` 20 times and the other five courses once. 99 of 100 goals and 24 of 25 courses passed, with `rooms_s2` at 80 of 80 goals. Every course reached "Nav2 is active", after 27 to 41 s, and no goal was rejected or timed out. Before this PR, about 1 `rooms_s2` run in 7 failed before or outside driving. 6cae993 changed only a test, a type guard and a comment after that run.

## Changes since the previous review

- `lifecycle_up.sh` takes `NODE NAMESPACE [AFTER...]` and prints which node it's still waiting for. `nodes.self_managed()` takes `after` as a tuple, or as one name.
- `nav2.yaml`: `navigators: [navigate_to_pose]`, `default_server_timeout: 100`, and `PoseProgressChecker`.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/133#pullrequestreview-6251528247), [re-review](https://github.com/aic3/auto_rover/pull/133#pullrequestreview-6252317668)):
  - F1 (issue): the multi-node wait test depended on timing. It counts lookups in 6cae993.
  - F2 (question): does dropping `navigate_through_poses` fix run 48130579476? Answered from that run's log: only `compute_path_through_poses` was missing.
  - F3 (suggestion): a single `after` string was split into letters. Fixed in 6cae993.
  - F4 (nitpick): a stale comment in `route_drive.sh`. Fixed in 6cae993.
  - F5 (suggestion, on the results comment): the 0.15 m in the `clutter_s2` stall is by ground truth, while the goal checker uses the estimate, and a slow creep fits a 105 as well as standing still. Noted on issue 129.
  - F6 (issue, non-blocking): the run doesn't prove two of issue 131's modes are gone. Issue 131 stays open for them.
  - F7 (nitpick): one blank line missing in `test_lifecycle_up.py`. Left for the next change to that file.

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

- Find why `clutter_s2` goal 1 stalled 0.15 m from the goal for 10 s and then aborted with "0 poses" (103) after the replan ([issue 129](https://github.com/aic3/auto_rover/issues/129)). We need the estimate's distance to the goal and RPP's commands just before the 105.
- Two of issue 131's modes have no explanation yet: the planner aborting with error 0, and a run where the gate runner logged no goals.
- MCAP recording and the Foxglove layout (PR 134), and the outdoor overlay with the tilt guard (PR 135), are in review.

## Risks and open questions

- The near-goal stall is 1 goal in 100 in this run, so the nightly gate over the six courses can still fail on it now and then.
- 20 runs can't rule out a failure mode that shows up in 1 run in 32. The modes left in issue 131 may still be there.
