# Status review 0078: the outdoor overlay gets a tilt guard and outdoor SLAM settings

- **Date:** 2026-12-09
- **Stage:** [aic3/auto_rover#135](https://github.com/aic3/auto_rover/pull/135), 4 commits besides this review (one is a merge from `main`), 17 files, +403 / -10 lines
- **Previous review:** [0077](0077-2026-12-09-mcap-recording.md)

## Accomplished

- **A tilt guard locks out autonomous driving on a steep lean** ([issue 42](https://github.com/aic3/auto_rover/issues/42)). The new `tilt_guard` node (`twinrover_navigation/scripts/tilt_guard`, rule in `twinrover_navigation/tilt.py`) reads `imu/data` and publishes `tilt_lock` at 10 Hz. It's true while roll and pitch together lean past `max_tilt_deg`, until the lean stays under `clear_tilt_deg` for 1 s. It's also true before the first reading, while the IMU is silent for 0.5 s, and while `imu/data` arrives without an orientation. The guard logs each change of reason once.
- **twist_mux has a `tilt` lock at priority 90**, so it blocks voice, Nav2 and the policy, while teleop (100) can still drive the rover back to level ground. The lock times out after 0.5 s, so a guard that stops publishing locks too.
- **Limits.** `config/base/tilt_guard.yaml` sets 30° and 25° indoors, which only catch a rover tipping over (we estimate it tips at about 55° to the side, not measured). The outdoor overlay sets 20° and 15°, about a 36 % grade. All of these are proposed.
- **slam_toolbox gets an outdoor overlay**: 6 m loop-closure search, 0.3 m between map updates and a 3 s map interval, all proposed until the rover drives a yard. The outdoor speed limits and the shared local EKF were already in place, so `docs/iterations.md` ticks the overlay item.
- **Contract 2.3** adds `tilt_lock`, and says `imu/data` must carry an orientation. `record:=true` records `tilt_lock`.
- **Tests.** `test_tilt.py` has 30 tests, including that every profile's IMU sits level and that the outdoor slam values reach the merged parameters. The bringup smoke test checks for every profile that `tilt_lock` is on with no IMU running and that the guard didn't crash. CI at 34feb1a passed all 6 required jobs: `python-tests` ran 497 passed and 3 skipped in the packages and 150 passed and 22 skipped in `tools`, and `ros2-build` printed "tilt_lock is on with no IMU" for all four profiles. In the `sim` job, `clutter_s1` passed 4 of 4 goals with the guard in the loop, so the Unity IMU reads level through it, and the recording held 71,794 messages on 22 topics.

## Changes since the previous review

- New `tilt.py`, `scripts/tilt_guard`, `config/base/tilt_guard.yaml`, `config/env/outdoor/tilt_guard.yaml` and `config/env/outdoor/slam_toolbox.yaml`. `collision_monitor.launch.py` starts the guard for every profile.
- `docs/ros2-contract.md` goes to version 2.3.
- `tools/test_tf_remaps.py` counts 10 launch nodes, with `foxglove_bridge` from PR 134 and `tilt_guard` from here.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/135#pullrequestreview-6251869201), re-reviews [1](https://github.com/aic3/auto_rover/pull/135#pullrequestreview-6252243772), [2](https://github.com/aic3/auto_rover/pull/135#pullrequestreview-6252364603) and [3](https://github.com/aic3/auto_rover/pull/135#pullrequestreview-6252571316)):
  - F1 (issue): `.warn` doesn't exist in Lyrical's rclpy, so the guard crashed when it locked. Fixed to `.warning` in 0257e4f.
  - F2 (issue): the smoke test only looked for a publisher. It checks the value and for a traceback now.
  - F3 (issue): with `timeout: 0` a crashed guard left its last `false` in force. The lock times out after 0.5 s.
  - F4 (suggestion): a separate reason for a missing orientation. Done in 0257e4f and tested in cdbeb1e.
  - F5 (suggestion): test that every IMU sits level. Done.
  - F6 (suggestion): test the outdoor slam values in the merged parameters. Done.
  - F7 (nitpick): a redundant comparison. Removed.
  - F8 (issue): the guard logged only when the lock turned on or off. It logs each change of reason now, in cdbeb1e.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 2 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 1 | 4 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)

### Roadmap changes since the previous review

- Added to Iteration 7 — Outdoor (done): Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`. The outdoor values are proposed until the rover drives a yard
- Removed or reworded in Iteration 7 — Outdoor: Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`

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
- [ ] `rmw_zenoh` with routers; namespaces from profiles
- [ ] Decide how the rovers share one `map` frame: localize in one saved map, or merge the rovers' maps ([ADR 0006](adr/0006-per-rover-tf-topics.md))
- [ ] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events`
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

#### Iteration 7 — Outdoor

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [x] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`. The outdoor values are proposed until the rover drives a yard
- [ ] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Unity terrain worlds with walls and fences in lidar range, and sun-degraded ToF ([issue 43](https://github.com/aic3/auto_rover/issues/43)). That's the first time the tilt guard sees a slope in the sim.
- Zenoh, the fleet coordinator and N rovers in Unity ([issues 36 to 38](https://github.com/aic3/auto_rover/issues/36)).

## Risks and open questions

- Every tilt limit and outdoor slam value is proposed. None has met a real slope.
- The guard reads the IMU's orientation. If iteration 1's firmware publishes none, it locks autonomy for good, and logs "imu/data has no orientation".
