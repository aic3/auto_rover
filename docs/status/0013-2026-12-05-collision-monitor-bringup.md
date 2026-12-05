# Status review 0013: the collision monitor comes up with retries

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#62](https://github.com/aic3/auto_rover/pull/62), 4 commits (3 of code, tests and docs, plus this review), 7 files, +84 and -27 lines before this review
- **Previous review:** [0012](0012-2026-12-05-drive-twin-core.md)

## Accomplished

- **The collision monitor no longer gets stuck inactive.** On PR 59's first ros2-build run ([run 47547347257](https://github.com/aic3/auto_rover/actions/runs/47547347257)), `lifecycle_manager_safety` sent `configure` once, and the reply was lost while DDS discovery caught up. The monitor stayed inactive and dropped every command. A Nav2 lifecycle manager doesn't retry a lost reply. `collision_monitor.launch.py` now brings the monitor up with `lifecycle_up.sh` through `self_managed()`, as slam_toolbox already starts. It retries each transition with a 5 s timeout, and it runs again each time the process respawns.
- **The safety chain is unchanged.** The monitor keeps its parameters, its topics and its place between twist_mux and the ESP32. ADR 0005 and contract 2.0 still hold. The contract doesn't cover lifecycle internals.
- **The smoke test kills the monitor once** and checks that it comes back to active. In CI on cd11bab it came back in 8 to 11 s on all 4 profiles.
- **Unit tests for the retry.** A fake `ros2` hangs the first `configure` for 30 s. In one case the state changes and the reply is lost. In the other, the request is lost and nothing changes, so the script must send `configure` again. Both reach active in about 7 to 8 s.

## Changes since the previous review

- `collision_monitor.launch.py` drops `lifecycle_manager_safety` and uses `self_managed()`. The `lifecycle_up.sh` header and the `self_managed()` docstring now name the lost-reply case.
- `smoke_bringup.sh` adds the crash-and-recover check for the collision monitor.
- `test_lifecycle_up.py` adds `test_recovers_from_a_lost_call`, with a `reply` and a `request` case.
- `docs/iterations.md`: the slam_toolbox item says `lifecycle_up.sh` stays for the collision monitor. A new iteration 2 item covers `lifecycle_manager_navigation` if CI shows it losing a reply too.
- Tests on cd11bab in CI: 155 Python tests passed and 3 skipped, 41 tool tests passed, 72 dotnet tests passed, and the ROS 2 smoke test passed on all 4 profiles.
- Review: one review and two re-reviews, 6 findings. The last re-review approved cd11bab.
  - F1: no test covered the retry after a lost reply. Added, and the reviewer checked that it fails without the script's 5 s timeout.
  - F2: the `lifecycle_manager_navigation` follow-up is now on the iteration 2 checklist.
  - F3: the `self_managed()` docstring is reflowed.
  - F4: the PR description said `activate`. The CI log shows `configure`, and the description now says so.
  - F5: no test covered a lost request. The `request` case does, and a script that sends `configure` only once now fails it.
  - F6: a nitpick about a third blank line in `test_lifecycle_up.py`. We'll drop it the next time that file changes.

## Risks

- `lifecycle_manager_navigation` can lose a reply the same way. We haven't seen it in CI yet. The iteration 2 checklist has the fix.
- Without a lifecycle manager, nothing bonds to the collision monitor. If its process hangs without exiting, nothing restarts it. A crash still respawns it, and the smoke test covers that.

## Blocked on the owner

Nothing in this PR needs the owner. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 10 |
| Iteration 2 — Lidar autonomy | 0 | 7 |
| Iteration 3 — Near-field safety | 0 | 4 |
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

- Added to Iteration 2 — Lidar autonomy: Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921). `lifecycle_up.sh` stays for the collision monitor
- Added to Iteration 2 — Lidar autonomy: If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too
- Removed or reworded in Iteration 2 — Lidar autonomy: Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`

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
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Measure the skid-steer's effective track by turning in place, and add it as a proposed `drive.track_multiplier`, like diff_drive_controller's `wheel_separation_multiplier`. We expect odometry from the 0.202 m geometric track to overstate rotation, but haven't measured it.
- [ ] Add a proposed `drive.max_wheel_speed` that scales both wheels by the same factor, so a capped turn keeps its radius
- [ ] Port the stale-command rule and skid-steer math to the firmware. Check the age on `int64_t` nanoseconds and do the wheel math in `float`. Share one table of boundary cases between the dotnet tests and the firmware's native tests.
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921). `lifecycle_up.sh` stays for the collision monitor
- [ ] If CI shows `lifecycle_manager_navigation` losing a transition reply, as `lifecycle_manager_safety` did in run 47547347257, bring the Nav2 servers up with `lifecycle_up.sh` too
- [ ] Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- [ ] MCAP recording with metadata; Foxglove layout
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

#### Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches
- [ ] `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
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
