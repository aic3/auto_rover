# Status review 0046: lifecycle_up.sh reports refused transitions

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#97](https://github.com/aic3/auto_rover/pull/97), 2 commits of code and docs before this review, 4 files
- **Previous review:** [0045](0045-2026-12-06-lifecycle-calls-fall-back-past-the-ros2-daemon.md)

## Accomplished

- **`lifecycle_up.sh` reports a `ros2 lifecycle set` that fails but exits 0.** ros2cli's `set.py` exits 0 when the node refuses the transition ("Transitioning failed") and when the service call raises ("Exception while calling service"), with that line on stderr. Before, the script printed nothing for either, so a node that kept refusing `activate` ended with only "did not reach active". It still retries the same way. We checked `set.py` on `rolling`, and the reviewer checked `lyrical`, `kilted` and `jazzy` too.
- **The "say once" check now keys on the call, the node, the transition and the message.** Before, it keyed on the message alone. So after the planner's lookup failed with "Node not found", the same failure for `bt_navigator` wasn't printed, and a refused `activate` after a refused `configure` wasn't either.
- **Three profile test cases from the PR 95 review:** a `range_min` of `true`, a `range_max` of infinity, and a disabled lidar whose `range_min` is still checked.

## Changes since the previous review

- `test_lifecycle_up.py` goes from 13 to 17 tests, and `test_profile.py` from 110 to 113. Planted mutants, all caught by their new test:
  - Keying on the message alone fails `test_says_when_another_call_fails_the_same_way`.
  - Leaving the transition out of the key fails `test_says_which_transition_was_refused`.
  - Dropping the "Transitioning failed" match fails `test_says_once_when_the_node_refuses_a_transition`.
  - Dropping the "Exception while calling service" match fails `test_says_when_the_change_state_call_raises`.
  - Skipping disabled lidars in `validate()` fails `test_a_disabled_lidar_still_needs_a_valid_range`.
- Tests on b63715b in CI (run 47630972731, attempt 2): all 6 jobs passed. 357 Python tests passed and 3 skipped, 75 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 364 tests with 2 skipped and 0 failures, then passed bringup in 204 s, inside main's 181 to 221 s.
- Attempt 1 of that run failed one smoke check, and the reviewer started the one re-run. See Risks.
- Review: one review and one re-review, 2 findings, both resolved in b63715b.
  - F1 (issue, non-blocking): the key left out the transition. Fixed.
  - F2 (suggestion): "Exception while calling service" wasn't reported. Fixed.

## Risks

- **`lifecycle_up.sh` for `bt_navigator` went silent in one CI run.** In attempt 1 of run 47630972731, on `variants/scout.yaml`, `bt_navigator` logged "Configuring" at 09:07:14.9, and the smoke test failed at 09:07:46.1 because the "waiting for /scout/planner_server" line never came. In those 31 s the script printed nothing, not even a failed call, though every call in it has a 5 s timeout and prints a line when it fails. A slow `get` of the planner takes at most 10 s with the `--no-daemon` repeat, so that alone doesn't explain it. The re-run passed, and this PR only changes which failures are printed. We don't know the cause yet. The re-review's note puts the gap at 11 s, but the job log's timestamps give 31 s.
- **`ekf_node` segfaulted in two CI runs**, 47558729672 and 47597077250, with exit code -11. Unchanged from 0045.
- **The daemon explanation from 0045 isn't proven.**
- **`validate()` doesn't check the lidar's `rate_hz` or `samples_per_scan`, or the ToF and IMU parameters.** Unity's `LidarScan`, `TofGrid` and `ImuModel` check theirs when they load the profile.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- Find out why `lifecycle_up.sh` for `bt_navigator` went silent. A first step is a line before each call to the planner, so the log shows which call stalls.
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
