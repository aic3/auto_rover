# Status review 0098: Put the watchdog timeout in the profile as drive.cmd_timeout_s

- **Date:** 2026-12-16
- **Stage:** [PR 161](https://github.com/aic3/auto_rover/pull/161), 2 commits, 22 files, +90 / -27 lines before this review
- **Previous review:** [0097](0097-2026-12-15-p04-rb-membrane.md)

## Accomplished

- **`drive.cmd_timeout_s` in the profile.** `base.yaml` sets it to 0.5 s, proposed, the same as the firmware's `CMD_TIMEOUT_US`. The profile check requires it above 0 and finite, like the drive's speed limits, and the Unity profile JSON is regenerated. `test_profile.py` has 3 new cases: missing, 0 and NaN.
- **The Unity drive twin reads it.** `DriveCommand.FromProfile` builds the skid-steer and the arrival timeout from the profile and refuses a missing or bad timeout with a `ProfileException` that names the key. `DriveTwin` and `tools/sim_demo` use it, and the sim demo's command-safety scenario checks each fault against the command's own timeout. The constructor now needs the timeout, so `DriveCommand.DefaultArrivalTimeout` is gone and the twin has no second copy of the value. `DriveCommandTests` has 5 new cases, including one that changes the profile's timeout to 0.2 s and checks the wheels stop at 0.2 s.
- **The firmware checks it.** `firmware/test/test_board.py` checks `CMD_TIMEOUT_US` against `drive.cmd_timeout_s` in both profiles a v1 rA board drives, `twinrover_v1.yaml` and `variants/chassis.yaml`. The firmware can't read the profile at run time, so this test is what keeps the two in step.

## Changes since the previous review

- `twinrover_description`: a new required drive key. `DRIVE_LIMITS` is renamed `DRIVE_POSITIVE_KEYS`, since it now holds a timeout too.
- Unity Core: `DriveSpec.CmdTimeoutS`, `DriveCommand.FromProfile`, and `SkidSteer.Require` is now internal so both share one check. `DriveCommand`'s constructor takes the timeout as its second argument.
- Docs: `docs/iterations.md` splits the iteration 1 item. Putting the key in the profile and reading it in the twin is done. Measuring the stop time, wheel drive damping and force limit stays open. `docs/base-protocol.md`, `firmware/README.md`, `unity/README.md`, `tools/sim_demo/README.md` and the CHANGELOG name the profile key.
- No contract change, no part change, no ADR.
- CI on 87ea74b, the last reviewed commit: all seven required jobs passed (`prose`, `profiles-and-urdf`, `python-tests`, `cad`, `unity-core`, `firmware`, `ros2-build`), and the `sim` job passed too. `python-tests` ran the ros2_ws tests with 729 passed and 4 skipped, and the `tools` tests with 189 passed and 28 skipped. `unity-core` ran 387 core tests and 15 bridge tests, and `sim_demo check` passed. `firmware` ran 22 pytest cases.
- On the first commit, 001c609, the `sim` job failed on `clutter_s1_fleet` with `/scout/bt_navigator is not active`. `main`'s scheduled run on 3a0f345 failed the same way an hour earlier, on `rooms_s2`, so it isn't from this PR. It passed on 87ea74b.

Review findings ([review 6373863794](https://github.com/aic3/auto_rover/pull/161#pullrequestreview-6373863794), Approve with suggestions, and [re-review 6374300847](https://github.com/aic3/auto_rover/pull/161#pullrequestreview-6374300847), Approve with suggestions):

| ID | Finding | Handled |
| --- | --- | --- |
| F1 | `FromProfile`'s timeout check copied `SkidSteer.Require` | `Require` is internal and `FromProfile` calls it, 87ea74b. Resolved |
| F2 | `DefaultArrivalTimeout` kept a second copy of the profile value | The constructor needs the timeout and the constant is gone, 87ea74b. Resolved |
| F3 | `DRIVE_LIMITS` no longer fit, since it holds a timeout (nitpick) | Renamed `DRIVE_POSITIVE_KEYS`, 87ea74b. Resolved |
| F4 | The renamed tuple's second line keeps the old indent (nitpick) | Left for the next change to `profile.py`, since it's whitespace only. Answered |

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

## Next up

1. **Parts for iteration 1.** The gearmotors, Tenergy pack, IMU, 10 A fuse and pack plug are still to buy. The owner's assembly and first power-on checklist covers the build from here.
2. **Bench checks.** Flash firmware 0.1.0 on the ESP32-S3 and run the five bench checks in `firmware/README.md`. It has never run on a board.
3. **P18 and P19.** The battery tray and electronics plate need the pack and boards measured.

## Risks and open questions

- 0.5 s is still proposed. Iteration 1 measures the watchdog's stop time on the rover, and the profile, `CMD_TIMEOUT_US` and the twin change together from then on.
- Nothing ran in the Unity editor or on hardware in this stage. The `unity-core` job compiles the package as Unity would and runs the Core tests, and the `sim` job drove `clutter_s1` with the twin reading the new key.
- The `sim` job's Nav2 startup failure on 001c609 and on `main` looks like the lifecycle flake family in [issue 116](https://github.com/aic3/auto_rover/issues/116).
