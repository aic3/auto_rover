# Status review 0121: Record the wheel corners and add the P27 nut holder

- **Date:** 2027-01-02
- **Stage:** [PR 187](https://github.com/aic3/auto_rover/pull/187), 3 commits before this review, 8 files, +165 / -27 lines
- **Previous review:** [0120](0120-2026-12-31-printed-tub-lid-pods-hubs.md)

## Accomplished

- The four wheel corners are recorded as assembled. On 2026-12-31 the owner fitted the four rC pods, with their motors, into tub rB and put the rC hubs and tires on, and reported that the wheels turn and the fit is right. The P04 and P05 READMEs, `docs/parts.md` and the iteration checklist now say so, and say what we didn't hear: how the membranes and bores went, whether the flange nuts and screws are in, and whether the set screws hold on the shafts' flats. The wheels haven't been driven yet.
- New part: **P27 pod nut holder, rA**, a workshop tool that holds the four M3 nuts in a pod's flange while joint C's screws go in. It's 39.8 × 33.5 × 5.3 mm, with 5.7 mm pins in the 5.8 mm pockets that stop 0.1 mm short of the nuts. Two were printed on 2026-12-30. PrusaSlicer estimated 33 min 48 s and 5.95 g for the pair, and OctoPrint logged 36 min 49 s. Its fit on a real pod isn't confirmed.
- `docs/parts.md` now says P18 was printed on 2026-12-17, and P28 is the next free ID.
- `tools/test_parts.py` renders P27 and has 5 new probes against the pod: the pins fit the pockets, a holder 0.3 mm off center won't go on, the pins stop short of the nuts but within 0.2 mm, and the plate clears the gearbox and motor can. The joint D, P26 and P27 probes now share one runner, `probe_is_empty()`, which also fails on OpenSCAD's warning for an unknown variable, module or function.
- Verified by CI on 8f26f26, the last commit the re-review read in full: all 7 jobs passed (prose, profiles-and-urdf, python-tests, cad, unity-core, firmware, ros2-build). Locally, `PYTHONPATH=tools pytest -q tools` passed with 276 tests on 1537cf9, and the 24 joint D, P26 and P27 probe tests passed on 8f26f26. A probe with an unknown variable fails, as it should.

## Changes since the previous review

- One new printed part, P27 rA. No joint, profile, contract or sim change, and no change to any rover part's geometry. P27 includes `cad/lib/jga25.scad` and exposes `plate_t()` for the test.
- Review findings:
  - F1: P05 said the shaft's reach "was enough" because the wheels turn. Now it says they turn by hand and the set screws haven't carried motor torque.
  - F2: P04 and P05 stated that the membranes opened and the nuts went in. Now they say what the assembly shows and what we didn't hear.
  - F3: the P27 header said the pins sit on the nuts. They stop 0.1 mm short.
  - F4: the test copied P27's plate thickness and a fixed motor size. It now reads `plate_t()` and `GEARBOX_D` and `MOTOR_D`.
  - F5: three copies of the probe runner became one, with the warning check.
  - F6: P05 read the ring nuts from the photos. Now it says they're likely in, since a ring can sit in the tire without its screws.
- `docs/iterations.md`'s print item now says the parts were printed by 2026-12-29, not 2026-12-21.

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

- Added to Iteration 1 — Rolling chassis (done): CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S, the rC pods and hubs last, by 2026-12-29. The four wheel corners, motors included, were fitted to the tub on 2026-12-31. Fitting the boards and pack waits for parts
- Removed or reworded in Iteration 1 — Rolling chassis: CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S by 2026-12-21. Fitting the motors, boards and pack waits for parts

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

## Next up

1. Screw the P18 battery tray to the tub floor and strap the pack in once the straps arrive, then tie the boards onto P19. The R9DS receiver and the washers for P19's screws haven't arrived yet.
2. Measure the charging socket's length and height, then slice and print the P24 service panel. It assumes about 38 × 12 mm and needs a change if the socket is over about 40 mm long or 13 mm tall.
3. Ask the owner whether P27 fit and whether the pods' flange screws are in.

## Risks and open questions

- Nothing in this stage ran on hardware beyond the owner's hand check. The set screws, the pods' flange screws and P27's fit on a pod are unconfirmed. The wheels won't carry the motors' torque until the boards are in.
- The tub's bottom edge curled slightly between the wheel arches. It isn't measured, and the owner accepted it.
- `docs/parts.md` still lists ASA or PETG as the material for most parts, while ADR 0009 and the part READMEs say PLA for now. That predates this PR.
