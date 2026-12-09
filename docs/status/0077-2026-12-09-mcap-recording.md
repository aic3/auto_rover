# Status review 0077: runs record to MCAP, with a Foxglove layout

- **Date:** 2026-12-09
- **Stage:** [aic3/auto_rover#134](https://github.com/aic3/auto_rover/pull/134), 4 commits besides this review (one is a merge from `main`), 15 files, +831 / -8 lines
- **Previous review:** [0076](0076-2026-12-09-nav2-ready-before-goals.md)

## Accomplished

- **Bringup records a run to MCAP** ([issue 18](https://github.com/aic3/auto_rover/issues/18)). `record:=true` starts `ros2 bag record` into `~/twinrover_bags/<profile>_<start time>/`, with `zstd_fast` compression and a new file every 600 s. The topic list is `twinrover_bringup/record/record.yaml`: the contract's per-rover topics, `/clock`, Nav2's plan, goal feedback and status, and the collision points. Nav2's action topics are hidden, so the recorder gets `--include-hidden-topics`.
- **Each recording says where it came from.** Its `custom_data` holds the git commit and whether the checkout had changes, the profile's name, file and SHA-256, the namespace, iteration, environment and contract version, and whether it came from the sim or the rover. The firmware version reads `none` in the sim and `unknown` on the rover until iteration 1's firmware publishes one.
- **CI checks a real recording.** `route_drive.sh` records every course the `sim` job drives and fails the course if the bag lacks the drive's topics or its metadata. In run 48199714133 at 9f1b893, `clutter_s1` passed 4 of 4 goals and its recording held 62,215 messages on 21 topics over 121.9 s, with all ten metadata fields.
- **Foxglove.** `foxglove:=true` starts `foxglove_bridge` on port 8765, now an `exec_depend` of `twinrover_bringup`. `twinrover_bringup/foxglove/twinrover.json` shows the map, scan, plan and model in 3D, plots of commanded and measured speed and yaw rate, and the bumper, e-stop and Nav2 feedback. Nobody has opened it on a recording yet, so `docs/iterations.md` keeps that check open.
- **Tests.** `test_recording.py` has 16 tests, and one fails if `record.yaml` misses a contract topic. CI at 9f1b893 passed all 6 required jobs: `python-tests` ran 462 passed and 3 skipped in the packages and 138 passed and 22 skipped in `tools`, and `ros2-build` ran the 16 recording tests and the bringup smoke test.

## Changes since the previous review

- New `twinrover_description/recording.py`, `launch_args.declare_record()`, `twinrover_bringup/launch/record.launch.py`, `record/record.yaml`, `foxglove/twinrover.json` and its README.
- `bringup.launch.py` takes `record`, `record_dir`, `record_name` and `foxglove`.
- `docs/iterations.md` splits the old item in two. MCAP recording is done, and the Foxglove TF check stays open.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/134#pullrequestreview-6251717356), [re-review](https://github.com/aic3/auto_rover/pull/134#pullrequestreview-6252238352), [second re-review](https://github.com/aic3/auto_rover/pull/134#pullrequestreview-6252341986)):
  - F1 (issue): rosbag2 dropped Nav2's hidden action topics. Fixed in c9edb4c with `--include-hidden-topics` and a test.
  - F2 (issue): a rover recording said `firmware=none`. It says `unknown` now, in c9edb4c.
  - F3 (suggestion): make `foxglove_bridge` a real dependency. Done in c9edb4c.
  - F4 (suggestion): `record_dir` and `record_name` were declared twice. Both launch files use `declare_record()` now.
  - F5 (issue): a rerun into the same folder checked the old bag. `route_drive.sh` deletes it first, in 9f1b893.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 2 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)

### Roadmap changes since the previous review

- Added to Iteration 2 — Lidar autonomy (done): MCAP recording with metadata: `record:=true` on bringup, checked on every CI drive in the sim. The firmware version joins the metadata once iteration 1's firmware publishes it
- Added to Iteration 2 — Lidar autonomy: Foxglove layout: open `twinrover_bringup/foxglove/twinrover.json` on a recording and check that the 3D panel finds the transforms on `/rover_1/tf`
- Removed or reworded in Iteration 2 — Lidar autonomy: MCAP recording with metadata; Foxglove layout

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
- [ ] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [ ] Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.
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
- [ ] `rmw_zenoh` with routers; namespaces from profiles
- [ ] Decide how the rovers share one `map` frame: localize in one saved map, or merge the rovers' maps ([ADR 0006](adr/0006-per-rover-tf-topics.md))
- [ ] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events`
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

#### Iteration 7 — Outdoor

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
- [ ] Reprint exposed parts in ASA; print P03 gasket, P13 glands, P22 seal, P10 hood
- [ ] Outdoor overlay without GNSS: slam_toolbox outdoor map, local EKF, lower speed limits, IMU tilt limits; `twinrover_v1_outdoor.yaml`
- [ ] Unity terrain worlds with walls and fences in lidar range; sun-degraded ToF
- [ ] Splash test with a garden hose spray; inspect inside the tub

#### Later — GNSS add-on (optional)

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Open `twinrover.json` in Foxglove on a CI recording and check that the 3D panel finds the transforms on `/rover_1/tf`. Issue 18 stays open for that.
- The outdoor overlay and tilt guard (PR 135) are next to merge. It has to add `tilt_lock` to `record.yaml`, because the contract test requires every contract topic.
- Terrain worlds and sun-degraded ToF ([issue 43](https://github.com/aic3/auto_rover/issues/43)).

## Risks and open questions

- A 2 min drive made 62,215 messages. We haven't measured the bag size on disk or the recorder's CPU on the Pi 5.
- The Foxglove layout is untested.
