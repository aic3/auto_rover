# Status review 0065: Coupon measurement animations and the PLA slot fit

- **Date:** 2026-12-07
- **Stage:** [PR 117](https://github.com/aic3/auto_rover/pull/117), 4 commits, 21 files, +412 / -21 lines before this review
- **Previous review:** [0064](0064-2026-12-07-smoke-topic-fallback.md)

## Accomplished

- **The first measured fit.** The owner printed the PLA coupon on the Prusa i3 MK3 on 2026-12-06 (0.4 mm nozzle, generic PLA, 0.2 mm layers, 1 h 31 min). The loose tab went "very snug" into the `+10` slot, so `latch_clearance` for PLA is 0.10 mm in `base.yaml`, down from the 0.30 mm placeholder. A photo from the owner shows the tab standing in that slot. `cad/params` and the Unity JSON are regenerated, and the profile `--check` passes. The hole and insert rows wait for the M3 screws and inserts, so `hole_offset` and `insert_bore` stay at 0.20 mm and 4.10 mm.
- **Animations of each coupon step.** `cad/coupons/README.md` shows the holes, slots and insert bores as GIFs of 0.08, 0.06 and 0.26 MB, with the README's example fits. `cad/coupons/media/render.py` renders them in about 50 s with OpenSCAD, ImageMagick and ffmpeg. The reviewer re-rendered them and got byte-identical files.
- **Instructions without a ruler.** The README says each test is a fit read from its label, lets you use an M3 screw in place of the 3.0 mm drill bit, names the two loose pieces (the 20 × 5 × 3 mm tab and the 12 × 4 × 4 mm hub lug), and says a skipped row stays at its placeholder.

## Changes since the previous review

- `tolerance_coupon.scad` gains layout functions, `hole_y()`, `bore_y()`, `slot_y()`, `boss_top()` and `loose_tab()`. The animation scene draws the coupon through them, and `render.py` reads the step lists from the coupon, so a coupon change can't leave the captions behind without a test failing.
- The coupon's slot row now runs from 0.00 to 0.50 mm, not 0.10 to 0.60, so a tab that fits the first slot snugly has a tighter one to try. The owner's printed coupon used the old row.
- `tools/test_coupons.py` gains 4 tests: the scene evaluates for each step with `--hardwarnings`, and each animation's last caption names the README's example fit. Renaming `hole_y()` fails 6 tests.
- The P05 and P06 READMEs say the slot fit is measured at 0.10 mm in the `+10` slot and to test-fit one tire on one hub before printing four.
- CI on e57f733, the last commit with code changes: all six jobs passed (prose, profiles-and-urdf, python-tests, cad, unity-core, ros2-build). Locally, the ros2_ws tests gave 436 passed and 3 skipped, and the `tools` tests 128 passed.

Review findings ([review 6215378210](https://github.com/aic3/auto_rover/pull/117#pullrequestreview-6215378210) and the re-review, 6215458633):

| ID | Finding | Handled |
| --- | --- | --- |
| F1 | P05 and P06 READMEs still called the slot fit a placeholder | Fixed in e57f733 |
| F2 | "Shift and reprint" read as if it followed a snug first slot | Reordered in e57f733 |
| F3 | 0.10 mm is the first step, so the coupon can't see anything tighter | Slot row starts at 0.00, test-fit note added, e57f733 |
| F4 | Layout and labels copied by hand into the animation files | Shared functions, captions from the coupon, 4 tests, e57f733 |
| F5 | Lint in `render.py` | Fixed in e57f733 |
| F6 | Does P05 or P06 need a revision bump? | No: no rA hub or tire was printed at 0.30 mm |
| F7 | "Narrowest slot" is ambiguous now the row starts at 0 | Named the `+10` slot in 06e23b1 |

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

- Added to Later — GNSS add-on (optional): Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- Removed or reworded in Later — GNSS add-on (optional): Buy an RTK GNSS board + antenna (about $250, ZED-F9P class) and arrange NTRIP corrections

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

- [ ] Buy an RTK GNSS board + antenna (about $300, ZED-F9P class) and arrange NTRIP corrections
- [ ] Print P16; set `sensors.gnss.enabled: true` in the outdoor profile
- [ ] `twinrover_gnss`: driver config, global EKF, `navsat_transform`, rolling global costmap
- [ ] Unity GNSS twin

</details>

## Next up

1. Measure the holes and insert bores when the M3 screws and inserts arrive, then record `hole_offset` and `insert_bore`. That closes the iteration 0 coupon item.
2. Print one P05 hub, one ring and one P06 tire at the 0.10 mm slot fit and check the tire goes on by hand, before printing four. The P05 and P06 STLs exported on 2026-12-06 predate the PR 110 fixes and this fit, so export them again first.
3. Draw the P04 pod, P01 tub and P02 lid (joints A and C).

## Risks and open questions

- The 0.10 mm slot fit is the first step on the owner's coupon. A tighter fit can't be ruled out until a coupon with the new 0.00 slot is printed. If the tire won't go on, raise it to 0.20.
- The 5 mm coupon tab may shrink less than the Ø 84 mm rim, so the joint D fit is only proven by the test-fit.
- The gearmotor shaft (a 4 mm D-shaft placeholder), the 3S pack size and the P19 boards are still to confirm with the owner.
