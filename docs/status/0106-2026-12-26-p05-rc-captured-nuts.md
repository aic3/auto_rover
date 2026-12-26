# Status review 0106: P05 rC, captured nuts instead of heat-set inserts

- **Date:** 2026-12-26
- **Stage:** [PR 170](https://github.com/aic3/auto_rover/pull/170), 2 commits, 8 files, +116 / -27 lines before this review
- **Previous review:** [0105](0105-2026-12-22-kill-switch-link.md)

## Accomplished

- **P05 wheel hub, rC**, drawn and not printed, as the owner asked on 2026-12-26. He found the heat-set inserts hard to set and wanted a hub that needs no heat, with reliability and ease of use first.
  - Captured M3 nuts replace the hub's four inserts. The set screw's nut drops into a slot in the top of the center boss and stops on a corner, centered on the screw. Each side ring screw's nut slides into a pocket in its boss from the cup's inside.
  - The boss grows from 16 to 18 mm across, so 2.4 mm of plastic is left behind the set screw's nut at the slot's edges, 2.9 mm on the screw's axis. The pod's front stays 1 mm from the boss's end, and the clash check stays empty.
  - `joint_D.scad` asserts each wall, that the M3 × 8 set screw reaches through its nut onto the flat, that the M3 × 8 ring screws reach through theirs, and that the ring pockets stay inside the rim.
  - PrusaSlicer 2.7.2 estimates 4 h 21 min and 48.8 g for the hub and 47 min and 9.5 g for the ring, with no supports.
- **Shared nut sizes.** `M3_NUT_AF`, `M3_NUT_T` and `NUT_CLEARANCE` move to `cad/lib/fits.scad`, and joints D and J derive their slots and pockets from them. The lid and P19 don't change.
- **Tests.** Four joint D probes replace the insert probe: the set screw's nut fits its slot and has plastic behind it, the set screw reaches the flat through its nut, and the ring nuts fit their pockets.
- **The P05 README** gains rC assembly steps and a reliability section. It says the set screw carries most of the drive torque, that a held stall can wear the bore, and that the firmware's stall check cuts a wheel after 0.5 s. It also replaces the old advice to ream the D-bore with a 4 mm drill, which would cut the flat away.

## Since the previous review, outside this PR

- The motors arrived on 2026-12-23. On 2026-12-24 the owner fitted one in a P04 rB pod: snug in the bore, both M3 × 6 face screws flush, and the shaft about 9 mm past the pod's front, judged from a photo. All four pods' bores are clean, he reported on 2026-12-22.
- The rB hubs' inserts aren't set yet. The owner bought a new soldering iron and plans to try them.

## Changes since the previous review

- `cad/parts/P05_hub/` (scad and README), `cad/joints/joint_D.scad`, `cad/joints/joint_J.scad`, `cad/lib/fits.scad`, `tools/test_parts.py`, `docs/parts.md` and the CHANGELOG.
- CI on 64d9119, the first commit: all seven jobs passed. `cad` ran 41 tests, 3 more than at 0103, and `python-tests` 189 passed and 37 skipped, with 729 passed and 4 skipped in the ROS 2 packages. `firmware` ran 22. Locally on c488472, `tools/test_parts.py -k "joint_d or P05 or P19 or P02 or electronics or lid or clash"` gave 18 passed.

Reviews: [6512100459](https://github.com/aic3/auto_rover/pull/170#pullrequestreview-6512100459) found F1 to F6, and [6512191024](https://github.com/aic3/auto_rover/pull/170#pullrequestreview-6512191024) found them fixed and added F7.

| Finding | What it was | How it was handled |
| --- | --- | --- |
| F1 | The torque note's 8.6 mm contact and 15 MPa figures didn't hold, it said the set screw presses the flat against the bore's flat, and it named a current limit the firmware doesn't have | Rewritten around the set screw and the firmware's stall check |
| F2 | The shaft may end only about 1 mm below the set screw's edge | Added to "Not measured yet": measure before printing rC. Moving the screw would mean reprinting the tires |
| F3 | Step 3 carried the set screw 30 mm on the key | Start it by hand from inside the cup, and hold the ring nuts with a fingertip |
| F4 | The nut size was written in three places | Moved to `fits.scad` |
| F5 | The wall assert measured only on the screw's axis | Measures at the slot's edges, and the probe is a plate |
| F6 | The layer note overstated it | Names the wall's base as the weak spot |
| F7 | The backing probe would pass with a thin wall | Left as a suggestion for the next joint D change, since the assert guards the number |

## Not verified

- rC isn't printed, and no nut has been tried in its slots.
- The shaft's length and flat are still the seller's numbers. Measure them before printing rC.
- The motor's stall torque isn't measured, and the firmware's stall times are proposed.

## Next

- The owner tries the heat-set inserts in the printed rB hubs. If that works, rC can wait.
- Measure the shaft, then print rC if the hubs need replacing.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 6 | 8 |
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

- [x] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S by 2026-12-21. Fitting the motors, boards and pack waits for parts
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
