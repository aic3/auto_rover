# Status review 0025: The Nav2 servers come up with lifecycle_up.sh

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#74](https://github.com/aic3/auto_rover/pull/74), 6 commits (5 of code, tests and docs, and this review), 13 files, before this review
- **Previous review:** [0024](0024-2026-12-05-unity-tof-twin.md)

## Accomplished

- **A lost lifecycle reply can't stall Nav2 any more.** In CI run 47577188645, on PR 73, `planner_server` lost its configure reply. `lifecycle_manager_navigation` sends each transition once, so it never configured `behavior_server` or `bt_navigator`, and bringup for `variants/scout.yaml` failed on a PR that changed nothing on the ROS side. Each Nav2 server (controller, planner, behavior and bt_navigator) is now brought to active by `lifecycle_up.sh` each time its process starts, which retries every transition with a 5 s timeout. The manager is gone.
- **One way to bring a lifecycle node up.** slam_toolbox, the collision monitor and the four Nav2 servers all use `self_managed()` now. The unused `lifecycle_manager()` helper and the `nav2_lifecycle_manager` dependency are removed.
- **No bonds nothing reads.** The four servers and the collision monitor set `bond_heartbeat_period: 0.0`, so they skip the bond and its 10 Hz heartbeat. CI's topic list no longer has `/<namespace>/bond`.
- **The smoke test checks more.** `behavior_server` must reach active, and the test kills it once and checks that it's active again: 10 s for `twinrover_v1.yaml` and 17 s for `variants/scout.yaml` on df47a0a.

## Changes since the previous review

- `navigation.launch.py` gives each Nav2 server `self_managed`, and `lifecycle_manager_navigation` is gone. `nodes.py` loses `lifecycle_manager()`, and `package.xml` loses `nav2_lifecycle_manager`.
- `config/base/nav2.yaml` and `config/base/collision_monitor.yaml` set `bond_heartbeat_period: 0.0`. `test_params.py` checks all five.
- `smoke_bringup.sh` checks the planner by its `compute_path_to_pose` action, `behavior_server` as active, and `bt_navigator` as configured, and kills `behavior_server` once.
- `docs/iterations.md` ticks the iteration 2 item to bring the Nav2 servers up with `lifecycle_up.sh`, and drops the item to move slam_toolbox back under a manager, since none is left.
- Carry-over from the PR 62 review, F6: the extra blank line in `test_lifecycle_up.py` is gone.
- Tests on 5610917 in CI (run 47582099301): all 6 jobs passed. 164 Python tests passed and 3 skipped (6 new), 51 tool tests passed and 5 skipped, 6 coupon tests passed in the `cad` job, 196 dotnet tests passed, the compile check built with 0 warnings and 0 errors, and the ROS 2 build job ran 171 tests with 2 skipped and 0 failures, then passed bringup for all 4 profiles. Both navigation profiles logged that `bt_navigator` waits for the planner.
- `lifecycle_up.sh` takes a third argument, a node that must be active first, and waits for it with no deadline before it sends activate. `bt_navigator` waits for the planner. A new test in `test_lifecycle_up.py` checks that no activate goes out early and that the wait doesn't count toward the limit, and each of 2 one-line breaks of the script fails it.
- `smoke_bringup.sh` checks in the launch log that `bt_navigator` waits for the planner and never logs `Error loading BT`, and `lifecycle_up.sh` sleeps 4 s between passes while it waits.
- Review: one review and five re-reviews, 11 findings.
  - F1: the smoke test accepted inactive for `behavior_server` and `bt_navigator`. `behavior_server` is checked as active now. Checking `bt_navigator` as active failed on 37e9680 and showed why it can't be in CI (see Risks), so it stays at configured, with the reason in the script.
  - F2: the slam_toolbox item asked to turn on a bond nothing would read. It's gone, and the comments say no manager runs.
  - F3: the servers published bond heartbeats nothing read. They're off.
  - F4: three edited comments ran past 100 characters. They're rewrapped.
  - F5: the new collision monitor test found its YAML through `params.__file__`, which points into the install tree under `colcon test`, so `ros2-build` failed on cd6e534. It uses `SHARE` now.
  - F6: the `configured` check kind looked unused after F1. `bt_navigator` uses it again, and its comment says so.
  - F7: `bt_navigator` couldn't reach active in CI, which F1's check made fail. It's checked as configured again.
  - F8: `lifecycle_up.sh` gave up on `bt_navigator` after 120 s, so if TF came later than that, it would stay inactive and reject every goal. It now waits for the planner with no deadline.
  - F9: a green run couldn't show that `bt_navigator` waits for the planner, because the launch log is printed only on failure. The smoke test now looks for the wait in the log.
  - F10: while it waits, each pass starts two `ros2` CLI processes, with no limit. It now sleeps 4 s between passes while waiting. Each pass also waits up to 5 s for the planner's blocked lifecycle service, so a pass takes about 10 s.
  - F11: the docs gave the wait's poll interval wrong. This review says what the code does. The CHANGELOG's "polling every 5 s" gets the same fix in the next PR.

## Risks

- **`bt_navigator` never reaches active in CI.** Loading its tree needs the planner's `is_path_valid` service, which the planner offers only once it's active, and that needs TF. The old manager never activated it in CI either. In the sim, `lifecycle_up.sh` activates it once the planner is active, but we haven't seen that happen. The first gate run in Unity will show it.
- A lost reply is intermittent. One green run shows the servers come up and that `lifecycle_up.sh` brings one back, not that a lost reply can never stall bringup.
- `lifecycle_up.sh` stops asking after 120 s. A controller or planner activate already sent keeps waiting on TF inside the node, so we expect it to finish when TF comes, but we haven't seen that with TF arriving after 120 s.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- The encoder twin (`wheel/odom` and `joint_states`), Core first. It completes the sensor twins item.
- A Bridge round-trip test for `MessageMap`, so a swapped argument fails.
- Carry-over: PR 63 F8.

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

- Added to Iteration 2 — Lidar autonomy (done): If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too (it did in run 47577188645)
- Removed or reworded in Iteration 2 — Lidar autonomy: If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too
- Removed or reworded in Iteration 2 — Lidar autonomy: Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921). `lifecycle_up.sh` stays for the collision monitor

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
