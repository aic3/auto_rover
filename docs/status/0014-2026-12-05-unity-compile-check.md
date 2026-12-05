# Status review 0014: CI compiles the Unity code without Unity

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#63](https://github.com/aic3/auto_rover/pull/63), 5 commits (4 of code, tests and docs, plus this review), 14 files, +430 and -5 lines before this review
- **Previous review:** [0013](0013-2026-12-05-collision-monitor-bringup.md)

## Accomplished

- **A compile check for the Unity scripts.** CI has no Unity, so until now nothing checked that the twins even compile. `Tests/CompileCheck~` builds each Unity asmdef in `Runtime` as its own dotnet project, with the same references.
  - MSBuild's transitive references are off, so a reference an asmdef lacks fails here as it would in Unity. The reviewer proved this with a probe that failed with CS0246, and built with the setting turned back on.
  - UnityEngine is stubbed in about 150 lines. The reviewer checked the stubs against Unity 6000.0's reference source and found one mismatch, `Transform`'s constructor, now fixed.
  - The connector's message classes are built from ROS-TCP-Connector v0.7.0's source with the `ROS2` define. Without the define, `TimeMsg.sec` is a `uint`, and a probe failed with CS0266.
- **The version is pinned in one place.** `tools/fetch_ros_tcp_connector.sh` clones v0.7.0 and fails unless the clone is at commit `c27f00c` with no local changes. CI and `unity/README.md` both call it.
- **A test keeps the projects in step with the asmdefs.** `tools/test_unity_compile_check.py` fails when an engine asmdef has no project, a project's references differ from its asmdef's, or a project is left over. It also fails on an asmdef the check can't vouch for: a nested one, an engine-free one outside `Runtime/Core`, or an `.asmref`.
- **The Unity project setup is documented.** `unity/README.md` says to add the connector at `#v0.7.0` and to set Robotics > ROS Settings > Protocol to ROS2, per build target. The owner runbook and [aic3/auto_rover#2](https://github.com/aic3/auto_rover/issues/2) have the same steps.
- On the stacked Unity code, the check has already caught three bugs that Unity would have hit: a missing asmdef reference in Bridge, a public constructor other assemblies couldn't call (CS0012), and an ambiguous `BoolMsg`. Those fixes land with the PRs they belong to.

## Changes since the previous review

- New: `Tests/CompileCheck~` (the stubs, 3 connector projects, the root project and `Directory.Build.props`), `tools/fetch_ros_tcp_connector.sh` and `tools/test_unity_compile_check.py`.
- The `unity-core` CI job fetches the connector and builds the check. On `main` there's no engine asmdef yet, so it builds the stubs and the connector. The drive twin PR adds the first two projects.
- Tests on 13b9097 in CI: 155 Python tests passed and 3 skipped, 46 tool tests passed, 72 dotnet tests passed, and the compile check built with 0 warnings.
- Review: one review and three re-reviews, 8 findings. The last re-review approved 13b9097.
  - F1: the test missed nested asmdefs, and after the first fix still missed engine-free ones outside `Runtime/Core`. Both now fail the test.
  - F2: the root project built only `TwinRover.Sim.*` projects. It now builds every project.
  - F3: the Unity project's `ROS2` define wasn't documented. It is now.
  - F4: the connector is pinned by commit in one script.
  - F5: the `Transform` stub had a public constructor. It's protected now, as in Unity.
  - F6: the fetch script's errors say how to recover, and it fails on local changes.
  - F7: an `.asmref` could move code past the check. The test now reports any `.asmref`.
  - F8: a nitpick that the `.asmref` message should say where the code goes. We'll change it the next time that test changes.

## Risks

- A wrong stub can hide a real error. The stubs we checked match Unity 6000.0. `TooltipAttribute` and `MissingComponentException` couldn't be fetched to check.
- The check doesn't compile editor code or `#if UNITY_EDITOR` blocks. The package has none yet.
- A pass means the code agrees with the stubs and the connector's source. Only the first run in Unity shows it runs.

## Blocked on the owner

Nothing in this PR needs the owner. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61). Phase B now includes pinning the connector and setting the ROS2 protocol.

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
