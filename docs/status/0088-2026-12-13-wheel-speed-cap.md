# Status review 0088: Cap wheel speed in the drive twin

- **Date:** 2026-12-13
- **Stage:** [PR 147](https://github.com/aic3/auto_rover/pull/147), 2 commits, 13 files, +88 / -17 lines before this review
- **Previous review:** [0087](0087-2026-12-12-first-wheel-fits.md)

## Accomplished

- **The first iteration 1 item is done.** The owner asked on 2026-12-13 to start iteration 1 while iteration 0's coupon waits. This stage takes the one item that needs no hardware: a proposed `drive.max_wheel_speed`.
- **Profile.** `base.yaml` adds `drive.max_wheel_speed: 0.65`, in m/s at the wheel rim, proposed. The 130 RPM JGA25-370 on a 50 mm wheel gives about 0.68 m/s at no load. `scout`, with a 0.9 m/s `max_speed`, proposes 1.0 m/s, which needs faster gearmotors than v1's. The loader requires the key, above 0 and finite, and refuses a cap below `drive.max_speed`, since the rover could then never reach the speed Nav2 is given.
- **Drive twin.** When a command asks either wheel for more than the cap, `SkidSteer.ToWheels` slows both wheels by the same factor, so a turn keeps its radius. At the v1 limits, 0.6 m/s and 2.0 rad/s on the 0.202 m track, the wheels go from 0.398 and 0.802 m/s to 0.323 and 0.650 m/s, and the radius stays 0.3 m. Before, the twin didn't cap the wheels, as diff_drive_controller doesn't. The four Unity profile JSON files are regenerated.
- **Tests.** 5 new cases in `test_profile.py` (missing key, 0, infinity, a cap below `max_speed`, and a cap equal to it) and 6 in `DriveTests` (the capped turn in all four sign quadrants, a command under the cap, and the missing key). Local runs: 600 passed and 3 skipped in the ros2_ws tests, 206 in `tools`, 382 dotnet core tests, the compile check, and `sim_demo check` with all scenarios passing.

## Changes since the previous review

- `twinrover_description`: a new required drive key and its check. Unity Core: `DriveSpec.MaxWheelSpeed` and the `SkidSteer` cap, which defaults to no cap when you build one by hand. At runtime, `DriveTwin` and `tools/sim_demo` build it with `FromProfile`, which passes the profile's cap.
- No contract change, no part change, no ADR.
- The firmware port item in `docs/iterations.md` now names the cap and asks for the capped turn in the shared boundary table.
- CI on 074b351, the last reviewed commit: all six required jobs passed (`prose`, `profiles-and-urdf`, `python-tests`, `cad`, `unity-core`, `ros2-build`). `python-tests` ran the ros2_ws tests with 600 passed and 3 skipped, and the `tools` tests with 184 passed and 22 skipped. `unity-core` ran 382 core tests and 15 bridge tests, and `sim_demo check` passed. The `sim` job skipped 074b351 because only a doc changed. It passed on 87f420f, the first commit.

Review findings ([review 6321459978](https://github.com/aic3/auto_rover/pull/147#pullrequestreview-6321459978), Approve with suggestions, and [re-review 6321503948](https://github.com/aic3/auto_rover/pull/147#pullrequestreview-6321503948), Approve):

| ID | Finding | Handled |
| --- | --- | --- |
| F1 | The firmware port item didn't name the cap, so a port of the old formula would turn wider than the sim | The item names `drive.max_wheel_speed` and the capped-turn case for the shared table, 074b351. Resolved in the re-review |

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 1 | 10 |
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

- Done in Iteration 1 — Rolling chassis: Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- Added to Iteration 1 — Rolling chassis: Port the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
- Removed or reworded in Iteration 1 — Rolling chassis: Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.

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
- [x] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [ ] Port the stale-command rule, the skid-steer math and the `drive.max_wheel_speed` cap to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests, including the capped turn: 0.6 m/s and 2.0 rad/s on the 0.202 m track give 0.323 and 0.650 m/s.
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
2. **More iteration 1 software.** The `twinrover_base` package can start without hardware: the micro-ROS agent launch, `joint_states` and battery topics, tested without a rover.
3. **Iteration 1 hardware.** Printing the chassis parts, the firmware, and the measurements (Wi-Fi latency, watchdog, system identification, effective track) wait for parts and the owner's printer.

## Risks and open questions

- The 0.65 m/s cap is proposed from the gearmotor's no-load figure. Under load the motors will run slower, likely near or below the 0.6 m/s `max_speed`, and the loader then refuses a measured cap below 0.6 m/s. If that happens, we lower `max_speed` with it.
- The cap changes how the sim turns at speed: a fast turn now runs slower instead of driving the outer wheel past what the motors can do. CI's `sim` drive passed on 87f420f with the cap in place. The nightly gate run hasn't run with it yet.
- Nothing ran in the Unity editor or on hardware in this stage.
