# Status review 0006: CI speedup and the EKF as a lifecycle node

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#53](https://github.com/aic3/auto_rover/pull/53), 6 commits (5 of code, plus this review), 5 code files, +29 / -7 lines
- **Previous review:** [0005](0005-2026-12-04-use-sim-time.md)

## Accomplished

- **The `ros2-build` job is about a minute and a half faster.** Over the five jobs before this stage it took 261–292 s. The four that passed on this branch took 175–225 s, and the slowest ran at the same time as another job.
- **One `apt-get` call for the dependencies.** `rosdep install` made 15 calls, one per key, at about 1.5 s each. CI now takes the missing packages from `rosdep install --simulate` and installs them in one call, without Recommends, docs or man pages, and with no fsync. `rosdep check` confirms nothing is missing. slam_toolbox depends on rviz, and skipping Recommends cut its batch from 520 packages (639 MB) to 466 (546 MB). The install step went from 103–132 s to 54–83 s, and about 14–34 s of that is the download, which varies from run to run.
- **The smoke test stops launch cleanly.** Bash starts a background job with SIGINT ignored, and launch inherited that. So our SIGINT did nothing, every stop waited 10 s for TERM, and launch never ran its clean shutdown. The script now runs launch from a subshell that restores SIGINT. A launch without Nav2 stops in 1 s instead of 11 s, and one with Nav2 in 6 to 8 s. In `ros:lyrical-ros-base`, a group SIGINT stops launch in under 0.6 s with exit 0 and no processes left.
- **Bringup works with robot_localization 3.11.** It reached Lyrical on 2026-12-05, and its EKF is now a lifecycle node that starts unconfigured (upstream cra-ros-pkg/robot_localization#959). On this branch's first commit, `odometry/filtered` had no publisher and the smoke test failed. Bringup now starts the EKF as a `LifecycleNode` with `autostart=True`, as upstream's own `ekf.launch.py` does. `twinrover_bringup` asks for 3.11 or newer, and the smoke test checks that the EKF is `active`.

## Changes since the previous review

- CI's dependency step resolves and installs packages itself, then runs `rosdep check`. The rest of the job is the same.
- `smoke_bringup.sh` runs launch from a subshell with `trap - INT`, and checks `ekf_filter_node|active` on every profile, so each run has one more check (12 without Nav2, 20 with it, 26 with Nav2 and sim time).
- `bringup.launch.py` starts the EKF as a `LifecycleNode`. It has no bond, so it can't join a lifecycle manager, and launch steps it to active once.
- Tests on 293dd3d: `colcon test` ran 148 tests with 0 failures and 2 skipped. The smoke test passed on all four profiles, and slam_toolbox came back 9 s and 12 s after the kill. Python tests: 142 passed and 3 skipped, plus 29 tool tests.
- Review: one review and two re-reviews, 5 findings.
  - F1: the first batched install passed every rosdep key to apt, so apt upgraded 13 ROS packages the image already had, such as `launch_ros` 0.29.9 to 0.29.10, past their own dependencies. CI doesn't source `/opt/ros` before that step, so `--ignore-src` didn't skip them. Fixed in d33c31f with `--simulate`. The install now upgrades 2 packages, neither from ROS.
  - F2: the CHANGELOG said every launch stops in 1 s. Fixed: 1 s without Nav2, 6 to 8 s with it.
  - F3: the PR's "before" numbers named the wrong job. The description now gives ranges over five jobs.
  - F4: a bash subshell replaces the Python wrapper that restored SIGINT.
  - F5: the head run (225 s) fell outside the time range we first gave. The ranges now cover all four runs.
- The PR is about 30 added lines, well inside our 400-line guide.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 9 |
| Iteration 1 — Rolling chassis | 0 | 6 |
| Iteration 2 — Lidar autonomy | 0 | 6 |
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
- [ ] Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- [ ] System identification: wheel step response, IMU bias, encoder counts; update profile and twins
- [ ] Log motor-pod temperature on a 20-minute run

#### Iteration 2 — Lidar autonomy

- [ ] Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- [ ] Lidar driver config, slam_toolbox, Nav2 (indoor overlay)
- [ ] Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`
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

1. **The Unity package skeleton and `IRosBridge`**, then the URDF import. This needs Unity 6 on the owner's machine to open and test it, until we have a headless Unity CI job.
2. **A decision on TF frames for a fleet**, likely an ADR, before the Unity twins hard-code frame names.
3. **Measure and compose Nav2 on the Pi 5**, from the iteration-2 checklist, once a Pi 5 is set up.

## Risks and open questions

- **Upstream releases can break CI overnight.** robot_localization 3.11 did, between two runs a day apart. CI installs whatever the current Lyrical sync has, while the base image is from 2026-09-15 and now 216 packages behind. We could pin to a ROS snapshot, or build a dated image, if this keeps happening. For now a break shows up within a day, and the smoke test points at the node.
- **The Nav2 runs still take 6 to 8 s to stop.** We think `controller_server` blocks while its costmap waits on TF, which the smoke test doesn't have, until launch sends TERM after 5 s. We haven't confirmed that.
- **No apt cache.** The download is 14–34 s of the install. A cache of the 546 MB would save at most that, and it would need to be kept fresh.
- **Carried over from 0005:** nothing has driven on sim time yet, the gate runner times goals on the wall clock, TF frames have no per-rover prefix, the Twist vs TwistStamped decision before contract 2.0, RPP's dynamic window starting from its own last command, and the slam_toolbox workaround until a Lyrical release has slam_toolbox#921.
