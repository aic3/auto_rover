# Status review 0074: rooms_s2 goal 3 keeps clear of the wall 5 door jamb

- **Date:** 2026-12-08
- **Stage:** [aic3/auto_rover#130](https://github.com/aic3/auto_rover/pull/130), 6 commits besides this review, 9 files, +213 / -10 lines
- **Previous review:** [0073](0073-2026-12-08-smac-2d-planner.md)

## Accomplished

- **Found where `rooms_s2` goal 3 jammed** ([issue 128](https://github.com/aic3/auto_rover/issues/128)). It was the doorway in wall 5, not wall 6 as the issue said. Both failures on `main` came 6 s after goal 2 and 4.08 and 4.19 m from goal 3, and the only place on the way that far from the goal is the wall 5 doorway at x = 3.63 m, y 0.92 to 1.82 m. The planner's inflation ended 0.349 m from a wall, so Smac 2D saw no cost past that and its plans hugged the end of the wall. RPP's 0.2 to 0.45 m lookahead cut the corner, and then RPP, Spin and BackUp all refused to move.
- **The planner's costmap inflates further.** `params.py` gives the global costmap `PLANNER_INFLATION_MARGIN`, 0.38 m past the turning radius, so 0.549 m for `twinrover_v1`, and `nav2.yaml` sets its `cost_scaling_factor` to 3.0. The cost at the middle of a 0.9 m doorway is now about 93 of 252, against 48 with 5.0. The local costmap keeps 0.349 m and 5.0, so RPP's collision check and speed scaling don't change.
- **The backup recovery can leave a door jamb.** With the inflation alone, goal 1 jammed once in 12 runs against the other end of wall 5, at (3.85, 1.00). bt_navigator now runs `twinrover_navigation/behavior_trees/navigate_to_pose.xml`, Nav2's lyrical default tree with BackUp moved before Spin and run with `disable_collision_checks="true"`. Its commands still pass through twist_mux and the collision monitor. The tree's ID is `TwinRoverNavigateToPose`, since bt_navigator skipped Nav2's tree as a duplicate when ours shared its ID. No CI run has needed the backup yet.
- **A failed goal logs where it left the rover**, as "stopped at (x, y) facing N deg" on the gate runner's line. That's how we placed the goal 1 jam.
- **Verified in CI.** In sim runs 48130579476, 48142905586 and 48152555144, goal 3 never jammed in 30 `rooms_s2` runs that drove, against 2 jams in 8 runs on `main`. It aborted once, at once, while the rover was still stuck from the goal 1 jam. Run 48152555144, with both changes, passed goal 3 in 10 of 10. The other five courses passed all 40 goals in two runs. `rooms_s2` goals took 40.5 to 42.6 s on average per run, against 49.4 s in run 47978129432, and the other courses' goals 24.0 to 26.2 s against 32.6 s. The slowest took 78.2 s of the 120 s limit.
- **Tests.** `test_params.py` computes Nav2's inflation cost at the middle of a doorway from the merged parameters, and checks the behavior tree file, its ID, its recovery order and the path `params.for_launch()` gives bt_navigator. `test_gate.py` checks the stop note and the yaw round trip. CI at 89a0458 passed `prose`, `profiles-and-urdf`, `python-tests`, `cad` and `unity-core`: 446 package tests passed with 3 skipped, and 138 tool tests passed with 22 skipped. `ros2-build` and `sim` were still running when this was written.

## Changes since the previous review

- `twinrover_navigation`: `params.py` gains `PLANNER_INFLATION_MARGIN`, `behavior_tree()` and `for_launch()`, which `navigation.launch.py` now calls. The new `behavior_trees/` folder is installed with the package.
- `nav2.yaml`: the global costmap's `cost_scaling_factor` is 3.0.
- `twinrover_eval/gate_runner.py`: `stop_note()` and `yaw_of()`.
- New issues: [129](https://github.com/aic3/auto_rover/issues/129) (goal 0 can abort at the goal while turning to its heading, also seen on `main` in nightly run 48073911572) and [131](https://github.com/aic3/auto_rover/issues/131) (runs that fail before or outside driving: servers not ready, a planner abort with no error, a 107 timeout).
- Review findings ([review](https://github.com/aic3/auto_rover/pull/130#pullrequestreview-6248033082), [re-review](https://github.com/aic3/auto_rover/pull/130#pullrequestreview-6250135663), [second re-review](https://github.com/aic3/auto_rover/pull/130#pullrequestreview-6250213869)):
  - F1 (issue): 9 clean runs weren't enough evidence. Two more runs added 21 `rooms_s2` drives.
  - F2 (suggestion): the doorway test didn't read `cost_scaling_factor`. It now computes the cost, in 6e51f37.
  - F3 (nitpick): `yaw_of` moved next to `_yaw_quaternion`, with a round-trip test, in 6e51f37.
  - F4 (nitpick): the `nav2.yaml` comment gives the numbers, in 6e51f37.
  - F5 (issue): the goal 3 count was one off and the backup was described as working. Corrected in 89a0458.
  - F6 (suggestion): the behavior tree merge had no test. Moved into `params.for_launch()` with a test, in 89a0458.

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

1. Watch the nightly gate on `main`. Goal 3 should pass now, and a failed goal logs where it stopped.
2. Fix the remaining nightly failures: goal 0 aborting at the goal ([issue 129](https://github.com/aic3/auto_rover/issues/129)) and the start-up and timeout failures ([issue 131](https://github.com/aic3/auto_rover/issues/131)), about 1 `rooms_s2` run in 7 between them.
3. Measure the PLA coupon's hole and insert rows, the last open iteration 0 item.

## Risks and open questions

- **The unchecked backup hasn't been seen working.** No CI run needed it. If the collision monitor sees a jamb inside the footprint, it may still stop the backup.
- **The real rover would back 0.30 m without the backup's own check**, guarded only by the collision monitor and its lidar. That's fine while the LD19 sees all round, but `variants/chassis.yaml` runs with the lidar off, so it must not run Nav2 recoveries unattended.
- **`navigate_through_poses` still uses Nav2's tree** with the checked backup. Nothing drives it today, but waypoint routes would meet the same jamb.
- **The nightly gate can still go red** on issues 129 and 131.
- **Not verified on hardware or on the owner's PC.** Only CI's sim runs are measured.
