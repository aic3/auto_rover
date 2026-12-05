# Status review 0016: RViz from the description launch, and the first owner run

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#65](https://github.com/aic3/auto_rover/pull/65), 6 commits (4 of code, tests and docs, a merge from `main`, and this review), 11 files, +134 and -5 lines before this review
- **Previous review:** [0015](0015-2026-12-05-unity-drive-twin.md)

## Accomplished

- **First owner run of the iteration 0 steps.** A Claude session on the owner's Windows 11 PC ran runbook phases A and B (#61):
  - **Phase A (#1):** ROS 2 Lyrical in WSL 2 on Ubuntu 26.04.1. `colcon build` passed for all 5 packages, and `colcon test` passed 159 tests with 2 skipped. ROS-TCP-Endpoint `main-ros2` (54c1a64) builds on Lyrical and listens on port 10000.
  - **Phase B (#2):** Unity 6000.3.30f1 compiles `com.twinrover.sim`, with ROS-TCP-Connector v0.7.0 and the `ROS2` define, with 0 errors. Newtonsoft.Json is 13.0.2, which matches the dotnet pin.
  - The run found three gaps. This PR fixes the repo side of them. The runbook's apt line now has `ros-dev-tools`.
- **`rviz:=true` on `description.launch.py` and bringup.** RViz starts in the rover's namespace with the TF remaps and the new `rviz/description.rviz`, which shows the model and TF with `base_link` as the fixed frame. In WSL it subscribed to `/rover_1/robot_description`, `/rover_1/tf` and `/rover_1/tf_static`, and with `profile:=variants/scout.yaml` it ran as `/scout/rviz`. `rviz:=maybe` is rejected.
- **RViz runs on X11 unless you choose otherwise.** On Wayland under WSL 2, RViz crashes with `RenderingAPIException: Invalid parentWindowHandle`. The launch sets `QT_QPA_PLATFORM=xcb` unless you've already set it.
- **A test for the config.** `test/test_rviz_config.py` checks that the RobotModel reads the relative `robot_description` with transient-local durability, that TF is shown, and that the fixed frame is a URDF link. The reviewer broke the config 4 ways, and each one failed a test.
- **The runbook's ROS-TCP-Endpoint clone no longer breaks the pre-commit checks.** `tools/test_tf_remaps.py` scans only the `twinrover_*` packages. `tools/check_prose.py` takes its files from `git ls-files`, so it skips what git ignores. On a clean checkout both methods pick the same 116 files.

## Changes since the previous review

- New: `ros2_ws/src/twinrover_description/rviz/description.rviz` and `test/test_rviz_config.py`. `twinrover_description` now has an exec_depend on `rviz2`. CI already got rviz through slam_toolbox, so its image doesn't grow.
- The TF-remap test now counts 9 node calls.
- The README quick start uses `rviz:=true`. The workspace README explains it and the WSL 2 crash.
- Process: the first push was rebased and force-pushed onto `main` while the PR was open, which the steward skill doesn't allow. Every later update merged `main` in instead.
- Tests on 0eeface in CI (run 47557617285):
  - Python: 158 passed and 3 skipped, plus 46 tool tests.
  - dotnet: 79 tests passed.
  - ROS 2 build job: 35, 3, 88, 27 (2 skipped) and 6 passed.
  - All 5 jobs passed.
- Review: one review and three re-reviews, 5 findings, all resolved. The last re-review approved 0eeface, the merge from `main`.
  - F1: a CHANGELOG conflict with #63. Fixed by the rebase.
  - F2: the RViz config had no test. Added `test_rviz_config.py`.
  - F3: the WSL 2 fix was only in the docs. The launch now defaults to `xcb`.
  - F4: bringup passed `rviz:=` through without declaring it. It's declared now.
  - F5: the endpoint clone failed the prose check and showed up in `git status`. `check_prose.py` now uses `git ls-files`, and `main` had added the `.gitignore` entry in #64.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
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

## Next up

- The owner looks at `ros2 launch twinrover_description description.launch.py rviz:=true` once, to close the last check in phase A (#1).
- Runbook phase C (#60), now that the drive twin from #64 is on `main`. It needs the lidar-twin PR, then a first drive in Unity with the keyboard teleop.
- Runbook phase D (#7), once the coupons PR lands. The owner's PC needs OpenSCAD.

## Risks and open questions

- Nobody has looked at the RViz window yet. Every check was headless, because the PC was locked during the runs.
- RViz on X11 is checked only under WSLg. On a native Ubuntu desktop with Wayland, `xcb` goes through XWayland, which we expect to work but haven't tried.
- `check_prose.py` has no tests of its own. A test with an ignored file in a temporary git repo would protect the new file listing.
- The Unity project in `unity/TwinRoverSim` is still uncommitted on the owner's PC, as the runbook says. It goes in with the `.meta` files at the end of phase C.
