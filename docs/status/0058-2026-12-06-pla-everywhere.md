# Status review 0058: every part prints in PLA on the Prusa i3 MK3

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#109](https://github.com/aic3/auto_rover/pull/109), 3 commits besides this review, 18 files, +63 / -30 lines
- **Previous review:** [0057](0057-2026-12-06-cad-params.md)

## Accomplished

- **[ADR 0009](../adr/0009-pla-for-every-part-for-now.md): every part prints in PLA on the owner's Prusa i3 MK3 for now, TPU parts included.** The owner asked for this on 2026-12-06. Each part keeps its joint, so a TPU version can replace the PLA one later. The P06 tire becomes a rigid ring keyed at `latch_clearance` with grooves for O-rings, the P11 bumper gets thinner PLA flexures in the same slots (2 mm switch travel, proposed), and the P15 isolators become foam pads. Seals wait for iteration 7. ADR 0002 notes that 0009 supersedes its TPU part.
- **The profile says which material flexes.** `materials.flexible` is `PLA` in `base.yaml` and `TPU95A` in `twinrover_v1_outdoor.yaml`, so `cad/params` gives the part CAD `flexible_material`. Only `profile.py` reads it, so the sim and URDF don't change.
- **The design rule is the MK3's 250 × 210 × 210 mm build volume,** not a 220 × 220 mm bed. Every planned part fits. The largest footprint is the P07 shell's, 205 × 176 mm.
- **The plan and BOM follow.** `docs/iterations.md` needs only the PLA coupon now and plans an enclosure for the MK3 in iteration 7. The BOM lists about 0.25 kg of TPU 95A, about $20, for iteration 7, which takes a v1 rover from about $640 to $660.

## Changes since the previous review

- New ADR 0009. Edited `docs/parts.md` (rules, P06, P11, P15, joints D and H), `docs/iterations.md`, `docs/design.md`, `docs/bom.md`, `README.md`, `cad/coupons/README.md`, ADR 0002 and the ADR index. `base.yaml` and `twinrover_v1_outdoor.yaml` change `materials.flexible`, with `cad/params` and the Unity profile JSON regenerated.
- Tests on d1f76fc, the last reviewed commit, in CI (run ): all 6 jobs passed. 434 Python tests passed and 3 skipped, 95 tool tests passed and 9 skipped, 309 dotnet Core tests and 15 Bridge tests passed, and 11 coupon and params tests passed. The ROS 2 build job ran 180 + 3 + 193 tests with 0 failures, and passed bringup.
- Review: one review and two re-reviews, 4 findings, all resolved.
  - F1 (issue, non-blocking): the profile still said the flexible material was TPU 95A, so the CAD couldn't tell which tire to draw. Fixed in ddf4830.
  - F2 (question): an enclosure for the MK3 or a second printer for ASA? ADR 0009 plans an enclosure. Fixed in ddf4830 and d1f76fc.
  - F3 (nitpick): the 2 mm switch travel is a guess. Marked as proposed in ddf4830.
  - F4 (nitpick): the TPU had no cost line. Added in ddf4830, and placed in iteration 7 in d1f76fc.

## Risks

- **PLA tires grip less than TPU.** Iteration 1's system identification has to measure wheel slip on our floors with them, and the sim's friction should come from that.
- **A PLA bumper flexure creeps and can crack.** Check the bumper's return after iteration 3's tests.
- **Two numbers disagree, from before this PR.** `docs/parts.md` gives the P07 shell as 32 mm tall and the profile as 60 mm. The BOM's rows add up to about $687 against its stated $660. The reviewer found both. We fix the shell height when P07 is drawn and the BOM total in a later docs PR.

## Blocked on the owner

- The gearmotor's shaft size and the 3S pack's size, for P04, P05, P18 and P19.
- The PLA coupon. It's sliced for the MK3 and waits on the owner's OctoPrint address and key to start.

## Next

- P05 hub and P06 tire in PLA, with placeholder fits and a placeholder 4 mm D-shaft, and a CI check that each part fits the MK3.
- Record the coupon results in the profile once it's printed.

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

- Added to Iteration 0 — Sim first: Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- Added to Iteration 1 — Rolling chassis: CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19 and P06 tires, all in PLA
- Added to Iteration 7 — Outdoor: Enclosure for the MK3; ASA and TPU tolerance coupons
- Removed or reworded in Iteration 0 — Sim first: Print tolerance coupons in PLA and TPU; record offsets in the profile
- Removed or reworded in Iteration 1 — Rolling chassis: CAD and print P01 tub, P02 lid, P04 pods, P05 hubs, P18–P19; P06 tires in TPU
- Removed or reworded in Iteration 7 — Outdoor: Enclosed printer; ASA tolerance coupon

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
