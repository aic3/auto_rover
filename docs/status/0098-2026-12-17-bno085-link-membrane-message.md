# Status review 0098: Drop the unavailable BNO085 Amazon link, and fix the membrane test message

- **Date:** 2026-12-17
- **Stage:** [PR 162](https://github.com/aic3/auto_rover/pull/162), 1 commit, 3 files, +3 / -2 lines before this review
- **Previous review:** [0097](0097-2026-12-15-p04-rb-membrane.md)

## Accomplished

- **The BOM's BNO085 row** drops its Amazon link. The owner found it unavailable on 2026-12-16, and Adafruit 4754 was in stock at $29.50 that day. The row's cost doesn't change.
- **The membrane test** now gives its message, "no membrane under the plate's holes", on the volume assert. This is F4 from the PR 160 re-review.

## Since the previous review, outside this PR

- Printed: the P02 lid (11 h 22 min) and an rB pod, whose bore came out clean, as the owner reported. The rA pod's neck fits the tub's slot.
- A print of two rB pods stopped when the OctoPrint Pi restarted at 14:20:54 on 2026-12-16, about 2 h 32 min in. OctoPrint's log shows no error before the restart, and the Pi logged no undervoltage. We don't know why it restarted. The two pods were reprinted from the start at 14:39.
- The owner ordered the 4 gearmotors from RobotShop on 2026-12-16 ([issue 148](https://github.com/aic3/auto_rover/issues/148)).

## Changes since the previous review

- `docs/bom.md`, `tools/test_parts.py` and the CHANGELOG.
- Tests: locally, `pytest tools` gave 217 passed. With `MEMBRANE = 0`, the test fails with the new message.
- CI on e5f986d, the reviewed commit: all seven jobs passed.

Review: [6392651983](https://github.com/aic3/auto_rover/pull/162#pullrequestreview-6392651983), approving with no findings.

## Not verified

- Nothing new to verify on hardware. P04 rB's bore printed clean once, but the gearbox's fit waits for the motors.

## Next

- Measure the battery pack and boards for P18 and P19 once they arrive.
- Measure the gearmotors when they arrive, and check them against P04 and P05.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 5 | 9 |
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

- Added to Iteration 1 — Rolling chassis (done): Put the firmware watchdog timeout in the profile as a proposed `drive.cmd_timeout_s`, 0.5 s. The Unity drive twin reads it with `DriveCommand.FromProfile`, and `firmware/test/test_board.py` checks `CMD_TIMEOUT_US` against it
- Added to Iteration 1 — Rolling chassis: Measure the watchdog's stop time on the rover and set `drive.cmd_timeout_s` from it, along with measured wheel drive damping and force limit for the Unity drive twin
- Removed or reworded in Iteration 1 — Rolling chassis: Set the firmware watchdog timeout as `drive.cmd_timeout_s` in the profile and read it in the Unity drive twin (proposed 0.5 s, `DriveCommand.DefaultArrivalTimeout`), along with measured wheel drive damping and force limit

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
- [ ] Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, and the Pi link from [docs/base-protocol.md](base-protocol.md) ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md)). Written in `firmware/` and tested on the host, not yet on an ESP32. Driving from the RC sticks is still to do
- [x] `twinrover_base` package: the ESP32 link over serial and UDP, joint_states, battery ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- [x] Frame types for the IMU, bumper and e-stop, and `wheel/odom` from the wheel frames, published by `twinrover_base` ([docs/base-protocol.md](base-protocol.md)), so the firmware has a message for every sensor it reads in iteration 1
- [ ] Measure command latency over Wi-Fi and set the stale-command limit `drive.cmd_max_age_s` in the profile (proposed 0.3 s, [ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Put the firmware watchdog timeout in the profile as a proposed `drive.cmd_timeout_s`, 0.5 s. The Unity drive twin reads it with `DriveCommand.FromProfile`, and `firmware/test/test_board.py` checks `CMD_TIMEOUT_US` against it
- [ ] Measure the watchdog's stop time on the rover and set `drive.cmd_timeout_s` from it, along with measured wheel drive damping and force limit for the Unity drive twin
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
