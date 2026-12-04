# Status review 0004: slam_toolbox and Nav2

- **Date:** 2026-12-04
- **Stage:** [aic3/auto_rover#51](https://github.com/aic3/auto_rover/pull/51), 5 commits (4 of code, plus this review), 23 code files, +731 / -62 lines
- **Previous review:** [0003](0003-2026-12-04-navigation-collision-monitor.md)

## Accomplished

- **Nav2 and slam_toolbox, configured from the profile.** `navigation:=true` on bringup starts slam_toolbox, `controller_server` (Regulated Pure Pursuit), `planner_server` (NavFn with A*), `behavior_server` (spin, backup, wait) and `bt_navigator`. The controller and behavior server publish `geometry_msgs/Twist` on `cmd_vel/nav`, so their commands still pass through twist_mux and the collision monitor. `params.merged()` fills in the footprint, scan topic, laser range, inflation radius (footprint radius + 0.18 m, so 0.349 m for `twinrover_v1`) and the costmaps' obstacle height (lidar height + 0.2 m, so 0.345 m).
- **The profile caps every Nav2 speed.** `SPEED_LIMITS` lists six speeds, and `cap_speeds()` holds each one to the profile's `max_speed` and `max_yaw_rate`. The outdoor overlay lowers the controller to 0.3 m/s, but no overlay can raise a speed past the profile. RPP runs with `use_dynamic_window: true`, because without it RPP reads only `max_linear_vel` and ignores the angular and acceleration limits. A test checks the caps on every lidar profile.
- **slam_toolbox comes back after a crash.** Its Lyrical release crashes with `bad_weak_ptr` when it bonds to a lifecycle manager (fixed upstream in slam_toolbox#921, not yet released). It now runs outside `lifecycle_manager_navigation`, and `scripts/lifecycle_up.sh` steps it to active on every process start, with a 5 s timeout on each call. We tested that with two SIGKILLs in `ros:lyrical-ros-base`: it read `active` again within about 8 s each time.
- **One base frame.** The EKF used to publish `odom -> base_link`, while the URDF's root is `base_footprint`, so `base_link` had two parents. The EKF now publishes `odom -> base_footprint`, and slam_toolbox, Nav2 and the collision monitor all track `base_footprint`.
- **Contract v1.1.** It adds `map` (`nav_msgs/OccupancyGrid`, published per rover) and spells out `map -> odom -> base_footprint -> base_link`. It also says Nav2 and slam_toolbox internals (costmaps, plans, lifecycle services) aren't part of the contract.
- **ADR 0005 accepted, and a chassis profile.** `variants/chassis.yaml` is `twinrover_v1` with the lidar off, for iteration 1. CI smoke-tests it with the other profiles, so the collision monitor's pass-through path now runs in CI.
- **The smoke test covers navigation.** `smoke_bringup.sh twinrover_v1.yaml --navigation` adds 8 checks to the 11 per profile:
  - slam_toolbox is `active` and `map` has a publisher.
  - The planner, behavior server and bt_navigator are at least `inactive`.
  - The `follow_path`, `compute_path_to_pose` and `navigate_to_pose` actions exist.
  Then it kills slam_toolbox and checks that it comes back. Every check loop stops at a 90 s deadline, so a failure always prints its report.

## Changes since the previous review

- `twinrover_navigation` grew from one launch file and one config to two launch files, three configs (`collision_monitor.yaml`, `slam_toolbox.yaml`, `nav2.yaml`) and an outdoor overlay. It also has `nodes.py` (launch helpers: `lifecycle_manager()`, `self_managed()`) and `scripts/lifecycle_up.sh`. `params.py` gained `load_layers()`, `lookup()`, `nav_files()`, `navigation()`, `cap_speeds()`, `merged()` and `write()`. Its tests grew from 8 to 29, and 2 of those skip on the chassis profile, which has no lidar.
- Tests on 8b98182:
  - `python-tests` ran 138 passed and 3 skipped, plus 29 tool tests.
  - `colcon test` ran 143 tests with 0 failures and 2 skipped.
  - The `--navigation` smoke test passed 19 checks in 20 s. slam_toolbox read `active` again about 9 s after the kill.
- CI runs the navigation smoke test inside the existing profile loop, for `twinrover_v1` only. "Install dependencies" grew from 27 s to about 139 s with the Nav2 packages.
- [ADR 0005](../adr/0005-collision-monitor-without-a-lidar.md) moved from Proposed to Accepted. Contract v1.0 became v1.1. F9 and F10 from review 0003 are done.
- CI failed twice while we built this:
  - On fccc539, the navigation step timed out after 5 minutes with no output, because its check loop could outlast the step.
  - On 76a32de, the new deadline printed the cause: slam_toolbox's `bad_weak_ptr` on activate.
- Review: one review and two re-reviews, 19 findings.
  - F1–F6 were blocking or issues:
    - the CI timeout;
    - RPP ignoring its limits;
    - `/map` outside the namespace;
    - the costmaps dropping every lidar point (`max_obstacle_height` defaults to 0.0);
    - the `base_footprint` gap;
    - a smoke check that behavior_server alone satisfied.
    All were fixed in 76a32de, with a test or smoke check for each.
  - F7–F10 and F12 were suggestions, done in 76a32de: one CI launch instead of two, shared helpers, the inflation radius from the profile, and separate costmap dicts with a round-trip test.
  - F11 (compose the Nav2 servers on the Pi 5) is deferred, and F15 put it on the iteration-2 checklist.
  - F13 was blocking: after a respawn, launch_ros's one-shot configure request could go to the dead process's service and hang. It was fixed in 8b98182 with `lifecycle_up.sh`. That fix caught a second bug in testing: launch won't run the same `ExecuteProcess` twice.
  - F14 (the active and map checks plus the kill test) and F16 (obstacle height from the profile) were done in 8b98182.
  - The second re-review approved with suggestions. F17–F19 move to the `use_sim_time` PR, which edits the same launch files:
    - F17: stop each `lifecycle_up.sh` once its process exits, so a crash loop can't pile up scripts on the Pi 5.
    - F18: the smoke test should print the time since the kill, not since its start.
    - F19: `self_managed(node, namespace, name)` should build the node name itself.
- The PR is about 730 added lines, past our 400-line guide. The first review noted that ADR 0005 with the chassis profile, and slam_toolbox with contract v1.1, could each have been a PR of their own.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 9 |
| Iteration 1 — Rolling chassis | 0 | 6 |
| Iteration 2 — Lidar autonomy | 0 | 6 |
| Iteration 3 — Near-field safety | 0 | 4 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 4 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- Import the URDF generated from `twinrover_v1.yaml`
- Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print tolerance coupons in PLA and TPU; record offsets in the profile
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

### Roadmap changes since the previous review

- Added to Iteration 1 — Rolling chassis: Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Added to Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- Added to Iteration 2 — Lidar autonomy: Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`
- Added to Iteration 2 — Lidar autonomy: Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- Removed or reworded in Iteration 1 — Rolling chassis: Profile with `sensors.lidar.enabled: false`, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Removed or reworded in Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19; set `sensors.lidar.enabled: true` so the collision monitor stops on obstacles

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [ ] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [ ] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [ ] Import the URDF generated from `twinrover_v1.yaml`
- [ ] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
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
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`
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

## Next up

1. **`use_sim_time`** (the owner asked for it next). Add a launch argument that reaches every node from bringup, the collision monitor and navigation. Without it, the collision monitor would treat every sim scan as stale and stop the rover. The same PR takes review findings F17–F19 from this stage.
2. **The Unity package skeleton and `IRosBridge`**, then the URDF import. This needs Unity 6 on the owner's machine to open and test it, until we have a headless Unity CI job.
3. **A CI speedup.** Cache apt and rosdep, or build a prebuilt image, and find out why each launch takes about 11 s to stop.

## Risks and open questions

- **Nothing has driven yet.** CI shows that every node configures and that the actions exist, but with no scan and no odom TF the costmaps never activate. Whether Nav2 plans and drives, and whether these speeds and tolerances suit the rover, waits for the sim. The iteration-0 item "Nav2 + slam_toolbox + EKF running against the sim" stays open.
- **The slam_toolbox workaround.** We undo it once a Lyrical release has slam_toolbox#921. That's on the iteration-2 checklist. Until then, a crash costs a few seconds of `map -> odom`.
- **RPP's dynamic window starts from its own last command, not from measured speed.** After the collision monitor or teleop stops the rover, Nav2 can resume at its last speed instead of ramping up. That matters when we decide on the velocity smoother in iteration 2.
- **Frames in a fleet.** TF frames still have no per-rover prefix, so two rovers would collide in `/tf`. We need a decision, likely an ADR, before the Unity twins hard-code frame names, and well before iteration 6.
- **Twist or TwistStamped.** Nav2, twist_mux and the collision monitor all default to `TwistStamped`, and we switch each back to `Twist` for contract v1.x. We should decide before a contract 2.0.
