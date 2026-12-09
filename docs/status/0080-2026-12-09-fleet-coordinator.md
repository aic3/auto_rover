# Status review 0080: the fleet layer, with each rover's costmaps marking the others

- **Date:** 2026-12-09
- **Stage:** [aic3/auto_rover#138](https://github.com/aic3/auto_rover/pull/138), 3 commits besides this review, 29 files, +676 / -19 lines
- **Previous review:** [0079](0079-2026-12-09-outdoor-yards.md)

## Accomplished

- **Contract 2.4 and the fleet messages** ([issue 37](https://github.com/aic3/auto_rover/issues/37)). `twinrover_interfaces` gains `RoverPose` (a rover's name, its `base_footprint` in `map` and its circumscribed radius) and `FleetEvent` (found object, need help, blocked, lost contact, back in contact). `/fleet/poses` and `/fleet/events` are reliable and volatile, with a depth of 10.
- **`twinrover_fleet`.** Each rover's `fleet_member`, which bringup starts with `navigation:=true`, publishes its pose at 2 Hz and turns the other rovers heard from in the last 2 s into points every 5 cm around their footprints on `fleet/peers`. It reports "blocked" when Nav2 aborts a goal that no newer goal preempted. `fleet_coordinator` runs on the base station and reports a rover lost after 3 s without a pose. The numbers in `config/fleet.yaml` are proposed.
- **Both costmaps mark the peers.** The obstacle layers get a marking-only `fleet` source with `sensor_frame: base_footprint` and a 3 m range. Old marks stay until a lidar return or a clear-costmap recovery clears them.
- **Recordings and CI.** Recordings include `/fleet/poses` and `/fleet/events`, and the sim drive fails if the recording has no `/fleet/poses`. With `--navigation`, the bringup smoke test checks `fleet_member`'s publishers and subscription.
- **Tests.** CI at 61e4037 passed all 7 push jobs. `python-tests` ran 562 passed and 3 skipped in the packages and 161 passed and 22 skipped in `tools`. `ros2-build`'s `colcon test` ran 568 tests with 0 failures, and the smoke test passed for all 4 profiles, with 27 checks for `twinrover_v1.yaml --navigation`. The `sim` job drove `clutter_s1` 4 of 4 with `fleet_member` running. `test_fleet.py` has 20 tests.
- **Not verified.** Only one rover has driven. No sim run has two rovers, so the peer marks, the 3 m range and the lost-contact timing are untested against a real peer. That waits for N rovers in Unity ([issue 38](https://github.com/aic3/auto_rover/issues/38)) and a shared `map`.

## Changes since the previous review

- New package `ros2_ws/src/twinrover_fleet/` and messages `RoverPose.msg` and `FleetEvent.msg`. `docs/ros2-contract.md` goes to 2.4.
- `nav2.yaml`: both obstacle layers read `observation_sources: scan fleet`. `bringup.launch.py` includes `member.launch.py` with navigation. `record.yaml` and `recording.py` add the fleet topics.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/138#pullrequestreview-6253684522), re-reviews [1](https://github.com/aic3/auto_rover/pull/138#pullrequestreview-6253946044) and [2](https://github.com/aic3/auto_rover/pull/138#pullrequestreview-6254025231)):
  - F1 (issue, blocking): with the cloud's origin at `map`'s origin, the local costmap's 3 m window dropped the whole cloud. Fixed with `sensor_frame: base_footprint`, a 3 m range, and the cloud stamped with the rover's own TF stamp.
  - F2 (issue): marks don't expire with `stale_s`. Documented in the README, `fleet.py` and `fleet.yaml`.
  - F3 (issue): a preempted goal read as "blocked". `AbortWatch` skips aborts while another goal is accepted or executing, with a new test.
  - F4 (question): `fleet/peers` is internal, and the contract says so.
  - F5 (suggestion): smoke checks for `fleet_member`. Added.
  - F6 (nitpick): spacing comment fixed, unused `yaw()` dropped.
  - F7 (issue): a lidar miss reads +Inf and clears nothing. The docs say so.
  - F8 (nitpick): CHANGELOG and PR description updated.
  - F9 (suggestion): `fleet_member` used 3.5 % to 7.2 % of a core in the sim, 5.1 % at 61e4037. Filed as [issue 139](https://github.com/aic3/auto_rover/issues/139).
  - F10 (nitpick): "no mark is out of the lidar's reach" should say every mark starts within it. Left for the next fleet change.
  - ros2-build failed once at 633753d in the `variants/chassis.yaml` smoke test, with lifecycle calls unanswered for 5 s, which looks like [issue 116](https://github.com/aic3/auto_rover/issues/116). It passed at 61e4037 with no change to the launch.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 2 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 1 | 4 |
| Iteration 7 — Outdoor | 2 | 4 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)

### Roadmap changes since the previous review

- Added to Iteration 6 — Second rover, fleet (done): `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. Two rovers haven't driven together yet, in the sim or for real
- Removed or reworded in Iteration 6 — Second rover, fleet: `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events`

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
- [x] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. Two rovers haven't driven together yet, in the sim or for real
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

- `rmw_zenoh` with routers ([issue 36](https://github.com/aic3/auto_rover/issues/36)).
- Unity spawns N rovers from profiles ([issue 38](https://github.com/aic3/auto_rover/issues/38)), so two rovers can drive together and test the peer marks.
- Decide how the rovers share one `map` frame. Until then `/fleet/poses` from different rovers don't line up.

## Risks and open questions

- Peer marks in open ground stay until a recovery clears them, which could slow a rover behind a peer that drove off. A layer that forgets marks on its own may be needed once two rovers drive.
- `fleet_member`'s CPU use is high for a 2 Hz node ([issue 139](https://github.com/aic3/auto_rover/issues/139)).
- The smoke-test lifecycle timeout of issue 116 came back once.
