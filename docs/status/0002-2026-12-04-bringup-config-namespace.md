# Status review 0002: Bringup config loads under a namespace

- **Date:** 2026-12-04
- **Stage:** [aic3/auto_rover#49](https://github.com/aic3/auto_rover/pull/49), 3 commits (2 of code, plus this review), 6 code files, +73 / -16 lines
- **Previous review:** [0001](0001-2026-12-03-iteration-0-courses-gate-ci.md)

## Accomplished

- **Found and fixed config that never loaded.** I found this while starting `twinrover_navigation`. rclcpp reads a bare `ekf_filter_node:` key as `/ekf_filter_node`. Our nodes run as `/rover_1/ekf_filter_node` and `/rover_1/twist_mux`, so since iteration 0 began, the EKF has run on its defaults (no wheel odometry, no IMU), and twist_mux has had no inputs and no e-stop lock. Both files now use `/**/<node>:` keys. The reviewer checked the matching rule in rclcpp's `parameter_map.cpp` and launch_ros, not just the PR text.
- **twist_mux follows contract v1.0.** twist_mux defaults to `TwistStamped`, and the contract says `cmd_vel_mux` is `geometry_msgs/Twist`. `use_stamped: false` fixes that.
- **A smoke test that would have caught it.** The bringup smoke test now makes 7 checks per profile: publishers on `robot_description`, `joint_states` and `odometry/filtered`; subscribers on `wheel/odom`, `cmd_vel/nav` and `e_stop`, which exist only if the config loaded; and `cmd_vel_mux` typed exactly `geometry_msgs/msg/Twist`. A failure prints one line per failed check. On 325d30a it passed for `twinrover_v1`, `twinrover_v1_outdoor` and `variants/scout`.
- **A repo test for the rule.** `tools/test_ros_config_keys.py` fails on any node key without `/**` and any node without `ros__parameters`. It fails on `main`'s two files and passes here.

## Changes since the previous review

- Bringup config: both files now load. Behavior changes for anyone running bringup: twist_mux now muxes the four command inputs and honors the e-stop lock, and the EKF now fuses wheel odometry and IMU in 2D mode.
- CONTRIBUTING.md has two new rules: start every node key with `/**/`, and set `use_stamped: false` (twist_mux) and `enable_stamped_cmd_vel: false` (Nav2) so velocity commands stay `Twist`.
- Tool tests went from 22 to 25. Package tests are unchanged: 110 colcon tests, 0 failures on 325d30a.
- Review: one review and one re-review, 5 findings (3 suggestions, 2 nitpicks), all fixed in 325d30a:
  - F1: Nav2 also defaults to `TwistStamped`. CONTRIBUTING.md now says so. Moving the contract to `TwistStamped` would be a 2.0 decision with an ADR.
  - F2: the smoke test now also checks the `e_stop` lock.
  - F3 and F4: the script's header comment is current, and failures print readable lines.
  - F5: the key test also checks for `ros__parameters`.
- CI: 4 of 4 jobs green on 52cf107 and 325d30a. No CI failures this stage.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 9 |
| Iteration 1 — Rolling chassis | 0 | 5 |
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

- No checklist items changed.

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
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] MCAP recording with metadata; Foxglove layout
- [ ] Unity Shadow mode; compare real and twin scans of the same pose

#### Iteration 3 — Near-field safety

- [ ] Print P12 bezels and P11 bumper; fit ToF imagers and microswitches
- [ ] `TofGrid` publishing from firmware; collision monitor; twist_mux live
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

1. **Collision monitor in `twinrover_navigation`.** It's ready in a local branch: 17 files, +324 lines. Bringup includes it, so `cmd_vel_mux` finally reaches `cmd_vel`. Its stop and approach zones come from the profile's footprint (0.240 × 0.238 m, with a 0.03 m stop margin). It needs a CI run, because Nav2 can't be installed in this session (packages.ros.org is blocked).
2. **slam_toolbox and Nav2 configs and `navigation.launch.py`**, as the next PR, with velocity limits from the profile and an outdoor overlay that can only lower them. This moves "Nav2 + slam_toolbox + EKF running against the sim" ([#6](https://github.com/aic3/auto_rover/issues/6)) forward, but that item stays open until the sim exists.
3. **Unity project skeleton** with `IRosBridge`, then the sim bridge and the first gate run.

## Risks and open questions

- **Earlier results ran without this config.** Nothing has driven a rover yet, so no measured result depended on the broken config. The smoke test from [#48](https://github.com/aic3/auto_rover/pull/48) passed only because it checked publishers, not behavior. We still have no check that the EKF output is *right*, only that it's wired. That needs the sim.
- **TF is global.** `robot_state_publisher` and the EKF publish on `/tf` with unprefixed frame names, so two rovers on one ROS domain would clash. That's fine until the second rover (iteration 6), and contract v1.0 doesn't say how frames are namespaced. We should decide before iteration 6.
- **`TwistStamped`.** twist_mux, Nav2 and ros2_control all default to it now. Staying on `Twist` means setting a flag on every node. Whether contract 2.0 should switch is an owner decision, and it would need firmware and Unity changes too.
