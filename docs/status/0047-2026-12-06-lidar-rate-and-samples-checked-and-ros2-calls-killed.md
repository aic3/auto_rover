# Status review 0047: Lidar rate and samples checked, and ros2 calls killed after their timeout

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#98](https://github.com/aic3/auto_rover/pull/98), 4 commits of code and docs before this review, 8 files
- **Previous review:** [0046](0046-2026-12-06-lifecycle-up-reports-refused-transitions.md)

## Accomplished

- **The `bt_navigator` smoke failure has a cause and a fix.** In CI runs 47630972731 (attempt 1) and 47635375129, `lifecycle_up.sh` for `bt_navigator` went silent, and the smoke test failed "bt_navigator should wait for the planner". The state lines this PR adds showed where the script stopped in the second run: after "is inactive", at its `ros2 lifecycle get` of the planner, which was stuck in `activate` waiting for TF. rclpy installs its own SIGTERM handler, which shuts rclpy's context down and wakes its executors but doesn't end the process. So `timeout 5` sent a TERM that the blocked CLI survived, and the script waited on it for good. Every `timeout N ros2` in `lifecycle_up.sh`, `smoke_lib.sh` and `smoke_bringup.sh` is now `timeout -k 2 N ros2`, which sends a KILL 2 s later. `lifecycle_up.sh` reports exit 137 as "no answer in 5 s". The reviewer confirmed the rclpy behavior in `signal_handler.cpp` on rolling. One green run on 306e7ed shows the fix breaks nothing, but the failure was intermittent, so it doesn't prove the flake is gone.
- **`lifecycle_up.sh` prints each new lifecycle state of its node once**, such as `/rover_1/bt_navigator is inactive`. That's what located the hang above, and it will locate the next one.
- **`validate()` checks a `lidar_2d` sensor's `rate_hz` and `samples_per_scan` when given.** `rate_hz` must be a finite number of hertz above 0, and `samples_per_scan` a whole number from 2 to 10,000 (`MAX_LIDAR_SAMPLES`). Unity's `LidarScan` already refused a rate at or below 0 and fewer than 2 samples. Our check is stricter: Unity reads null as the default, `450.0` as 450, and a NaN rate as valid, and casts as many rays per scan as any 32-bit count asks for.
- **`test_lifecycle_up` gets 180 s under ctest.** With 19 tests it took about 62 s, past ctest's default 60 s, and `colcon test` stopped it in run 47634337554. With 20 tests it takes 74.5 s in CI.

## Changes since the previous review

- `test_profile.py` goes from 113 to 123 tests, and `test_lifecycle_up.py` from 17 to 20. Planted mutants, all caught:
  - In `profile.py`: a `>= 1` sample limit, accepting floats, no `rate_hz` check, requiring the keys, no upper cap, and `<` instead of `<=` for the cap.
  - In `lifecycle_up.sh`: no state line, a state line on every pass, plain `timeout 5` (the test hangs to its 40 s limit), and no exit 137 mapping.
  - One mutant survived, dropping a `bool` exclusion on `samples_per_scan`. `true` counts as 1 and fails `>= 2` anyway, so we removed that clause.
- Tests on 306e7ed in CI (run 47636060678): all 6 jobs passed. 370 Python tests passed and 3 skipped, 75 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 377 tests with 2 skipped and 0 failures, then passed bringup for all 4 profiles in 210 s, inside main's 181 to 221 s.
- Review: one review and two re-reviews, 5 findings.
  - F1 (issue, non-blocking): no upper bound on `samples_per_scan`. Fixed in d7a1c19.
  - F2 (suggestion): say the check is stricter than Unity's. Fixed in d7a1c19.
  - F3 (suggestion): make the script's poll interval configurable so its tests run faster. Moved to the next PR.
  - F4 (nitpick): `MAX_LIDAR_SAMPLES` split a comment from its tuple. Fixed in 306e7ed.
  - F5 (nitpick): a comment in `smoke_lib.sh` still says a check takes up to 10 s. It's now up to 12 s, or 24 s with the `--no-daemon` retry. Carried into the next PR.

## Risks

- **The `bt_navigator` fix is proven by the code and a fake, not by repeat CI runs.** If "bt_navigator should wait for the planner" fails again, the state lines and the new "no answer in 5 s" lines should show whether a call still hangs.
- **`ekf_node` segfaulted in two CI runs**, 47558729672 and 47597077250, with exit code -11. Unchanged from 0045.
- **`test_lifecycle_up` takes 74.5 s**, mostly the script's fixed 1 s and 4 s sleeps. The 180 s limit covers it for now.
- **`validate()` doesn't check the ToF and IMU parameters yet.** Unity's `TofGrid` and `ImuModel` check theirs when they load the profile.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- F3 and F5: a `LIFECYCLE_UP_POLL_S` setting with a default of 1 s, set lower in the tests, and the corrected comment in `smoke_lib.sh`.
- Look into the `ekf_node` exit -11 crashes from the two CI logs.
- `validate()` checks the ToF and IMU parameters as `TofGrid` and `ImuModel` do.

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
