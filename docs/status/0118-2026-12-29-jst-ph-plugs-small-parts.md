# Status review 0118: JST-PH motor plugs and the small wiring parts

- **Date:** 2026-12-29
- **Stage:** [PR 184](https://github.com/aic3/auto_rover/pull/184), 3 commits, 2 files, +10 / -4 lines before this review
- **Previous review:** [0117](0117-2026-12-29-at9-sbus-receiver.md)

## Accomplished

- **The motor plugs are JST-PH 2.0 mm, not JST-XH.** The owner's photo of the Aslong motors shows a 6-pin JST-PH socket on each encoder board, about 14.4 mm wide. The row links the 5-pair prewired pack we bought on 2026-12-29 ($9.53) or Adafruit 5090.
- **The capacitor row links the Rubycon 470 µF 35 V 10-pack we bought ($7.41)** or one Panasonic EEU-FC1E471 at Newark.
- **New BOM rows** cover four 9 mm washers for P19, three 10 kΩ resistors, a 1N4148 diode and a 100 nF capacitor for the R9DS signal check, and heat shrink. The washers are bought, as an 800-piece kit whose M4 washers we'll measure. The other parts link Walmart listings, about $37 in all.
- **The purchase tracker in [#148](https://github.com/aic3/auto_rover/issues/148) matches.** Today's orders are recorded there: XT30, capacitors, JST-PH plugs, washers, the R9DS and five 0.01 Ω shunts from Newark. The e-stop is marked as a needed replacement, since it came apart on 2026-12-26.

## Changes since the previous review

- The BOM's note on small parts left out of the v1 total goes from about $33 to about $76.
- The resistor row uses the same divider threshold as step 4 of `firmware/README.md`: above about 3 V on a meter with the diode check, or above 3.3 V on a scope. Two 10 kΩ in series stand in for the 20 kΩ, and 22 kΩ is ruled out because it gives 3.44 V at GPIO 38.
- CI on the reviewed commit `7b42253` passed all 7 jobs. The reviewer ran `ros2_ws`, 762 passed and 6 skipped, and `tools`, 210 passed and 60 skipped.

Reviews: [6551162532](https://github.com/aic3/auto_rover/pull/184#pullrequestreview-6551162532) approved with suggestions, [6551366333](https://github.com/aic3/auto_rover/pull/184#pullrequestreview-6551366333) approved with suggestions, and [6551591262](https://github.com/aic3/auto_rover/pull/184#pullrequestreview-6551591262) approved.

| Finding | What it was | How it was handled |
| --- | --- | --- |
| F1 | The small-parts sum was $1 off | Now about $76, covering the new rows too |
| F2 | The "checked" date range ended on 2026-12-26 | It runs to 2026-12-29 |
| F3 | Adafruit 5090 had no price or stock | $0.95 a pair, 26 AWG, out of stock on 2026-12-29 |
| F4 | The washer row had no link | Bolt Depot 7319 is linked, and costs read "checked" |
| F5 | The divider threshold didn't match the firmware README | It matches step 4 |
| F6 | The PR body said totals didn't change | The body describes the new rows |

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

- Added to Iteration 0 — Sim first (done): Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- Added to Iteration 0 — Sim first (done): Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- Added to Iteration 0 — Sim first (done): Import the URDF generated from `twinrover_v1.yaml`
- Added to Iteration 0 — Sim first (done): Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- Added to Iteration 0 — Sim first (done): Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- Added to Iteration 0 — Sim first (done): Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- Added to Iteration 0 — Sim first (done): Unity builds the seeded worlds from the course files
- Added to Iteration 0 — Sim first (done): Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- Added to Iteration 0 — Sim first (done): First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Added to Iteration 0 — Sim first (done): Nav2 + slam_toolbox + EKF running against the sim
- Added to Iteration 0 — Sim first: Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- Added to Iteration 0 — Sim first (done): CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test; headless Unity smoke test (the `unity` workflow loads both scenes without ROS, issue #112); a short Nav2 route in the sim (the `sim` job drives `clutter_s1` with ROS beside Unity) and the whole gate every night
- Added to Iteration 1 — Rolling chassis (done): CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA. All printed on the owner's MK3S by 2026-12-21. Fitting the motors, boards and pack waits for parts
- Added to Iteration 1 — Rolling chassis: Print P24's `gauge` and `template`, try the switches, print lid rB with its window, then print and fit the P24 service panel
- Added to Iteration 1 — Rolling chassis: Firmware: motor PID, encoders, IMU, RC receiver, e-stop, watchdog, and the Pi link from [docs/base-protocol.md](base-protocol.md) ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md)). Written in `firmware/` and tested on the host, driving from the RC sticks included, not yet on an ESP32
- Added to Iteration 1 — Rolling chassis (done): `twinrover_base` package: the ESP32 link over serial and UDP, joint_states, battery ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md))
- Added to Iteration 1 — Rolling chassis (done): Frame types for the IMU, bumper and e-stop, and `wheel/odom` from the wheel frames, published by `twinrover_base` ([docs/base-protocol.md](base-protocol.md)), so the firmware has a message for every sensor it reads in iteration 1
- Added to Iteration 1 — Rolling chassis: Measure command latency over Wi-Fi and set the stale-command limit `drive.cmd_max_age_s` in the profile (proposed 0.3 s, [ADR 0007](adr/0007-stamped-velocity-commands.md))
- Added to Iteration 1 — Rolling chassis (done): Put the firmware watchdog timeout in the profile as a proposed `drive.cmd_timeout_s`, 0.5 s. The Unity drive twin reads it with `DriveCommand.FromProfile`, and `firmware/test/test_board.py` checks `CMD_TIMEOUT_US` against it
- Added to Iteration 1 — Rolling chassis: Measure the watchdog's stop time on the rover and set `drive.cmd_timeout_s` from it, along with measured wheel drive damping and force limit for the Unity drive twin
- Added to Iteration 1 — Rolling chassis: Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Added to Iteration 1 — Rolling chassis: System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- Added to Iteration 1 — Rolling chassis: Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- Added to Iteration 1 — Rolling chassis (done): Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- Added to Iteration 1 — Rolling chassis (done): Apply the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap on the rover. `twinrover_base` does it on the Pi (ADR 0011), and its tests use the dotnet tests' numbers, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
- Added to Iteration 1 — Rolling chassis: Measure the battery: its capacity and its resting voltage against charge, for `power.battery` in the profile (proposed from typical 18650 curves)
- Added to Iteration 1 — Rolling chassis: Log motor-pod temperature on a 20-minute run
- Added to Iteration 2 — Lidar autonomy: Print P09 mast and P25 Pi mount; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- Added to Iteration 2 — Lidar autonomy: Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- Added to Iteration 2 — Lidar autonomy: Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract
- Added to Iteration 2 — Lidar autonomy (done): If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up` too (it did in run 47577188645)
- Added to Iteration 2 — Lidar autonomy: Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- Added to Iteration 2 — Lidar autonomy (done): MCAP recording with metadata: `record:=true` on bringup, checked on every CI drive in the sim. The firmware version joins the metadata once iteration 1's firmware publishes it
- Added to Iteration 2 — Lidar autonomy: Foxglove layout: open `twinrover_bringup/foxglove/twinrover.json` on a recording and check that the 3D panel finds the transforms on `/rover_1/tf`
- Added to Iteration 2 — Lidar autonomy: Unity Shadow mode; compare real and twin scans of the same pose
- Added to Iteration 3 — Near-field safety: Print P12 bezels and P11 bumper; fit ToF imagers and microswitches, and turn on the firmware's `CONFIG_TWINROVER_BUMPERS_FITTED`
- Added to Iteration 3 — Near-field safety: `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
- Added to Iteration 3 — Near-field safety: Check whether the VL53L5CX reports distance along each zone's ray or perpendicular to the sensor: point it square at a flat wall and compare the corner and middle zones. The ToF twin reports along the ray.
- Added to Iteration 3 — Near-field safety: Curb detection from the lower ToF row
- Added to Iteration 3 — Near-field safety: Unity Hybrid mode with virtual obstacles
- Added to Iteration 4 — Voice, remote, shell: Print P07 shell, P08 fenders, P14–P17, P21 latches, P23 light pipe
- Added to Iteration 4 — Voice, remote, shell: `twinrover_voice`: wake word, speech-to-text, grammar, TTS, earcons
- Added to Iteration 4 — Voice, remote, shell: `twinrover_teleop`: gamepad, web panel, mode service
- Added to Iteration 4 — Voice, remote, shell: Light pipe shows mode; control changes announced
- Added to Iteration 5 — Learned policy: Randomization ranges from measured system-ID values
- Added to Iteration 5 — Learned policy: Train with ML-Agents; export ONNX; `twinrover_policy` node
- Added to Iteration 5 — Learned policy: Evaluate on held-out worlds and real courses against Nav2
- Added to Iteration 6 — Second rover, fleet: Write a variant profile; print and build the second rover
- Added to Iteration 6 — Second rover, fleet (done): `rmw_zenoh` with routers; namespaces from profiles: `router.launch.py`, one router per host, and CI's smoke test across two routers. Not yet run over Wi-Fi
- Added to Iteration 6 — Second rover, fleet (done): Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. CI's sim job starts two rovers in a saved map of `clutter_s1` and drives one of them (`scripts/fleet_drive.sh`). Not yet tried on hardware
- Added to Iteration 6 — Second rover, fleet (done): `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. In the sim, `rover_1` drives `clutter_s1` with `scout` standing beside the start. Two rovers haven't driven together for real, or both moving at once
- Added to Iteration 6 — Second rover, fleet: Unity spawns N rovers from profiles; Shadow mode shows the fleet
- Added to Iteration 7 — Outdoor: Enclosure for the MK3S; ASA and TPU tolerance coupons
- Added to Iteration 7 — Outdoor: Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- Added to Iteration 7 — Outdoor (done): Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`. The outdoor values are proposed until the rover drives a yard
- Added to Iteration 7 — Outdoor (done): Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF: the `yard` courses of `gates/iteration7.yaml`. The ToF's loss of range and noise in sunlight are proposed until we measure them in a yard
- Added to Iteration 7 — Outdoor: Keep a tilted lidar's ground returns out of the map and costmaps ([issue 137](https://github.com/aic3/auto_rover/issues/137)). In the first sim drive of the yards, `yard_s2` failed goal 0 with "no valid path found" on a hill's slope, and `yard_s1` and `yard_s3` passed
- Added to Iteration 7 — Outdoor: Splash test with a garden hose spray; inspect inside the tub
- Added to Later — GNSS add-on (optional): Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- Added to Later — GNSS add-on (optional): Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- Added to Later — GNSS add-on (optional): `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- Added to Later — GNSS add-on (optional): Unity GNSS twin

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

## Next up

1. Check the Amazon parts due 2026-12-31 as they arrive: measure the M4 washers' outside diameter and check that the JST-PH plugs mate with the motors.
2. Request the e-stop replacement from Amazon, and order the Walmart small parts.
3. Wire the bench rover with the INA219's stock 0.1 Ω shunt, with the wheels off the ground, until the Newark shunts arrive.

## Risks and open questions

- Our tools can't load Amazon, and the reviewer couldn't load Walmart, so those listings and prices weren't checked from here.
- The Walmart resistor kit's value list wasn't readable. Check it has 10 kΩ before you order.
- Newark hasn't given a delivery date for the shunts. Until they're fitted, the rover can't drive on the floor with the INA219 in the motor path.
