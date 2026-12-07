# Status review 0064: the smoke test's topic checks ask without the daemon

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#115](https://github.com/aic3/auto_rover/pull/115), 2 commits besides this review, 3 files, +33 / -4 lines
- **Previous review:** [0062](0062-2026-12-07-unity-smoke-test.md). PR 113's review, 0063, is on its own branch and not merged yet.

## Accomplished

- **Topic checks ask again with `--no-daemon`.** In `ros2_ws/scripts/smoke_lib.sh`, `check_ok` asks `ros2 topic info` through the daemon first, and if that answer doesn't match, asks again without it. The lifecycle and `use_sim_time` checks already did this. It fixes the failure in CI run [47704633780](https://github.com/aic3/auto_rover/actions/runs/47704633780) on PR 110: every node of `twinrover_v1_outdoor` was up, but the daemon's stale graph answered "Unknown topic" or a count of 0 for running publishers for the whole 90 s wait.
- **A failure report shows both answers.** `report()` prints `ros2 topic info` for each missing topic with and without the daemon, so the log shows which way a check failed.
- **3 new tests** in `tools/test_smoke_lib.py`. The 2 that need the fallback fail against `main`'s `smoke_lib.sh`.

## Changes since the previous review

- `ros2_ws/scripts/smoke_lib.sh`, `tools/test_smoke_lib.py` and a CHANGELOG line. No ROS node, launch file or profile changed.
- Opened [issue 116](https://github.com/aic3/auto_rover/issues/116) for the other `ros2-build` failure, which this doesn't fix: a later profile's nodes never answer lifecycle services, even without the daemon. Runs [47691144303](https://github.com/aic3/auto_rover/actions/runs/47691144303) and [47703339516](https://github.com/aic3/auto_rover/actions/runs/47703339516) on `main` and [47729375155](https://github.com/aic3/auto_rover/actions/runs/47729375155) on PR 113 show it.
- Tests on 70e360e, the last reviewed commit, in CI ([run 47731575006](https://github.com/aic3/auto_rover/actions/runs/47731575006)): all 6 jobs passed. 436 Python tests passed and 3 skipped, 105 tool tests passed and 19 skipped in `python-tests`, and the ROS 2 build ran 439 tests with 0 failures and 2 skipped, then passed bringup for every profile.
- Review: one review and one re-review, 4 findings.
  - F1 (issue, blocking): the first version blamed the stale daemon for all four failures, but only 47704633780 was that. Fixed in 70e360e: the comment, the CHANGELOG and the PR body cite only that run, and issue 116 holds the rest.
  - F2 (issue, non-blocking): the `wait_for` timing comment didn't cover topic checks. Fixed in 70e360e.
  - F3 (suggestion): print the direct topic answer in `report()`. Done in 70e360e.
  - F4 (suggestion): run `ros2 daemon stop` between profiles. Left for issue 116, with a note there, along with the `action` check that still has no fallback.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 7 | 5 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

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
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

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
- [ ] MCAP recording with metadata; Foxglove layout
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

- [ ] Buy an RTK GNSS board + antenna (about $250, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

- Find why a later profile's nodes sometimes never answer in the bringup smoke test ([issue 116](https://github.com/aic3/auto_rover/issues/116)). Until then `ros2-build` fails now and then, and a re-run passes.
- Then the phase C and gate run work that review 0062 lists.

## Risks and open questions

- **`ros2-build` still fails sometimes.** This fixes one of the two failures we've seen. The other (issue 116) needs a root cause, not more re-runs.
- **One green run doesn't prove the fix.** The failure it fixes was intermittent, so we'll only know from the next runs on `main`.
- **Topic checks now cost more while a launch starts.** Each missing topic check makes a second `ros2` call per pass, up to 12 s more. `wait_for` stops at its 90 s deadline, so it can't run long, but a slow start leaves fewer passes.
