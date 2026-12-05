# Status review 0021: The tolerance coupons

- **Date:** 2026-12-05
- **Stage:** [aic3/auto_rover#70](https://github.com/aic3/auto_rover/pull/70), 5 commits (3 of code, tests and docs, 1 removing a stray file, and this review), 12 files, +251 and -4 lines before this review
- **Previous review:** [0020](0020-2026-12-05-unity-bumper-twin.md)

## Accomplished

- **There's a coupon to print.** `cad/coupons/tolerance_coupon.scad` makes a PLA or ASA coupon, 78 × 76 × 7.5 mm in three pieces, with 6 steps each of M3 holes, heat-set insert bores and latch slots, plus a loose tab and hub lug. With `material="TPU"` it makes a 78 × 14 × 4 mm strip with 6 key slots for the lug. Each step is engraved with its offset in hundredths of a millimeter, in bold 3 mm type so the strokes print with a 0.4 mm nozzle. Any other material stops the render with an error.
- **The README says how to read it.** `cad/coupons/README.md` gives the print settings and maps each row to a profile key: `hole_offset`, `insert_bore` and `latch_clearance` under PLA and ASA, and the new `TPU95A.key_clearance`. It covers the edge cases: two steps that both fit (take the smaller) and no step that fits (widen the row and print again).
- **A typo can't pass quietly.** OpenSCAD only warns about an unknown variable and still writes a file with default sizes. The tests render with `--hardwarnings` and fail on any `WARNING` or `ERROR` in stderr, and a new test swaps `hole_offsets` for `hole_offset` to prove it. The documented commands use `--hardwarnings` too.
- **CI renders the coupons.** A new `cad` job installs OpenSCAD 2021.01 from apt and runs the 6 coupon tests in about 12 s. The `python-tests` job still skips them. The steward and pr-review skills now count six jobs.

## Changes since the previous review

- New: `cad/coupons/tolerance_coupon.scad`, `cad/coupons/README.md`, `tools/test_coupons.py`, and the `cad` job in `.github/workflows/checks.yml`.
- `profiles/base.yaml` adds `materials.tolerances.TPU95A.key_clearance`, `null` until measured. The 4 Unity profile JSON files are regenerated.
- Tests on 314085d in CI: all 6 jobs passed (run 47569836225). 158 Python tests passed and 3 skipped, 47 tool tests passed and 5 skipped (the coupon tests, which skip without OpenSCAD), 6 coupon tests passed in the `cad` job, 138 dotnet tests passed, the compile check built with 0 warnings and 0 errors, and the ROS 2 build job ran 165 tests with 2 skipped and 0 failures.
- Review: one review, two re-reviews, 7 findings. The second re-review approved 314085d.
  - F1 (blocking): `openscad -q` hid warnings, so a typo rendered default sizes and passed. Fixed with `--hardwarnings` and a stderr check, plus a test that a typo fails.
  - F2: labels were thinner than one nozzle line. They're bold 3 mm now.
  - F3: the render tests took about 80 s. They render at `$fn=24` and export ASA as CSG, so 6 tests take about 19 s locally.
  - F4: CI skipped the coupon tests. The new `cad` job runs them.
  - F5 and F6: joint names in comments and wording in the measuring table. Fixed.
  - F7: the README's render commands lacked `--hardwarnings`. Added.

## Risks

- Nothing is printed yet, so we don't know whether each row's 6 steps bracket the right value. If a row has no fitting step, the owner shifts its steps and prints again.
- If OpenSCAD can't find Liberation Sans Bold, it falls back to another font without a warning, so the tests can't catch it. The fallback keeps the bold style, and the CI runner has Liberation installed.
- The iteration 0 item stays open. It's done when measured numbers are in the profile.

## Blocked on the owner

Printing and measuring the coupons is phase D of the [iteration 0 runbook](https://claude.ai/artifact/TY7YMeSFed1MyUpkXsD7gt), tracked in [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7). It can start once this merges. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), is still the step that unblocks the first gate run.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 0 | 8 |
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
- [ ] Check that the LD19 driver publishes 450 samples counterclockwise from `angle_min` -pi, as the Unity twin's `LidarScan` does. If it doesn't, change the twin to match and write the layout into the contract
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
