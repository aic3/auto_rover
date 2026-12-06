# Status review 0060: the P05 hub and P06 tire are drawn in OpenSCAD

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#110](https://github.com/aic3/auto_rover/pull/110), 2 commits besides this review, 11 files, +428 / -4 lines. The branch also has one clean merge from `main`.
- **Previous review:** [0059](0059-2026-12-06-twin-drive-fixed.md)

## Accomplished

- **P05 hub rA and its side ring, in PLA.** `cad/parts/P05_hub/src/P05_hub.scad` draws a hub that is Ø 89.7 × 33 mm, with a D-bore for a placeholder 4 mm gearmotor shaft, a heat-set insert for an M3 × 8 set screw, and three ring screw bosses at 90°, 210° and 330°.
- **P06 tire rA, in PLA.** `cad/parts/P06_tire/src/P06_tire.scad` draws a Ø 100 × 36 mm tire with lugs and two O-ring grooves at z = 16 to 20 mm and 25 to 29 mm. The grooves are the fallback if PLA slips, and a 4 mm cord stands 1 mm proud of the tread.
- **Joint D lives in one file.** Both parts include `cad/joints/joint_D.scad`, which holds the index keys, the Ø 6 mm set screw access hole and the ring screw angles. `cad/lib/fits.scad` reads the profile's fits and falls back to placeholders until the PLA coupon is measured.
- **The `cad` CI job renders every part and tests joint D as assembled.** `tools/test_parts.py` fails on an OpenSCAD warning or a part that doesn't fit the MK3's 250 × 210 × 210 mm. Six joint D probes check that the hub, ring and tire don't overlap, that the set screw insert has plastic around it, that the access hole is clear, and that a flipped tire won't take the ring. The job went from 41 s to 106 s. On 6b3edec it ran 22 tests, all passed.
- Nothing is printed or weighed yet.

## Changes since the previous review

- New: `cad/joints/joint_D.scad`, `cad/lib/fits.scad`, the P05 and P06 part folders with READMEs, and `tools/test_parts.py`. `docs/parts.md` joint D gains the index key, the access hole and the hardware. `.github/workflows/checks.yml` installs OpenSCAD in the `cad` job.
- Tests on 6b3edec, the last reviewed commit, in CI ([run 47703550680](https://github.com/aic3/auto_rover/actions/runs/47703550680)): all 6 jobs passed. 436 Python tests passed and 3 skipped, 96 tool tests passed and 19 skipped (the OpenSCAD tests skip in that job and run in `cad`), and the ROS 2 build job's tests passed with 0 failures.
- Review: one review and one re-review, 9 findings.
  - F1 (issue, blocking): the hex key access hole bored out the set screw's insert seat. Fixed in cbf5f65: the hole starts at the boss's outside, and a probe fails if it doesn't.
  - F2 (issue, non-blocking): the tire also fit flipped, which hid the access hole. Fixed in cbf5f65: the side ring (r 45.85 mm) is larger than the outboard counterbore (r 45 mm), so a flipped tire won't take it.
  - F3 (issue, non-blocking): the O-ring grooves couldn't reach the floor, and one crossed the access hole. Fixed in cbf5f65.
  - F4 (suggestion): test joint D as assembled. Added in cbf5f65.
  - F5 (suggestion): move the ring screws off the set screw line. Done in cbf5f65 with `RING_SCREW_ANGLES`.
  - F6 (suggestion): print one hub, ring and tire before four. Both READMEs say so.
  - F7 (nitpick): name the set screw length. M3 × 8 in the README, `docs/parts.md` and the CHANGELOG.
  - F8 (suggestion, new in the re-review): the F2 fix thins the tire's inboard lip from 2 mm to 1 mm on about 63 % of the circumference. Left for the test print, which checks it. If it's weak, rB makes the outboard side smaller instead.
  - F9 (nitpick, new): `RING_SCREWS` is unused, the P06 header still says the tire goes on one way, and two READMEs have a double blank line. Left for the next change to these files.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 2 | 10 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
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
- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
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
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [ ] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test (done); headless Unity smoke test (when the project exists)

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

- Print one hub, one ring and one tire, and test the fit and the inboard lip (F6, F8) before printing four.
- Print and measure the PLA tolerance coupon, so `cad/lib/fits.scad` uses measured fits instead of placeholders.
- Finish phase C and run the first gate in the sim, as review 0059 lists.

## Risks and open questions

- **The gearmotor shaft is a guess.** The hub's D-bore is for a 4 mm D-shaft, which most JGA25-370 gearmotors have. If the owner's motor differs, P05 needs an rB.
- **The rim fit uses a placeholder clearance.** `latch_clearance` is 0.30 mm on a Ø 84 mm diameter, and shrinkage on that size may be larger. The test print will show it.
- **The inboard lip is 1 mm thick in places** (F8). It may crack when the tire is pressed on.
- **PLA tires may slip.** The O-ring grooves are the fallback, and TPU tires wait for later ([ADR 0009](../adr/0009-pla-for-every-part-for-now.md)).
