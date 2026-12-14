# Status review 0090: Add twinrover_base, the Pi's end of the ESP32 link

- **Date:** 2026-12-14
- **Stage:** [PR 150](https://github.com/aic3/auto_rover/pull/150), 4 commits (one a merge of `main`), 38 files, +1729 / -37 lines before this review. 184 of the added lines are the regenerated Unity profile JSON
- **Previous review:** [0089](0089-2026-12-14-bom-dead-links.md)

## Accomplished

- **ADR 0011, chosen by the owner on 2026-12-13.** When we started `twinrover_base` ([issue 12](https://github.com/aic3/auto_rover/issues/12)), we found that the micro-ROS agent only speaks Fast DDS, so the rover's nodes on `rmw_zenoh_cpp` would never see the ESP32. Of four options, the owner picked our own protocol over a DDS-to-Zenoh bridge, moving the rover to Fast DDS, or `rmw_zenoh_pico`. [ADR 0011](../adr/0011-own-protocol-for-the-esp32-link.md) records why.
- **Protocol** ([docs/base-protocol.md](../base-protocol.md)): COBS frames with a version, a type, a sequence number and a CRC-16/CCITT-FALSE, the same on USB serial at 921600 baud and Wi-Fi UDP to port 8888. Version 1 has `WHEEL_STATE` (0x01) and `BATTERY` (0x02) from the ESP32 and `WHEEL_CMD` (0x81) to it. The tests read the doc's type table and check a hand-built frame byte for byte.
- **`base_bridge`** publishes `joint_states` with the URDF's four wheel joints and `battery`. It applies the ADR 0007 stale-command rule to `cmd_vel` on the ROS clock and turns each command into left and right wheel speeds with the profile's limits and `max_wheel_speed`. Its tests use the same numbers as Unity's `DriveTests`, including the capped turn (0.323 and 0.650 m/s). Over UDP it keeps the first ESP32 that sends a good frame until it has been silent for 1 s, and it logs bad, lost and ignored frames at most once a second each. The ESP32 keeps its arrival watchdog, so the firmware needs no clock sync and no skid-steer math.
- **Battery.** The profile gains a required `power.battery`: 3 cells, 5.2 Ah (the Tenergy pack in the BOM), a proposed curve of resting cell voltage against charge, and proposed warning levels of 3.50 V and 3.30 V per cell. The loader checks every value. `base_bridge` smooths the voltage over 10 s, looks up the charge, and logs crossings with 0.05 V of hysteresis.
- **Bringup** takes `base:=udp` or `base:=serial` and refuses `joint_state_publisher:=true` with it.
- **Tests.** `test_base.py` has 77 tests without ROS, and `test_profile.py` gained 16. The bringup smoke test has a new `--base` mode, which CI runs for `variants/chassis.yaml`: bringup starts the bridge beside `twinrover_base.fake_esp32` on localhost. In ros2-build job 151328027823 it passed 19 topic checks, read `battery` at 0.6 and the wheel joints from the fake's frames, saw all 20 zero-stamp teleop commands reach the fake as `WHEEL_CMD` frames, and saw bringup refuse `joint_state_publisher:=true` with `base:=udp`.

## Changes since the previous review

- New package `twinrover_base`, now in the python-tests job, `colcon test` and the pre-commit commands in `CLAUDE.md`. `twinrover_bringup` depends on it.
- **Contract 2.6**, additive: `twinrover_base` is the real source of `joint_states` and `battery` and the stage between the collision monitor and the ESP32 on `cmd_vel`.
- New profile section `power.battery`, with the Unity profile JSON regenerated. Unity ignores the new keys.
- Docs: ADR 0011, a note on ADR 0007 that the stale rule moved to the Pi, `docs/base-protocol.md`, and updates to `README.md`, `docs/design.md`, `firmware/README.md` and `ros2_ws/README.md`. The firmware's planned `microros_bridge` component becomes `pi_link`.
- `tools/test_tf_remaps.py` counts 13 launch nodes, up from 12.
- CI on 7646e8d, the last reviewed commit: all six required jobs passed. `python-tests` ran the ros2_ws tests with 692 passed and 4 skipped, and the `tools` tests with 189 passed and 22 skipped. `unity-core` ran 382 core tests and 15 bridge tests, and `sim_demo check` passed. The `sim` job didn't run on the merge commit, because it changed none of its paths. It passed on 54d3196. On f325ac9 it failed once in the two-rover drive, `clutter_s1_fleet`, with Nav2 lifecycle services not answering in 5 s. That commit didn't change any file the sim job uses, and the failure didn't come back on 54d3196.

Review findings ([review 6323462234](https://github.com/aic3/auto_rover/pull/150#pullrequestreview-6323462234), Request changes, [re-review 6323552500](https://github.com/aic3/auto_rover/pull/150#pullrequestreview-6323552500), Request changes, and [re-review 6323635966](https://github.com/aic3/auto_rover/pull/150#pullrequestreview-6323635966), Approve with suggestions):

| ID | Finding | Handled |
| --- | --- | --- |
| F1 | `base_bridge` and the `base:=` launch path never ran in CI | `smoke_bringup.sh --base` with a fake ESP32, f325ac9. Its command check first sent commands with an old fixed stamp, which the bridge rightly dropped. 54d3196 sends zero-stamp commands. Resolved in the second re-review |
| F2 | Any UDP sender could take over the ESP32's address | `UdpLink` keeps the first good sender for `link_timeout_s`, f325ac9. Resolved |
| F3 | Lost frames were counted but never reported | `watch()` logs them, f325ac9. Resolved |
| F4 | Throttled warnings dropped the counts they suppressed | Counts move on only when rclpy logs, 54d3196. Resolved |
| F5 | Suggestion: assert that the smoke test's old-stamped commands are dropped | Not taken in this PR. The unit tests cover the drop, and we'll add the log check the next time the `--base` smoke test changes |

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 3 | 9 |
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

- Added to Iteration 1 — Rolling chassis: Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, and the Pi link from [docs/base-protocol.md](base-protocol.md) ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- Added to Iteration 1 — Rolling chassis (done): `twinrover_base` package: the ESP32 link over serial and UDP, joint_states, battery ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- Added to Iteration 1 — Rolling chassis (done): Apply the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap on the rover. `twinrover_base` does it on the Pi (ADR 0011), and its tests use the dotnet tests' numbers, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
- Added to Iteration 1 — Rolling chassis: Measure the battery: its capacity and its resting voltage against charge, for `power.battery` in the profile (proposed from typical 18650 curves)
- Removed or reworded in Iteration 1 — Rolling chassis: Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, micro-ROS
- Removed or reworded in Iteration 1 — Rolling chassis: Port the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
- Removed or reworded in Iteration 1 — Rolling chassis: `twinrover_base` package: micro-ROS agent, joint_states, battery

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
2. **Iteration 1 firmware** (#11). The ESP32 side of `docs/base-protocol.md`: COBS and CRC-16, the three frame types, the wheel PID on `WHEEL_CMD` and the arrival watchdog. Unit tests can share `test_base.py`'s frame bytes. It needs the ESP32-S3 and the parts in [issue 148](https://github.com/aic3/auto_rover/issues/148) to run on hardware.
3. **More iteration 1 software that needs no hardware:** frame types for the IMU, wheel odometry, bumper and e-stop, with `base_bridge` publishing each, so the firmware has every message to fill when it starts.

## Risks and open questions

- Nothing has run against a real ESP32 or over Wi-Fi. The fake ESP32 runs on localhost only, so latency, packet loss and the 921600 baud serial link are unmeasured.
- The battery curve and both warning levels are proposed from typical 18650 curves, not measured on the pack. The voltage sags under load, so the charge reads low while the rover drives.
- `joint_states` is stamped when a frame reaches the Pi, so Wi-Fi delay shows up as wheel-state lag. If iteration 1 measures it as large, the frames need an ESP32 timestamp and a clock offset.
- We own the protocol now. A firmware change that an old reader would misread needs a version bump in both ends at once.
- The `sim` job's one failure in the two-rover drive (lifecycle services not answering in 5 s) points to CPU load on the runner with two rovers. If it comes back on `main`, it needs its own issue.
