# Status review 0039: Both course readers refuse an obstacle centered outside the bounds

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#90](https://github.com/aic3/auto_rover/pull/90), 1 commit of code and docs before this review, 9 files
- **Previous review:** [0038](0038-2026-12-06-shared-course-cases-and-strict-json.md)

## Accomplished

- **Obstacle centers must be inside the bounds, edges included.** `validate` in `course.py` and `Course.FromJson` in `Course.cs` now check each obstacle's `x` and `y` with the same helpers they use for the start, the goals and the wall ends. Before, both readers accepted a cylinder at `x: 1e300`, and Unity would have placed it at single-precision infinity. We check only the center. An obstacle on the edge can stick out past it, as a wall's thickness can.

## Changes since the previous review

- The shared cases in `ros2_ws/src/twinrover_eval/test/course_cases/` gain 3 bad files: an obstacle at y 5.0001, a box at x -0.0001 and an obstacle at x 1e300. They now hold 35 files: 3 good, 17 bad and 15 syntax. `good_on_the_limits.json` gains a box centered on the (1000, -1000) corner, which pins down that only the center is checked.
- `test_course.py` and `WorldTests.cs` each gain 5 tests: the 3 shared cases and 2 message tests. `APoseOnTheEdgeAndLimitBoundsPass` moves its obstacles inside the bounds it tests.
- Planted mutants: dropping the check from `course.py` fails 5 tests, and dropping the two `Inside` lines from `Course.cs` fails 5 tests.
- The generator keeps every obstacle center at least 0.4 m from an edge, so no committed course changes. Seeds 1 to 200 of each kind (600 courses) all generate and pass `validate`.
- Tests on 1ce82ba in CI (run 47613135434): all 6 jobs passed. 288 Python tests passed and 3 skipped, 72 tool tests passed and 5 skipped, 291 dotnet Core tests and 15 Bridge tests passed, 6 coupon tests passed in the `cad` job, and the compile check built with 0 errors. The ROS 2 build job ran 295 tests with 2 skipped and 0 failures, then passed bringup.
- Review: one review, verdict Approve with suggestions, 1 finding.
  - F1 (nitpick): the cases README still describes `good_on_the_limits.json` as only "poses on the bounds' edges". We'll add the corner box to that line in the next PR.

## Risks

- **Unity itself hasn't run this code.** The checks run under .NET 8 and the compile-check stubs, not the Unity Editor or Mono.
- **The readers can give different messages for one file.** `Course.cs` stops at the first problem and checks the center before the shape, size and radius. `validate` skips the center check when a field is already bad. Both still refuse the file.
- **The shared cases check only which kind of refusal each reader gives**, not the message.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. The owner's list is in the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#61](https://github.com/aic3/auto_rover/issues/61).

## Next

- `validate()` in `profile.py` checks the shape of `mass`, along with the README nit from F1.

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

- Added to Iteration 1 — Rolling chassis: Drive with the `variants/chassis.yaml` profile, which has the lidar off, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Added to Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19; switch from `variants/chassis.yaml` to `twinrover_v1.yaml` so the collision monitor stops on obstacles
- Added to Iteration 2 — Lidar autonomy: Move slam_toolbox back under `lifecycle_manager_navigation` once a Lyrical release has the bond fix (slam_toolbox#921), and drop `lifecycle_up.sh`
- Added to Iteration 2 — Lidar autonomy: Measure Nav2's CPU and memory on the Pi 5; compose the servers into one `component_container_isolated` if that helps
- Removed or reworded in Iteration 1 — Rolling chassis: Profile with `sensors.lidar.enabled: false`, so the collision monitor passes commands through ([ADR 0005](adr/0005-collision-monitor-without-a-lidar.md))
- Removed or reworded in Iteration 2 — Lidar autonomy: Print P09 mast; fit Pi 5 and LD19; set `sensors.lidar.enabled: true` so the collision monitor stops on obstacles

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
