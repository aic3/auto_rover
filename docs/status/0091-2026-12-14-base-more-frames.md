# Status review 0091: Add IMU, STATUS and wheel/odom to the ESP32 link

- **Date:** 2026-12-14
- **Stage:** [PR 152](https://github.com/aic3/auto_rover/pull/152), 3 commits, 14 files, +538 / -44 lines before this review
- **Previous review:** [0090](0090-2026-12-14-twinrover-base.md)

## Accomplished

- **Two new frame types** ([docs/base-protocol.md](../base-protocol.md)), asked for by the owner as work that needs no hardware. `IMU` (0x03) carries the BNO085's quaternion, angular velocity and specific force as 10 f32. `STATUS` (0x04) carries one flags byte: `BUMPER_LEFT` 0x01, `BUMPER_RIGHT` 0x02, `E_STOP_BUTTON` 0x04 and `E_STOP_RC` 0x08. The protocol stays at version 1, because an old reader drops types it doesn't know. The tests read the doc's type table and its new flags table.
- **`base_bridge` publishes four more topics.**
  - `imu/data` in the profile's `imu_link`, on sensor-data QoS, with covariances from the profile's `*_std` params. It normalizes the quaternion and drops a frame with no usable orientation.
  - `bumper` and `e_stop` as `std_msgs/Bool` from the flags.
  - `wheel/odom` from the `WHEEL_STATE` frames, with the Unity encoder twin's model and covariances. The tests check the covariances against the C# source text.
- **Odometry that survives a real link.** A wheel angle wraps, so a change is known only up to whole turns. After frames that the seq numbers show as lost, or a skipped non-finite frame, we take each change nearest what the wheel speeds predict. At v1's 13 rad/s, a 0.30 s gap turns a wheel 3.9 rad, more than half a turn, and the test gets the true 0.195 m. Frames that were only delayed don't use the prediction, so a 0.30 s stall followed by a burst of 15 frames gives the true 0.312 m. The odometry starts over after a new UDP address or 1 s of silence, which is what an ESP32 restart looks like.
- **The `--base` smoke test** now checks the new topics, that tilt_guard clears `tilt_lock` on the fake ESP32's level IMU, and that commands with an old stamp are dropped (PR 150 review, F5). The fake sends all four frame types.

## Changes since the previous review

- **Contract 2.7**, additive: `twinrover_base` is the real source of `imu/data`, `wheel/odom`, `bumper` and `e_stop`.
- `twinrover_base` gains `odometry.py` and `imu.py`, and depends on `nav_msgs` and `std_msgs`. `Base.feed` reports frames lost since the last `WHEEL_STATE`, and `link.restarted()` decides when the counts start over.
- Docs: `docs/base-protocol.md` (the new types, the flags table and a frame-to-topic table), the `twinrover_base` README, CHANGELOG, and a new checked item in `docs/iterations.md`.
- `test_base.py` has 108 tests, 31 more than on `main`.
- CI on 029b511, the last reviewed commit: all six required jobs passed, and so did `sim`. `python-tests` ran the ros2_ws tests with 723 passed and 4 skipped, and the `tools` tests with 189 passed and 22 skipped. `unity-core` ran 382 core tests and 15 bridge tests. In `ros2-build` job 151382252483, the `--base` smoke test for `variants/chassis.yaml` passed 23 checks, including "base_bridge publishes the fake ESP32's battery, wheels, odometry, IMU and e-stop, drops old commands, and sends it 20 wheel commands".

Review findings ([review 6324411532](https://github.com/aic3/auto_rover/pull/152#pullrequestreview-6324411532), [re-review 6324447217](https://github.com/aic3/auto_rover/pull/152#pullrequestreview-6324447217) and [re-review 6324498785](https://github.com/aic3/auto_rover/pull/152#pullrequestreview-6324498785), the last approving pending CI, which then passed):

| ID | Finding | Handled |
| --- | --- | --- |
| F1 | The odometry reset only on a new UDP address, so a restarted ESP32 on serial or the same port made the pose jump | `link.restarted()` also fires after 1 s of silence, 1bc2aeb. Resolved |
| F2 | A wheel that turned more than half a turn between frames aliased backward | Unwrap around the speed prediction, 1bc2aeb. Resolved |
| F3 | The smoke test's drop grep could match other warnings | Grep only `dropped a cmd_vel [0-9.]+ s old`, 1bc2aeb. Resolved |
| F4 | The prediction used the arrival gap, so a burst after a stall jumped the pose one wheel turn (0.509 m against 0.195 m) | Predict only after lost or skipped frames, 029b511. Resolved |

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 4 | 9 |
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

- Added to Iteration 1 — Rolling chassis (done): Frame types for the IMU, bumper and e-stop, and `wheel/odom` from the wheel frames, published by `twinrover_base` ([docs/base-protocol.md](base-protocol.md)), so the firmware has a message for every sensor it reads in iteration 1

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
- [ ] Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, and the Pi link from [docs/base-protocol.md](base-protocol.md) ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- [x] `twinrover_base` package: the ESP32 link over serial and UDP, joint_states, battery ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- [x] Frame types for the IMU, bumper and e-stop, and `wheel/odom` from the wheel frames, published by `twinrover_base` ([docs/base-protocol.md](base-protocol.md)), so the firmware has a message for every sensor it reads in iteration 1
- [ ] Measure command latency over Wi-Fi and set the stale-command limit `drive.cmd_max_age_s` in the profile (proposed 0.3 s, [ADR 0007](adr/0007-stamped-velocity-commands.md))
- [ ] Set the firmware watchdog timeout as `drive.cmd_timeout_s` in the profile and read it in the Unity drive twin (proposed 0.5 s, `DriveCommand.DefaultArrivalTimeout`), along with measured wheel drive damping and force limit
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- [x] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [x] Apply the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap on the rover. `twinrover_base` does it on the Pi (ADR 0011), and its tests use the dotnet tests' numbers, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
- [ ] Measure the battery: its capacity and its resting voltage against charge, for `power.battery` in the profile (proposed from typical 18650 curves)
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

- [ ] Enclosure for the MK3S; ASA and TPU tolerance coupons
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

1. **Iteration 0's coupon.** This needs the owner's RViz check (#1, phase A) and the `hole_offset` and `insert_bore` measurements from the PLA coupon on the MK3S (#7).
2. **Iteration 1 firmware** (#11). The ESP32 side of `docs/base-protocol.md`, now with all five frame types: COBS and CRC-16, the wheel PID on `WHEEL_CMD`, the arrival watchdog, the BNO085, bumpers and e-stops. It needs the ESP32-S3 and the parts in [issue 148](https://github.com/aic3/auto_rover/issues/148) to run on hardware.
3. **Small follow-ups from a duplicate branch** built in another session and dropped in favor of this PR: log which source turned the e-stop on, treat a seq or wheel-angle jump as an ESP32 restart too, and have the `--base` smoke test set the fake's bumper and e-stop bits and check that the topics read true.

## Risks and open questions

- Nothing has run against a real ESP32, a BNO085 or over Wi-Fi. The fake ESP32 runs on localhost and always sends a level IMU and clear flags.
- If frames are both lost and delayed by a stall over 0.24 s at top speed, the prediction uses the stalled arrival gap and can pick the wrong turn count. The EKF reads only the twist from `wheel/odom`, so this bends only the raw pose.
- twist_mux's `e_stop` lock has `timeout: 0.0`, so if `base_bridge` dies while `e_stop` reads false, commands keep passing. The ESP32's watchdog still stops the motors.
- An ESP32 that restarts in under 1 s on serial, or on the same UDP address, isn't seen as a restart, so one odometry step can jump. Item 3 under Next up would catch it.
- The covariances for `wheel/odom` and `imu/data` are the Unity twins' proposed values. Iteration 1's system identification measures them.
