# Iteration plan

Build in eight iterations. Each adds one capability with the sensors it needs, updates the Unity twin to match, and ends at a measured gate. Iterations 0–6 print in PLA; iteration 7 reprints the exposed parts in ASA for outdoor use.

Gate numbers are proposed targets; tighten them once the first rover is measured. Iteration 5 can run in parallel with 4 or 6, since it needs no new hardware.

**Adding or reordering iterations:** iterations are numbered by order of work, not by size. To add one, insert a section here, renumber the ones after it, update the profile's `iteration` field meaning in [design.md](design.md), and record why in an ADR. Track each iteration as a GitHub milestone with an issue per checklist item.

```mermaid
flowchart TB
  I0[0 · Sim first] -->|Nav2 clears seeded sim courses| I1[1 · Rolling chassis]
  I1 -->|odometry < 5% on 5 m square; e-stop < 0.5 s| I2[2 · Lidar autonomy]
  I2 -->|maps a room, reaches 10 goals| I3[3 · Near-field safety]
  I3 -->|stops for low objects and drop-offs| I4[4 · Voice, remote, shell]
  I4 -->|stop < 1 s; 9/10 commands| I5[5 · Learned policy]
  I5 -->|beats Nav2 in sim and real| I6[6 · Second rover, fleet]
  I6 -->|two rovers share a map, pass safely| I7[7 · Outdoor]
```

## Summary

| Iteration | Print (PLA unless noted) | Buy | Sim and twin work | Added cost, approx. |
| --- | --- | --- | --- | --- |
| 0 Sim first | Tolerance coupons | Nothing; PC with Unity and ROS 2 | World, URDF, sensor twins, CI | about $30 filament |
| 1 Rolling chassis | P01, P02, P04, P05, P18, P19, P24; P06 tires | ESP32-S3, 4 gearmotors + encoders, 2 drivers, IMU, 3S pack + charger, power board, RC receiver, e-stop | System ID; load into twins | about $333 |
| 2 Lidar autonomy | P09 mast, P25 | Pi 5 (8 GB), LD19 | Lidar noise and latency; Shadow mode | about $325, most of it the Pi 5 |
| 3 Near-field safety | P12 bezels; P11 bumper | 2 × VL53L5CX, 2 microswitches | ToF twin tuned; Hybrid mode | about $50 |
| 4 Voice, remote, shell | P07, P08, P14–P17, P21, P23 | Mic array, I2S amp + speaker, LED strip | Text-injected voice, spatial audio | about $55 |
| 5 Learned policy | None | None | Domain randomization, training, held-out worlds | $0 |
| 6 Second rover | A full rover from a variant profile | Repeat of iterations 1–4 hardware | N rovers from profiles; Zenoh in sim | about $758 per rover, less the spares from packs |
| 7 Outdoor | ASA reprints; P03, P13, P22 seals; P10 hood | Membrane vent, ToF cover windows, sealed connectors, TPU 95A filament | Terrain worlds, sun-degraded ToF | about $75 with the TPU, plus an enclosure for the MK3S for ASA |

A complete v1 rover costs about $859 across iterations 0–4 and 7. The figures above are rounded up, so they add to about $868. The GNSS add-on (about $300 with its antenna, described at the end of this page) brings that to about $1,159. The [BOM](bom.md) links a listing for every item and says which prices we checked, so check current listings before you buy.

## Printing in PLA first

PLA is cheap, stiff, easy to print and fast to iterate indoors. Its limit is heat: standard PLA softens roughly between 55 and 65 °C ([JLC3DP](https://jlc3dp.com/blog/pla-temperature-resistance)), and parts left in the sun on a hot day can warp within hours ([MFG Robots](https://www.mfgrobots.com/Article/mfg/3dprinting/28765.html)).

- Keep PLA rovers indoors and out of hot cars until iteration 7.
- In iteration 1, log motor-pod temperature on a long run. If pods soften or creep, reprint P04 in PETG.
- Motor pods carry load through ribs and slots, never clamp preload, because PLA creeps.
- New prints hold captive M3 nuts, so they need no soldering iron. Parts printed before 2026-12-26 take heat-set inserts, which go in at a lower iron temperature than in ASA. Test one on the coupon.
- Tires and bumper print in PLA too for now, so one printer and one filament cover everything ([ADR 0009](adr/0009-pla-for-every-part-for-now.md)). TPU versions come later, and seals wait for iteration 7.
- One CAD model, two materials: per-material tolerance offsets live in the profile.

---

## Iteration 0 — Sim first

**Goal:** the whole software loop running in Unity before any hardware is bought.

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

**Gate:** Nav2 finishes the seeded sim courses with no collisions.

## Iteration 1 — Rolling chassis

**Goal:** a drivable rover with trustworthy odometry and safety.

- [x] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S, the rC pods and hubs last, by 2026-12-29. The four wheel corners, motors included, were fitted to the tub on 2026-12-31. Fitting the boards and pack waits for parts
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

**Gate:** odometry error under 5% on a 5 m square; e-stop halts the rover in under 0.5 s.

## Iteration 2 — Lidar autonomy

- [ ] Print P09 mast and P25 Pi mount; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract
- [x] If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up` too (it did in run 47577188645)
- [ ] Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- [x] MCAP recording with metadata: `record:=true` on bringup, checked on every CI drive in the sim. The firmware version joins the metadata once iteration 1's firmware publishes it
- [ ] Foxglove layout: open `twinrover_bringup/foxglove/twinrover.json` on a recording and check that the 3D panel finds the transforms on `/rover_1/tf`
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

**Gate:** maps a room and reaches 10 goals; the same config passes in sim.

## Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches, and turn on the firmware's `CONFIG_TWINROVER_BUMPERS_FITTED`
- [ ] `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
- [ ] Check whether the VL53L5CX reports distance along each zone's ray or perpendicular to the sensor: point it square at a flat wall and compare the corner and middle zones. The ToF twin reports along the ray.
- [ ] Curb detection from the lower ToF row
- [ ] Unity Hybrid mode with virtual obstacles

**Gate:** stops for low objects and drop-offs the lidar cannot see.

## Iteration 4 — Voice, remote, shell

- [ ] Print P07 shell, P08 fenders, P14–P17, P21 latches, P23 light pipe
- [ ] `twinrover_voice`: wake word, speech-to-text, grammar, TTS, earcons
- [ ] `twinrover_teleop`: gamepad, web panel, mode service
- [ ] Light pipe shows mode; control changes announced

**Gate:** "stop" acts in under 1 s; 9 of 10 commands understood in a quiet room.

## Iteration 5 — Learned policy

- [ ] Randomization ranges from measured system-ID values
- [ ] Train with ML-Agents; export ONNX; `twinrover_policy` node
- [ ] Evaluate on held-out worlds and real courses against Nav2

**Gate:** the policy beats the Nav2 baseline in sim and on the rover.

## Iteration 6 — Second rover, fleet

- [ ] Write a variant profile; print and build the second rover
- [x] `rmw_zenoh` with routers; namespaces from profiles: `router.launch.py`, one router per host, and CI's smoke test across two routers. Not yet run over Wi-Fi
- [x] Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. CI's sim job starts two rovers in a saved map of `clutter_s1` and drives one of them (`scripts/fleet_drive.sh`). Not yet tried on hardware
- [x] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. In the sim, `rover_1` drives `clutter_s1` with `scout` standing beside the start. Two rovers haven't driven together for real, or both moving at once
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

**Gate:** two rovers share one map and pass each other without contact.

## Iteration 7 — Outdoor

- [ ] Enclosure for the MK3S; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [x] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`. The outdoor values are proposed until the rover drives a yard
- [x] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF: the `yard` courses of `gates/iteration7.yaml`. The ToF's loss of range and noise in sunlight are proposed until we measure them in a yard
- [ ] Keep a tilted lidar's ground returns out of the map and costmaps ([issue 137](https://github.com/aic3/auto_rover/issues/137)). In the first sim drive of the yards, `yard_s2` failed goal 0 with "no valid path found" on a hill's slope, and `yard_s1` and `yard_s3` passed
- [ ] Splash test with a garden hose spray; inspect inside the tub

**Gate:** completes a mapped outdoor course on lidar SLAM (a yard or patio with walls, fences or buildings within lidar range), and the tub stays dry after the splash test.

## Later — GNSS add-on (optional)

This isn't part of v1 ([ADR 0004](adr/0004-gnss-as-optional-add-on.md)). Add it when a rover needs to work in open areas where nothing is within lidar range. The mount (P16), the `gnss` sensor entry and the `gnss/fix` topic are already reserved, so it won't need a redesign.

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

**Gate:** completes an open outdoor course on RTK GNSS.
