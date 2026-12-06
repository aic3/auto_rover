# Status review 0045: Lifecycle calls look past a stale ros2 daemon

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#96](https://github.com/aic3/auto_rover/pull/96), 2 commits of code and docs before this review, 5 files
- **Previous review:** [0044](0044-2026-12-06-lidar-range-checked-in-profile-validate.md)

## Accomplished

- **`lifecycle_up.sh` and the smoke test's lifecycle checks repeat a call with `--no-daemon` when it answers "Node not found".** This came from a `ros2-build` failure on PR 95's docs-only status review commit, in CI run 47622374684. There, `bt_navigator` was never configured in 90 s. Its process ran and its `transition_event` topic was listed, but every `ros2 lifecycle` call answered "Node not found", and the re-run passed. Those calls look the node up in the `ros2` daemon's cached copy of the ROS graph, so we think the daemon's copy missed the node. We haven't reproduced it, so that's our best explanation, not a proven cause.
- **`lifecycle_up.sh` says why a call failed**, once each time the reason changes, and says when a direct lookup found a node the daemon missed. Before, every error went to `/dev/null`. This runs on the rover at bringup too.
- **A failed lifecycle check in the smoke test prints `ros2 lifecycle get` both with and without the daemon**, so a repeat shows whether the two disagree.

## Changes since the previous review

- The first version used `--no-daemon` on every call. Each such call joins discovery twice and spins 0.5 s each time. The "Launch bringup for each profile" step took 310 s on it, against 181 to 221 s on 12 main runs, and the collision monitor came back after a crash in 13 to 27 s instead of 8 to 13 s. The review's F1 blocked it. The daemon-first version took 195 s, and all 12 times the smoke test prints are inside main's range.
- `test_lifecycle_up.py` gains 4 tests and `tools/test_smoke_lib.py` gains 3. Planted mutants, all caught:
  - In `lifecycle_up.sh`: no fallback fails 1 test, `--no-daemon` on every call fails 6, stderr in the state fails 3. Printing the daemon note every time, dropping it, printing an error every time, and dropping the error line each fail 1.
  - In `smoke_lib.sh`: no fallback fails 2, and `--no-daemon` on every call fails 6.
- Tests on 0e931fb in CI (run 47626243938): all 6 jobs passed. 350 Python tests passed and 3 skipped, 75 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 357 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review and one re-review, 4 findings, all resolved.
  - F1 (blocking): `--no-daemon` on every call slowed bringup. Fixed in 0e931fb with the daemon-first fallback.
  - F2 (suggestion): `lifecycle_up.sh` hid every error. Fixed in 0e931fb.
  - F3 (nitpick): the "print once" check keys on the error text alone, so the same error for a second node isn't printed. Carried into the next PR.
  - F4 (nitpick): a failed `set` exits 0 in ros2cli, so its stderr isn't printed. The node logs its own error. Carried into the next PR.

## Risks

- **`ekf_node` segfaulted in two CI runs.** In runs 47558729672 and 47597077250, `ekf_filter_node` died with exit code -11 during the smoke test, and the CLI then said "Node not found" for it. This PR doesn't touch that, and we don't know the cause. If it happens on the rover, the EKF stops publishing `odometry/filtered` until it's restarted.
- **The daemon explanation isn't proven.** If the `bt_navigator` failure comes back, the new messages and the two-way report should show whether the daemon was the cause.
- **`validate()` doesn't check the lidar's `rate_hz` or `samples_per_scan`, or the ToF and IMU parameters.** Unity's `LidarScan`, `TofGrid` and `ImuModel` check theirs when they load the profile.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Fix F3 and F4 from this review in `lifecycle_up.sh`.
- Fix the two nitpicks from the PR 95 review: add the `range_min: true` and `range_max: .inf` cases, and test that a disabled lidar still needs a range.
- `validate()` checks the lidar's `rate_hz` and `samples_per_scan` as `LidarScan` does.
- Look into the `ekf_node` exit -11 crashes from the two CI logs.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- Import the URDF generated from `twinrover_v1.yaml`
- Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print tolerance coupons in PLA and TPU; record offsets in the profile
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

### Roadmap changes since the previous review

- No checklist items changed.

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [ ] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [ ] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [ ] Import the URDF generated from `twinrover_v1.yaml`
- [ ] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [ ] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print tolerance coupons in PLA and TPU; record offsets in the profile
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

#### Iteration 1 — Rolling chassis

- [ ] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19; P06 tires in TPU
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

- [ ] Enclosed printer; ASA tolerance coupon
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
