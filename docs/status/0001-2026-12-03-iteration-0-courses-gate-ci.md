# Status review 0001: Iteration 0 courses, gate runner and ROS 2 CI

- **Date:** 2026-12-03
- **Stage:** [aic3/auto_rover#48](https://github.com/aic3/auto_rover/pull/48), 18 commits, 39 files, +3,535 / -6 lines (975 of them are the six generated course files)
- **Previous review:** none. This is the first review, so it compares against `main` at 4074647, right after [aic3/auto_rover#47](https://github.com/aic3/auto_rover/pull/47) dropped GNSS from v1 and added the writing style.

## Accomplished

- **Seeded courses.** The new `twinrover_eval` package generates clutter, rooms and slalom courses from a kind and a seed, byte for byte the same each time. Each course is checked for clearance against the rover's footprint: 0.240 × 0.238 m, a 0.169 m radius, plus a 0.05 m margin. The six iteration-0 courses are committed, and CI fails if they drift from the generator.
- **Gate runner and scoring.** A ROS 2 node sends each course goal to Nav2's `navigate_to_pose`, counts bumper presses as collisions, and measures the stop error against `ground_truth/pose`. A scorer applies the gate's pass limits: 0.25 m tolerance, 0 collisions, 120 s per goal. The logic that needs no ROS is unit-tested. The runner itself hasn't driven a rover yet, because that needs the Unity sim.
- **Profile helpers.** `footprint()` gives the rover's size from its profile. `profiles_dir()`, `find_profile()`, `--list` and `--get` are now the one way the tools, CI and the smoke test find profiles.
- **CI.** Four jobs run on every push: `prose`, `profiles-and-urdf`, `python-tests` and `ros2-build`. `ros2-build` builds the workspace with colcon in a ROS 2 Lyrical container, runs `colcon test` (110 tests, 0 failures on 1544ca6, the last commit that changed code or tests), and launches bringup for every buildable profile. Then it checks that the four core topics have publishers.
- **Process.** `pr-review` and `steward` skills take every PR from opened to merged, and `status-review` writes this file. `tools/roadmap_status.py` builds the roadmap section below.

## Changes since the previous review

- New package `twinrover_eval`, with 4 modules (one of them a ROS node), 3 console scripts and 81 tests. `twinrover_description` gained profile helpers and its first 28 tests.
- CI grew from 2 jobs to 4. It runs on a push to any branch, and same-repo pull requests skip the duplicate `pull_request` run.
- Process: Claude reviews every PR in a fresh agent, fixes what the review finds, and merges once CI is green. This is the owner's choice from 2026-12-03, recorded in `CLAUDE.md`. Each stage now ends with a status review.
- Seven review rounds found 28 findings:
  - Fixed and confirmed by a re-review: F1 to F3, F6 to F8, F10 to F20 and F22 to F27. They include a namespace hard-coded in the gate runner, runner logic with no tests, three copies of gate-file loading, CI running twice per commit, a smoke test that couldn't catch a missing publisher, a roadmap item ticked too early, and a merge check that let a bad reviewed commit through (F22, the only blocking one).
  - Partly fixed and accepted: F9. The tools share one profile lookup, and the launch files keep the ament index lookup, which is right at launch time.
  - Fixed after the last review: F28 (the steward's pre-merge commands now stop at the first failure) in 7cd63f9, and F21 (three wrong facts in this file) in this commit.
  - Open by design: F4 asks the owner to confirm the merge rule in their own words. F5 defines the frame and QoS of `ground_truth/pose` in the contract, which we'll do with the sim bridge.
- Three CI runs failed, and each was fixed at the root:
  - On 8a2f462, `colcon test` ran no `twinrover_eval` tests and exited with code 5. Declaring pytest as a test extra fixed it in 0fdb11b.
  - On 0fdb11b, the bringup smoke test hung while stopping launch, and the run was canceled after about 10 minutes. 13a80ab stops launch by process group with a bounded escalation, and caps the step at 10 minutes.
  - On 336428d, the new publisher check returned 141 under `pipefail` because `grep -q` closed the pipe early. Fixed in b0db580 and reproduced locally first.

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

- Added to Iteration 0 — Sim first (done): Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- Added to Iteration 0 — Sim first: Unity builds the seeded worlds from the course files
- Added to Iteration 0 — Sim first (done): Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- Added to Iteration 0 — Sim first: First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Added to Iteration 0 — Sim first: CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)
- Removed or reworded in Iteration 0 — Sim first: CI: profile check, URDF render (done), headless Unity smoke test (when the project exists)
- Removed or reworded in Iteration 0 — Sim first: Seeded world generator with a set of test courses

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

1. **`twinrover_navigation`.** Nav2, slam_toolbox and the collision monitor, configured from the profile's footprint, with indoor and outdoor overlays. It can be built and launch-tested in CI without the sim.
2. **The Unity project skeleton** with the `com.twinrover.sim` package, `IRosBridge` and the URDF import. This happens on the owner's PC, since this session has no Unity.
3. **The sim bridge and the world loader**, which build each course file in Unity and publish `ground_truth/pose`. This is where F5 gets settled in the contract. Then the first gate run.

## Risks and open questions

- Nothing has run against Nav2, Unity or hardware yet. The gate runner's timeout and cancel path will first run on the first real gate run.
- The owner hasn't confirmed the merge rule on the PR in their own words (F4).
- The frame and QoS of `ground_truth/pose` aren't in the contract yet (F5).
- This PR added about 2,560 lines not counting the generated courses, about 6.4 times the 400 lines we aim for. Next stages should split into smaller PRs.
- Clearance checks cost about 75 ms per grid indoors. A large outdoor course in iteration 7 may need numpy.
