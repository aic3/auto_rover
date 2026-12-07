# Status review 0062: the headless Unity smoke test runs in CI

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#114](https://github.com/aic3/auto_rover/pull/114), 9 commits besides this review, 13 files, +330 / -4 lines
- **Previous review:** [0061](0061-2026-12-06-unity-project.md)

## Accomplished

- **A headless Unity smoke test runs in CI** (issue [#112](https://github.com/aic3/auto_rover/issues/112), item 6). The new `unity` workflow opens `unity/TwinRoverSim` in the batch-mode editor, Unity 6000.3.30f1 in GameCI's `unityci/editor` image, and runs two Play mode tests in `Assets/Tests/PlayMode/SceneSmokeTests.cs`. They load `Course` and `Chassis` without ROS, let physics run for 3 s, and check:
  - the profile loaded and `RoverRig` added `DriveTwin` and `EncoderTwin`
  - `WorldBuilder` loaded `clutter_s1` and built one solid per block (Course only)
  - the rover is upright, with its up axis above 0.95, and stayed within 5 cm of where it was put
  - no error was logged, which the Unity Test Framework checks on its own
- **Verified.** Both tests passed on the owner's PC (2 of 2, exit code 0, about 2 min) and in CI. The `unity` run on 67849f0, [47727029249](https://github.com/aic3/auto_rover/actions/runs/47727029249), took a license seat, passed both tests in about 1 min 40 s, and returned the seat.
- **The license is a Personal seat.** The job takes one with Unity's licensing client using the `UNITY_EMAIL` and `UNITY_PASSWORD` repo secrets, returns it at the end even when the run fails, and runs one at a time (`concurrency: unity-license`). Without the secrets it fails in this repo and skips with a warning in a fork.
- **Both scenes are listed in `EditorBuildSettings`** (#112, item 7), and the project depends on the Unity Test Framework 1.6.0. `packages-lock.json` has the two entries Unity wrote for it on the owner's PC.

## Changes since the previous review

- New: `.github/workflows/unity.yml`, `unity/TwinRoverSim/Assets/Tests/PlayMode/` (the test and its asmdef, with `.meta` files), and `com.unity.test-framework` in `Packages/manifest.json`.
- Changed: `ProjectSettings/EditorBuildSettings.asset`, `unity/README.md`, `docs/iterations.md` and `CHANGELOG.md`.
- What we learned about licensing, now in the workflow's header and `unity/README.md`:
  - The owner's PC has an entitlement license (`UnityEntitlementLicense.xml`), not a `Unity_lic.ulf`, so GameCI's `.ulf` recipe didn't apply directly.
  - A Personal `.ulf` from another machine failed in CI. Unity 6 found no `com.unity.editor.headless` entitlement in it and exited with 198.
  - Signing in with the email and password works, but only without MFA on the account.
- Tests on 67849f0, the last reviewed commit, in CI ([run 47727029248](https://github.com/aic3/auto_rover/actions/runs/47727029248)): all 6 `checks` jobs passed. 436 Python tests passed and 3 skipped. The tool tests passed 102 and skipped 19. The ROS 2 job's colcon tests ran 439 with 0 failures and 2 skipped. The `unity` job passed 2 of 2.
- Review: one review and one re-review, 5 findings, all fixed in 67849f0.
  - F1 (issue, non-blocking): `docs/iterations.md` said the test waited on a license. It now says the test is done and a Nav2 route in CI is still open.
  - F2 (suggestion): a missing secret passed as a skipped test. The job now fails in this repo without the secrets.
  - F3 (nitpick): three comments didn't match the workflow. Fixed.
  - F4 (question): the uploaded `editor.log` could name the Unity account in a public repo. The artifact is now only `playmode.xml`, 1,297 bytes against 43,892 before.
  - F5 (suggestion): the `.ulf` fallback had already failed. Removed, with `UNITY_LICENSE`.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 7 | 5 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Unity builds the seeded worlds from the course files
- First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- Nav2 + slam_toolbox + EKF running against the sim
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

### Roadmap changes since the previous review

- Added to Iteration 0 — Sim first: CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity
- Removed or reworded in Iteration 0 — Sim first: CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (the project exists now, and the test waits on a Unity license as a repo secret, issue #112)

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [x] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [x] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [x] Import the URDF generated from `twinrover_v1.yaml`
- [x] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [x] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [ ] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [ ] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [ ] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (done: the `unity` workflow loads both scenes without ROS, issue #112). Still open: driving a short Nav2 route in CI, which needs ROS beside Unity

#### Iteration 1 — Rolling chassis

- [ ] CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA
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

- [ ] Enclosure for the MK3; ASA and TPU tolerance coupons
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

1. Fix the flip in `DriveTwin` (#112, item 1): lower `ForceLimit` from 4 N·m toward a gearmotor's stall torque, about 0.3 to 0.5 N·m per wheel. The smoke test can then gain a step that drives into an obstacle and checks the rover stays upright.
2. Retest the bumper step after that (#112, item 2), and pin URDF Importer in `manifest.json` (item 5).
3. Run Nav2, slam_toolbox and the EKF against the sim, then the first gate run.

## Risks and open questions

- The smoke test doesn't send any commands, so it doesn't catch the flip, the creep or the odometry error in #112. It only shows the scenes load and the rover settles.
- The job depends on the owner's Unity account having no MFA. If MFA comes back on, or the password changes, the job fails with "Unity didn't give this run a license seat". A Unity account used only for CI would remove that tie.
- Five artifacts from runs before 67849f0 hold the full `editor.log` until they expire. If the log names the Unity account, the owner can delete them on the Actions page.
- A seat that isn't returned, for example if a runner dies, stays taken until Unity frees it. The job warns when returning it fails.
- `UNITY_LICENSE` is no longer read and can be deleted from the repo secrets.
