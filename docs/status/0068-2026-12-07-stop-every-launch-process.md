# Status review 0068: Stop every process of a smoke test launch, one ROS domain per profile

- **Date:** 2026-12-07
- **Stage:** [PR 120](https://github.com/aic3/auto_rover/pull/120), 2 commits before this review, 5 files, +116 / -12 lines
- **Previous review:** [0067](0067-2026-12-07-drivetwin-force-limit.md)

## Accomplished

- Found the root cause of the intermittent `ros2-build` failure in [issue 116](https://github.com/aic3/auto_rover/issues/116). We timed every launch stop in the last 28 `ros2-build` logs. A stop took 11 s three times, and the next profile failed both times there was a next profile (runs 47691144303 and 47703339516). Every other stop took 1 to 6 s, and the next profile passed. 11 s means a node ignored INT for 10 s, so `stop_launch` sent TERM, launch exited at once, and the stuck node lived on because we only waited for launch.
- `stop_session` in `ros2_ws/scripts/smoke_lib.sh` now sends INT, TERM and KILL to every process in launch's session and waits until none is left, at most 10 s per signal. It prints any process that ignored a signal, so the next hang names its node. The scout profile's stand-in clock is started and stopped the same way.
- CI runs each profile in its own `ROS_DOMAIN_ID`, so leftover Fast DDS ports and daemon caches from one launch can't reach the next.
- `tools/test_smoke_lib.py` gains 3 tests that use real processes. With the old stop logic, the 2 "outlives its launch" tests fail in under 1 s.
- Verified in CI run 47758483187 on 3ccb697: all 6 jobs passed, `colcon test` ran 439 tests with 0 failures, `python-tests` had 436 passed and 109 passed in `tools`, and all 4 profiles passed the smoke test with no "still running" lines.

## Changes since the previous review

- CI: the bringup step sets `ROS_DOMAIN_ID` to 1, 2, 3 and 4 for the four profiles.
- Smoke test: launch and the stand-in clock are stopped by session, not by process group.
- Review findings from the [first review](https://github.com/aic3/auto_rover/pull/120#pullrequestreview-6216169796), all fixed in 3ccb697 and checked in the [re-review](https://github.com/aic3/auto_rover/pull/120#pullrequestreview-6216251869):
  - F1 (issue, non-blocking): the comment said the ros2 daemon starts its own session. ros2cli doesn't, so the comment now says it can be stopped with launch's session.
  - F2 (issue, non-blocking): the clock's `wait` had no limit. The clock now runs in its own session and stops through `stop_session`.
  - F3 (suggestion): the new tests could time out after 30 s and leave a child running. They now fail fast and kill the child in a finalizer.
  - F4 (nitpick): wrapped a long comment line.
  - F5 (nitpick): one line of the PR description was out of date. Updated.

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

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

1. Watch the next `ros2-build` runs on `main`. A stop with "still running" lines names the node that hangs on INT, which we can then fix at its source.
2. Rerun the phase E gate on the owner's PC with PRs 118 and 119 on `main`, and record where Nav2 fails (#9).
3. Fix what the gate run turns up, then record the gate numbers on #9 and in the CHANGELOG.
4. In iteration 1, measure the gearmotor's stall torque and put it in the profile (#121).

## Risks and open questions

- No run since the fix has hit the hang, so CI hasn't yet shown the fix working on a real hang. The tests show the new stop kills a process that ignores INT and TERM, and the domain per profile isolates each launch even if something survives.
- We haven't found which node hangs on INT, or why. Fast DDS shared memory is our best guess, not a measurement.
- Review 0067's risks still hold: the sim's safe wheel force window is only 0.2 to 0.3 N·m, and the real gearmotor's stall torque is unmeasured.
