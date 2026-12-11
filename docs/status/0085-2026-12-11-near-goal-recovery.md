# Status review 0085: recover from near-goal 0-poses plans and empty planner aborts

- **Date:** 2026-12-11
- **Stage:** [aic3/auto_rover#144](https://github.com/aic3/auto_rover/pull/144), 2 commits besides this review, 8 files, +205 / -12 lines
- **Previous review:** [0084](0084-2026-12-09-two-rovers-in-sim.md)

## Accomplished

- **Error 103 near the goal gets a recovery** ([issue 129](https://github.com/aic3/auto_rover/issues/129)). Since PR 133, the sim job drove 224 goals in 42 runs and 222 passed. One failure was issue 129 again: in run 48416426169, `clutter_s1` goal 2 got a 106 "collision ahead" 0.25 m from the goal and, 0.17 s later, 103 "Resulting plan has 0 poses in it", and the goal aborted at once. All four logged 103s came right after a 105 or 106, 0.11 to 0.25 m from the goal. Nav2 runs no recovery for 103, so `navigate_to_pose.xml` now sends it to the round robin: clear the costmaps, back up 0.30 m, spin, wait.
- **A planner abort with error 0 gets a retry** ([issue 131](https://github.com/aic3/auto_rover/issues/131)). That's what ended `rooms_s2` goal 1 in run 48142905586. The planner's own recovery now clears the global costmap and plans again for 0, as for Nav2's 200, 207 and 208.
- **Why the tree needed `AreErrorCodesPresent`.** Nav2's `WouldAControllerRecoveryHelp` and `WouldAPlannerRecoveryHelp` set their codes in their constructors and ignore `error_codes_to_check`. `test_near_goal_and_empty_planner_aborts_get_a_recovery` checks both lists and fails if a `WouldA...` node is given one.
- **The other issue 131 mode is explained.** The run where the gate runner logged no goals (run 48142905586, 10th `rooms_s2`) was `bt_navigator` stuck inactive with `navigate_through_poses` loaded, which PR 133 fixed.
- **A failed goal's log line says why.** The gate runner adds Nav2's error code and message ("Nav2 gave no error code" for an empty abort), its estimate's distance from the goal and from ground truth, and the mean and largest commanded (`cmd_vel/nav`) and measured (`odometry/filtered`) speeds over the last 10 s, the progress checker's window. The CI job's Nav2 extract now matches each server's process, not its node, so `transformPoseInTargetFrame`'s TF errors show in the job log.
- **Measured.** Dispatched [run 48704712297](https://github.com/aic3/auto_rover/actions/runs/48704712297) on 2958c34 drove `rooms_s2`, `clutter_s1` and `clutter_s2` 6 times each and passed all 72 goals. No goal failed, so the new recovery path and log line didn't run in CI.
- **Tests.** CI on the reviewed commit 24e1e2f passed `prose`, `profiles-and-urdf`, `python-tests`, `cad`, `unity-core` and `ros2-build`. `python-tests` ran 595 passed and 3 skipped in the packages and 184 passed and 22 skipped in `tools`. `ros2-build`'s `colcon test` ran 602 tests with 0 failures and 2 skipped. New tests: 1 in `test_params.py`, 3 in `test_gate.py`, and one more check in `test_ci_nav2_courses.py`.

## Changes since the previous review

- `twinrover_navigation/behavior_trees/navigate_to_pose.xml` swaps two `WouldA...RecoveryHelp` conditions for `AreErrorCodesPresent`. The rest of the tree still matches Nav2's lyrical tree.
- `twinrover_eval/gate_runner.py` reads `cmd_vel/nav`, `odometry/filtered` and the action's feedback. `twinrover_eval` now depends on `nav_msgs`.
- `tools/ci_nav2_courses.sh` matches Nav2 warnings and errors by process.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/144#pullrequestreview-6292390670), [re-review](https://github.com/aic3/auto_rover/pull/144#pullrequestreview-6292482690)):
  - F1 (suggestion): an aborted goal with error 0 got no error note. Fixed in 24e1e2f, it now says "Nav2 gave no error code".
  - F2 (nitpick): a third copy of the angle wrap. Withdrawn by the reviewer, since it would touch the shared course reader for one line.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 2 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 3 | 2 |
| Iteration 7 — Outdoor | 2 | 4 |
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
- [x] MCAP recording with metadata: `record:=true` on bringup, checked on every CI drive in the sim. The firmware version joins the metadata once iteration 1's firmware publishes it
- [ ] Foxglove layout: open `twinrover_bringup/foxglove/twinrover.json` on a recording and check that the 3D panel finds the transforms on `/rover_1/tf`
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
- [x] `rmw_zenoh` with routers; namespaces from profiles: `router.launch.py`, one router per host, and CI's smoke test across two routers. Not yet run over Wi-Fi
- [x] Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. CI's sim job starts two rovers in a saved map of `clutter_s1` and drives one of them (`scripts/fleet_drive.sh`). Not yet tried on hardware
- [x] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. In the sim, `rover_1` drives `clutter_s1` with `scout` standing beside the start. Two rovers haven't driven together for real, or both moving at once
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

#### Iteration 7 — Outdoor

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [x] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`. The outdoor values are proposed until the rover drives a yard
- [x] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF: the `yard` courses of `gates/iteration7.yaml`. The ToF's loss of range and noise in sunlight are proposed until we measure them in a yard
- [ ] Keep a tilted lidar's ground returns out of the map and costmaps ([issue 137](https://github.com/aic3/auto_rover/issues/137)). In the first sim drive of the yards, `yard_s2` failed goal 0 with "no valid path found" on a hill's slope, and `yard_s1` and `yard_s3` passed
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Watch the nightly gate. If a goal fails now, its log line shows whether Nav2 commanded no motion or the rover didn't follow, and whether a TF error came before a 103.
- Find out why the 103 happens, if the next one shows a `transformPoseInTargetFrame` error. Then fix the cause, not just the recovery.
- Keep a tilted lidar's ground returns out of the yard maps ([issue 137](https://github.com/aic3/auto_rover/issues/137)), the one other failure since PR 133.

## Risks and open questions

- The cause of 103 isn't verified. We think a failed TF transform puts the new plan's first pose at `odom`'s origin, because Nav2's `FeasiblePathHandler` ignores the transform's result. The 72-goal run hit no 103, so the recovery itself hasn't run in CI yet.
- A recovery costs time. A goal that hits 103 now spends a few seconds clearing and backing up, inside the gate's 120 s limit.
- Nav2 doesn't reset `follow_path_error_code` between attempts, so a stale 103 or 105 can send a planner failure no recovery fixes through the round robin until its 6 retries run out. Upstream's tree does the same with 105. It's slower, not unsafe.
- Issue 129 also asked why the rover stalls near the goal before the 105. The new log line is there to show it, so the issue stays open until a failure gives us that line.
