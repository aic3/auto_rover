# Status review 0116: assembly without glue, tape, drills or saws

- **Date:** 2026-12-29
- **Stage:** [PR 182](https://github.com/aic3/auto_rover/pull/182), 3 commits, 10 files, +20 / -17 lines before this review
- **Previous review:** [0115](0115-2026-12-26-service-panel-rb.md)

## Accomplished

On 2026-12-29 the owner asked that printed parts need no cuts, adhesives or other materials beyond hardware. We checked every part's assembly steps against that. This stage changes the steps only. No part changes, and the only reprint the rule needs is lid rB, which already existed.

- **Nut pocket skins.** In P01 rB, P04 rC and P25, an M3 screw (M2.5 in P25) pushes out the 0.3 mm skin over each nut pocket, before the nut goes in. A drill isn't needed.
- **No glue or tape on nuts.** A fingertip holds each nut until its screw catches. Add-ons (P24, P25) go on the lid with the lid off the tub, before P19 covers the pockets. The pods go in with the tub on its side, on blocks at least 50 mm tall between the slots, so the nuts sit in pockets that face up.
- **Pod front plate.** A screwdriver's tip opens the membrane over the center hole, instead of an 8 mm drill or a hobby knife.
- **Lid window.** P24, P02, `docs/parts.md` and `docs/iterations.md` point to lid rB (10 h 11 min and 90.2 g in PrusaSlicer 2.7.2) instead of cutting rA. The cutting steps stay as a fallback.
- **Left as hardware:** cable ties and hook-and-loop straps, the optional tire O-rings, and heat shrink on the charging socket's terminals.

Not tried on parts: whether a screw pushes the skins out cleanly, and the pod fitting with the tub on its side. Pod rC is printed but not fitted yet. Lid rB isn't printed.

## Changes since the previous review

- Hubs: all four rC hubs printed by 2026-12-27. The owner measured 9.37 mm of shaft past the pod, which puts its tip about 0.9 mm past the set screw hole's edge.
- Pods: four P04 rC printed in one plate on 2026-12-29, 8 h 16 min.
- P24 template printed on 2026-12-29. Tub rB is printing now.
- On 8a1633f, the last fully CI-checked reviewed commit, all seven jobs passed: prose, profiles-and-urdf, python-tests, unity-core, cad, firmware and ros2-build. e86eae0 changed one README line, and its CI was still running when we wrote this.

Reviews: [6550225582](https://github.com/aic3/auto_rover/pull/182#pullrequestreview-6550225582) found F1 to F6, [6550452596](https://github.com/aic3/auto_rover/pull/182#pullrequestreview-6550452596) approved with F7, and [6550479696](https://github.com/aic3/auto_rover/pull/182#pullrequestreview-6550479696) approved with nothing open.

| Finding | What it was | How it was handled |
| --- | --- | --- |
| F1 | Lid rB's estimate was only in P24 and the CHANGELOG | Added to P02's slicer row |
| F2 | Three steps assumed a loose nut stays in a downward lid pocket | Fasten add-ons with the lid off, before P19 |
| F3 | Fitting a pod needed three hands | Tub on its side, pockets facing up |
| F4 | Two docs still said to cut the window | Point to lid rB |
| F5 | Wrong list of parts with skins | P01 rB, P04 rC and P25 |
| F6 | Two unclear phrases | Reworded |
| F7 | Where the blocks go | At least 50 mm tall, between the slots, both pods before the wheels |

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 6 | 9 |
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

- Added to Iteration 1 — Rolling chassis: Print P24's `gauge` and `template`, try the switches, print lid rB with its window, then print and fit the P24 service panel
- Removed or reworded in Iteration 1 — Rolling chassis: Print P24's `gauge` and `template`, try the switches, cut the lid's window, then print and fit the P24 service panel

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

- [x] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S by 2026-12-21. Fitting the motors, boards and pack waits for parts
- [ ] Print P24's `gauge` and `template`, try the switches, print lid rB with its window, then print and fit the P24 service panel
- [ ] Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, and the Pi link from [docs/base-protocol.md](base-protocol.md) ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md)). Written in `firmware/` and tested on the host, driving from the RC sticks included, not yet on an ESP32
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

- [ ] Print P09 mast and P25 Pi mount; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract
- [x] If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up` too (it did in run 47577188645)
- [ ] Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- [x] MCAP recording with metadata: `record:=true` on bringup, checked on every CI drive in the sim. The firmware version joins the metadata once iteration 1's firmware publishes it
- [ ] Foxglove layout: open `twinrover_bringup/foxglove/twinrover.json` on a recording and check that the 3D panel finds the transforms on `/rover_1/tf`
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

#### Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches, and turn on the firmware's `CONFIG_TWINROVER_BUMPERS_FITTED`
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
