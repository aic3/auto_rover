# Status review 0003: twinrover_navigation and the collision monitor

- **Date:** 2026-12-04
- **Stage:** [aic3/auto_rover#50](https://github.com/aic3/auto_rover/pull/50), 4 commits (3 of code, plus this review), 21 code files, +368 / -39 lines
- **Previous review:** [0002](0002-2026-12-04-bringup-config-namespace.md)

## Accomplished

- **Commands reach the drive.** Until now nothing turned `cmd_vel_mux` into `cmd_vel`, so no command source could move the rover. The new `twinrover_navigation` package starts the Nav2 collision monitor, and bringup includes it, so teleop, voice, Nav2 and the policy all pass through it. In CI it reaches `active` and publishes `cmd_vel` as `geometry_msgs/msg/Twist` for `twinrover_v1`, `twinrover_v1_outdoor` and `variants/scout`.
- **One approach zone, sized from the profile.** It slows the rover so its footprint (0.240 × 0.238 m for `twinrover_v1`) stays 1 s from contact. A missing scan, or one older than 1.0 s, makes it publish a stop. We dropped a static stop zone in review, because it would also block reversing away from a wall.
- **A rover with no lidar.** A profile with no enabled `lidar_2d` gets its scan source turned off, and the launch logs a warning. Commands then pass through, and the ESP32 watchdog and the RC e-stop are the only safety. [ADR 0005](../adr/0005-collision-monitor-without-a-lidar.md) proposes this for the iteration-1 chassis. No profile disables the lidar today, so nothing changes at runtime yet.
- **Recovery.** The collision monitor has a lifecycle manager of its own (`lifecycle_manager_safety`), so a Nav2 crash won't reset it. It respawns 2 s after a crash, and the manager activates it again.
- **Shared launch helpers.** `launch_profile()` and `config_layers()` in `twinrover_description.profile` replace copies in bringup and `description.launch.py`. `profile:=` now takes a name such as `variants/scout.yaml` in all three launch files. Config layers go to launch_ros in order (base, then environment overlay, then the profile's values), the same way for every node.

## Changes since the previous review

- New package `twinrover_navigation`: one module (`params.py`), one launch file, one config file and 8 tests. `twinrover_description` gained 2 helpers and 2 tests.
- Tests on b2a2f2a: `python-tests` ran 118 passed and 1 skipped, plus 26 tool tests. `colcon test` ran 121 tests with 0 failures. The bringup smoke test runs 11 checks per profile, up from 7: `cmd_vel` has a publisher and is `Twist`, `cmd_vel_mux` has a subscriber, and the collision monitor is `active`.
- New proposed decision: [ADR 0005](../adr/0005-collision-monitor-without-a-lidar.md). `docs/iterations.md` now says when to turn the lidar off (iteration 1) and back on (iteration 2). The iteration-3 item now reads "ToF as a second collision monitor source", since the monitor itself landed in iteration 0.
- CI failed once, on 4e85e53: a test asserted on a Python log record, and colcon's pytest run loads the `launch_testing` plugin, which stops new loggers from propagating. b2a2f2a moved the warning into a launch `LogInfo`, which also reaches `launch.log`.
- Review: one review and one re-review, 10 findings.
  - F1–F7 were fixed in 4e85e53: the no-lidar path, dropping the stop zone, dropping two topics that weren't in the contract, the `active` smoke check, `description.launch.py` on `launch_profile()`, respawn, and launch_ros layering instead of a temp file.
  - F8, the CI failure above, was fixed in b2a2f2a.
  - F9 and F10 are suggestions, carried to the next PR:
    - F9: add a no-lidar variant so CI runs the pass-through path.
    - F10: make the iteration-1 item wait until ADR 0005 is accepted.
  - The re-review corrected one claim from the first review: launch_ros still writes a temp file for a parameter dict, so the change gives one layering mechanism but doesn't remove temp files.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 9 |
| Iteration 1 — Rolling chassis | 0 | 6 |
| Iteration 2 — Lidar autonomy | 0 | 4 |
| Iteration 3 — Near-field safety | 0 | 4 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 4 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- Import the URDF generated from `twinrover_v1.yaml`
- Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print tolerance coupons in PLA and TPU; record offsets in the profile
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

### Roadmap changes since the previous review

- Added to Iteration 1 — Rolling chassis: Profile with `sensors.lidar.enabled: false`, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Added to Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19; set `sensors.lidar.enabled: true` so the collision monitor stops on obstacles
- Added to Iteration 3 — Near-field safety: `TofGrid` publishing from firmware; ToF as a second collision monitor source; twist_mux live
- Removed or reworded in Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19
- Removed or reworded in Iteration 3 — Near-field safety: `TofGrid` publishing from firmware; collision monitor; twist_mux live

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [ ] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [ ] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [ ] Import the URDF generated from `twinrover_v1.yaml`
- [ ] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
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
- [ ] Profile with `sensors.lidar.enabled: false`, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; set `sensors.lidar.enabled: true` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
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

1. **slam_toolbox and Nav2 configs and `navigation.launch.py`**, in `twinrover_navigation`. Velocity limits will come from the profile, and an environment overlay can only lower them. The same PR carries F9 (a `variants/chassis.yaml` with the lidar off, smoke-tested in CI) and F10. Nav2 also defaults to `TwistStamped`, so every node that touches `cmd_vel` sets `enable_stamped_cmd_vel: false`.
2. **Unity project skeleton** with `IRosBridge`, then the sim bridge and the first gate run.

## Risks and open questions

- **ADR 0005 needs the owner's decision.** It relaxes the safety chain on a rover with no lidar. Until it's accepted, nobody should turn the lidar off in a profile. If the owner prefers that a lidar-less rover can't be driven through ROS at all, we revert the pass-through and iteration 1 drives over RC only.
- **Sim time.** No node sets `use_sim_time`. The collision monitor is the first node that stops on a stale stamp. If the Unity bridge stamps scans with sim time, every scan will look stale and the sim rover won't move. We'll decide this with the lidar twin.
- **Zone behavior is unmeasured.** CI shows the monitor configures, activates and wires up. Whether the approach zone slows the rover where it should needs the sim, and the 1 s and 1.0 s values are untuned.
- **TF is global.** Unchanged since 0002: frames have no rover prefix, so two rovers on one ROS domain would clash. That needs a decision before iteration 6.
