# Status review 0050: run the EKF under gdb in CI

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#101](https://github.com/aic3/auto_rover/pull/101), 3 commits of code and docs before this review, 6 files
- **Previous review:** [0049](0049-2026-12-06-respawn-the-ekf.md)

## Accomplished

- **In CI, the EKF runs under gdb, so its next segfault prints a backtrace.** `bringup.launch.py` puts the `TWINROVER_EKF_PREFIX` environment variable in front of `ekf_node` when it's set, and then sends the EKF's stdout to the screen as well as the log. The ROS 2 job installs gdb 17.1 and sets the prefix to `gdb -batch` with `run`, then `bt` for the crashing thread, then `thread apply all bt`. PR 100's run showed that the kernel pipes core files to `systemd-coredump` on the runner, outside the job's container, so a core file wasn't an option. On the rover nothing changes, since the variable isn't set.
- **The smoke test shows a crash as a warning.** The new `crash_report` in `smoke_lib.sh` prints gdb's whole report for a SIGSEGV, SIGABRT, SIGBUS, SIGFPE or SIGILL, with a `::warning::` line for the run's summary page. It prints only the crashed process's lines, and stops where the respawned EKF starts. The EKF respawns, so the smoke test still passes, and only the warning shows the crash.
- **The smoke test fails if gdb's output stops reaching its log.** gdb's first line is `gdb is running ekf_node`, and the new `gdb_check` counts that whole line once the prefix is set. In CI on 4d711a0 it counted 2 starts for every profile, before and after the kill.
- **gdb passes launch's SIGINT on**, so the EKF still shuts down cleanly. A SIGTERM or SIGKILL sent to gdb ends the EKF with it, and the comment in `checks.yml` says so.

## Changes since the previous review

- `tools/test_smoke_lib.py` goes from 24 to 35 tests. They cover a crash report from a SIGSEGV and a SIGABRT, a report longer than 60 lines with another node's lines in between, the stop at a respawn, no report for the smoke test's own KILL or a passed-on SIGINT, and `gdb_check` with and without gdb's line, including launch's "process has died" line on its own. Planted bugs each fail at least one test: matching any signal, a 60-line cap, no tag filter, no stop at the respawn, a bare-phrase `gdb_check`, and a `gdb_check` that always or never passes.
- Tests on 4d711a0 in CI (run 47645207001): all 6 jobs passed. 375 Python tests passed and 3 skipped, 86 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 382 tests with 2 skipped and 0 failures, then passed bringup in 248 s. The EKF and the collision monitor came back 12 s after the kill on twinrover_v1, 11 s on twinrover_v1_outdoor, 12 s on chassis and 26 s on scout. No crash warning appeared.
- Review: one review and two re-reviews, 9 findings.
  - F1 (issue, blocking): the EKF's default `output="log"` kept gdb's stdout out of the smoke test's log. Fixed in cf6a76f.
  - F2 (issue, blocking): `grep -A 60` cut the report before the crashing thread. Fixed in cf6a76f.
  - F3 (issue, non-blocking): the comment said gdb passes SIGTERM on. Fixed in cf6a76f.
  - F4 (issue, non-blocking): the PR 100 CHANGELOG entry still described the core file lines. Fixed in cf6a76f.
  - F5 (nitpick): gdb printed a confirmation prompt on every start. Fixed in cf6a76f.
  - F6 (issue, non-blocking): `gdb_check` matched launch's "process has died" line, so it couldn't fail after the kill. Fixed in 4d711a0.
  - F7 (nitpick): `crash_report` ran on into the respawned EKF's log. Fixed in 4d711a0.
  - F8 (nitpick): "It pipes cores" read as gdb. Fixed in 4d711a0.
  - F9 (nitpick): "It stops at" in the CHANGELOG has no clear subject. Carried into the next PR.

## Risks

- **The bringup step took 210 s, 225 s and then 248 s on this PR's three commits.** Main takes 181 to 221 s, and PR 100's last run took 234 s. Three runs can't separate gdb's start-up cost from runner noise. If later runs stay above 230 s, we'll time one profile with `TWINROVER_EKF_PREFIX` unset to measure gdb's share. The step's timeout is 10 minutes.
- **No crash has been caught yet.** `crash_report` is tested only on gdb output we wrote by hand and on local gdb runs, not on a real EKF crash in CI.
- **The `bt_navigator` hang fix from PR 98 isn't proven by repeat CI runs yet.** The smoke test passed on all 4 profiles on all three of this PR's commits.
- **`validate()` doesn't check the ToF and IMU parameters yet.**

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- `validate()` checks the ToF and IMU parameters as `TofGrid` and `ImuModel` do. Carry F9's CHANGELOG wording.
- Watch the bringup step time, and read the warning if the EKF crashes again.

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
