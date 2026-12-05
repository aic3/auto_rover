# Status review 0010: the gate runner times goals on the ROS clock

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#57](https://github.com/aic3/auto_rover/pull/57), 4 commits (3 of code and docs, plus this review), 5 files, +149 / -9 lines before this review
- **Previous review:** [0009](0009-2026-12-05-twiststamped.md)

## Accomplished

- **Goal limits are in sim time.** The gate runner used to time each goal with the wall clock. A sim that runs at half speed would fail a 120 s limit after 60 s of sim time. Each goal's time and limit now come from the node's ROS clock, so with `use_sim_time:=true` they're in sim time.
- **The runner waits for the clock to start.** Under sim time a new node reads 0 until its first `/clock` message, and each course runs in a new process. Without the wait, goal 0 started its timer at 0 and then saw the sim's whole age at once, so it timed out on the spot whenever the sim had run for 120 s or more. `wait_for_clock` spins for up to 30 s of wall time. If no `/clock` arrives, every goal is logged as `clock_stalled`.
- **Two new ways a goal can end:**
  - `clock_stalled`: the ROS clock hasn't moved for 30 s of wall time, because the sim paused or crashed.
  - `clock_reset`: the clock went backward, because the sim was reset. That goal logs the time before the reset, and the rest of the course is logged as `clock_reset` too.
  - Both fail the gate through the existing rule that every goal must succeed. A test covers each.
- **The timing logic is testable without ROS.** `GoalTimer` and `wait_for_clock` take the clock readings as arguments, so 6 pure tests cover them.

## Changes since the previous review

- `gate_runner.py`: `GoalTimer`, `wait_for_clock`, the `clock_stalled` and `clock_reset` statuses, and a goal loop that spins at most 0.1 s between clock checks. The send, cancel and settle waits stay on wall time, since they check whether Nav2 answers.
- `gate.py` lists the new statuses. The eval README and the CHANGELOG are updated.
- Tests on c77a8d9: 149 Python tests passed and 3 skipped, and 41 tool tests passed.
- Review: one review and two re-reviews, 6 findings, all fixed.
  - F1 (blocking): goal 0 started timing at ROS time 0. The reviewer reproduced it in Docker with a stand-in action server and a `/clock` at 500 s, and goal 0 timed out after one loop.
  - F2: a backward clock jump looked like a stall and logged a negative time.
  - F4 and F5: after a reset, the goal still logged a negative time, and later goals ran against a reset sim.
  - F3 and F6: comment and docstring fixes.
- **Measured in Docker** (`ros:lyrical-ros-base`, no Nav2): on the wall clock `wait_for_clock` returned at once. With `/clock` starting 2 s late at 500 s, it waited 2.1 s. With no `/clock`, it gave up at its limit. A paused clock ended the goal as `clock_stalled`, and the cancel was accepted.

## Next

The Unity work is ready on local branches and goes up as the next three PRs: the engine-free core and `IRosBridge`, the drive twin, and the lidar twin. Each is checked with dotnet in CI, and the Unity-side code comes with a checklist for its first run in the editor.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 7 |
| Iteration 2 — Lidar autonomy | 0 | 6 |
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
