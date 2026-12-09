# Status review 0084: two rovers in one saved map in the sim

- **Date:** 2026-12-09
- **Stage:** [aic3/auto_rover#143](https://github.com/aic3/auto_rover/pull/143), 5 commits besides this review, 14 files, +590 / -38 lines
- **Previous review:** [0083](0083-2026-12-09-one-saved-map.md)

## Accomplished

- **Two rovers localize in one saved map in CI.** The sim job's default run is now `fleet:clutter_s1`. `route_drive.sh` drives `clutter_s1` with `rover_1` and, with `ROUTE_SAVE_MAP`, saves its map with `save_map.sh`. Then `ros2_ws/scripts/fleet_drive.sh` drives the course again while Unity's `Nav2RouteTest` adds `scout`. Both rovers start bringup with `map:=` and `map_pose:=`, `rover_1` first and `scout` once `rover_1`'s Nav2 is active. `fleet_check.py agree` checks that each rover's pose on `/fleet/poses` is within 0.2 m of its ground truth, before and after `rover_1` drives the gate's 4 goals with `scout` standing beside the start. This is the first run of slam_toolbox's localization node and of the fleet's peer marks on the costmaps.
- **Measured.** On the reviewed commit 0364d39 ([run 48410000945](https://github.com/aic3/auto_rover/actions/runs/48410000945)), the mapping run passed in 180 s. In the fleet run, Nav2 was active on `rover_1` after 33 s and on `scout` after 80 s, counted from the script's start. Both start checks were 0.000 m off. `rover_1` reached all 4 goals and ended 0.006 m from its true pose. The run took 204 s. The run before it, on 10318db ([run 48407156930](https://github.com/aic3/auto_rover/actions/runs/48407156930)), also passed, with `rover_1` 0.013 m off after the drive.
- **bt_navigator waits 10 s for each server** when its tree loads (`wait_for_service_timeout` in `config/base/nav2.yaml`, Nav2's default is 1 s). This changes every rover's bringup, not only CI's.
- **CI plumbing.** `tools/ci_nav2_courses.sh` takes `fleet:COURSE`, skips the fleet run when the first run saved no map, and checks `FLEET_PROFILE` (a committed profile, `variants/scout.yaml` by default) before it reaches the `bash -c` string. Unity gets the `name` from that profile through `TWINROVER_ROUTE_FLEET`. The fleet run records `rover_1` and writes the CPU report, as a single-rover run does.
- **Tests.** CI at 0364d39 passed all 7 jobs. `python-tests` ran 591 passed and 3 skipped in the packages and 184 passed and 22 skipped in `tools`. `ros2-build`'s `colcon test` ran 598 tests with 0 failures and 2 skipped. New tests: 8 in `tools/test_fleet_check.py`, 6 in `tools/test_ci_nav2_courses.py`, and one more assertion in `test_params.py`.
- **Not verified.** The start check can't show that scan matching works, because `map_pose` comes from the same ground truth. Only `rover_1`'s check after the drive shows it. `scout` never moves, and the two rovers never move at the same time. Nothing ran on hardware.

## Changes since the previous review

- New `ros2_ws/scripts/fleet_drive.sh`, `ros2_ws/scripts/fleet_check.py` and `tools/test_fleet_check.py`. `route_drive.sh` gains `ROUTE_SAVE_MAP`. `Nav2RouteTest.cs` reads `TWINROVER_ROUTE_FLEET`. `unity.yml` drives `fleet:clutter_s1` on pushes and pull requests.
- ADR 0010's last consequence and the iteration 6 notes in `docs/iterations.md` now record the sim result.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/143#pullrequestreview-6269057556), re-reviews [1](https://github.com/aic3/auto_rover/pull/143#pullrequestreview-6269333151), [2](https://github.com/aic3/auto_rover/pull/143#pullrequestreview-6269596210) and [3](https://github.com/aic3/auto_rover/pull/143#pullrequestreview-6269857968)):
  - F1 (issue): the fleet run failed in CI. Two bringups at once beside Unity on 4 cores left 71 lifecycle calls unanswered, and no Nav2 came up in 300 s. Starting them one at a time got `rover_1` up, but `scout`'s tree then failed to load 15 times on `is_path_valid` with the 1 s wait. Fixed with the 10 s wait, and the job has passed twice since.
  - F2 (suggestion): the start check can't prove localization. Documented in the script and the CHANGELOG, because slam_toolbox doesn't correct a rover standing still, so a start offset wouldn't test it.
  - F3 (suggestion): reuse `twinrover_eval`'s frame math. Done.
  - F4 (suggestion): share setup code between the two drive scripts. Withdrawn by the reviewer.
  - F5 (suggestion): one fleet setting. `FLEET_PROFILE` is checked, and Unity gets its `name`.
  - F6 (suggestion): recording and CPU report for the fleet run. Done.
  - F7, F8 (nitpicks): crash reports name the rover, and `profile_name` reads names in one place.
  - F9 (nitpick): the PR body was out of date. Updated.
  - F10 (issue): no test for the new wait. Added to `test_bt_navigator_settings_from_ci_failures`.
  - F11 (nitpick): `docs/iterations.md` said two rovers drive. It now says one drives.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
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

- Added to Iteration 6 — Second rover, fleet (done): Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. CI's sim job starts two rovers in a saved map of `clutter_s1` and drives one of them (`scripts/fleet_drive.sh`). Not yet tried on hardware
- Added to Iteration 6 — Second rover, fleet (done): `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. In the sim, `rover_1` drives `clutter_s1` with `scout` standing beside the start. Two rovers haven't driven together for real, or both moving at once
- Removed or reworded in Iteration 6 — Second rover, fleet: Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. Not yet driven with two rovers
- Removed or reworded in Iteration 6 — Second rover, fleet: `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. Two rovers haven't driven together yet, in the sim or for real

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
- [x] `rmw_zenoh` with routers; namespaces from profiles: `router.launch.py`, one router per host, and CI's smoke test across two routers. Not yet run over Wi-Fi
- [x] Decide how the rovers share one `map` frame: every rover localizes in one saved map ([ADR 0010](adr/0010-one-saved-map-for-the-fleet.md)), with bringup's `map:=` and `map_pose:=` and `scripts/save_map.sh`. CI's sim job starts two rovers in a saved map of `clutter_s1` and drives one of them (`scripts/fleet_drive.sh`). Not yet tried on hardware
- [x] `twinrover_fleet`: coordinator, `/fleet/poses`, `/fleet/events` (contract 2.4). Each rover's costmaps mark the others from `/fleet/poses`. In the sim, `rover_1` drives `clutter_s1` with `scout` standing beside the start. Two rovers haven't driven together for real, or both moving at once
- [ ] Unity spawns N rovers from profiles; Shadow mode shows the fleet

#### Iteration 7 — Outdoor

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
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

- Drive both rovers at once in the sim, so each plans around a moving peer, and give `scout` goals of its own.
- Measure how far off `map_pose` can be before slam_toolbox locks onto the wrong place, with a rover that moves after a rough start.
- Shadow mode showing the fleet, the rest of [issue 38](https://github.com/aic3/auto_rover/issues/38), which needs live rovers.

## Risks and open questions

- Two bringups at once didn't come up on CI's 4-core runner. In the first run, 71 `ros2 lifecycle` calls got no answer in 5 s. A Pi 5 runs only one rover, but `lifecycle_up.sh` starts a `ros2` CLI process every second per node, and that cost is unmeasured.
- We don't know yet whether the 10 s wait fixed slow discovery or only hid it. A green run prints no launch logs, so it doesn't show how long `scout`'s tree waited. If it fails again, `fleet_drive.sh`'s report lists the rover's nodes and services without the daemon, and the next step is the fleet run on `rmw_zenoh_cpp`.
- The sim job now takes about 7 minutes of driving instead of 3, inside its 90-minute limit.
