# Status review 0072: one faster Unity CI job, and the whole gate every night

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#125](https://github.com/aic3/auto_rover/pull/125), 3 commits besides this review, 11 files, +530 / -171 lines
- **Previous review:** [0071](0071-2026-12-07-nav2-route-in-ci.md)

## Accomplished

- **The Unity CI is one job, `sim`, and it's faster.** The smoke test and the Nav2 drive share one editor container and one license seat, so the 4 GB Unity image is pulled once. The ROS side runs in `ghcr.io/aic3/auto_rover/ros-ci`, an image with the workspace's dependencies that `tools/ros_ci_image.sh` builds when a `package.xml` changes or a new week starts, and pulls otherwise. It gets ready while Unity runs the smoke test. The Library cache is now saved from the runner, so the Nav2 drive gets it too. Measured end to end for one course, `clutter_s1`: 8.2 min for the two old jobs on `main` at 564d6bb, 7.1 min on the branch's first run, which built the image, and 6.2 min at a32dc61, which pulled it.
- **CI can drive the whole iteration-0 gate.** `tools/ci_nav2_courses.sh` drives a list of courses, each with a fresh editor and a fresh `route_drive.sh` in a ROS domain of its own, and with `gate` drives all six and scores them with `score_gate`. `WorldBuilder.CourseOverride` lets `Nav2RouteTest` build any course in the `Course` scene. Branch pushes and pull requests still drive only `clutter_s1`. The gate runs every night at 03:00 UTC on `main`, and you can start it by hand from the Actions tab with `gate` or a list of courses.
- **The first gate run in CI, 47924753521, passed 23 of 24 goals** in 18.5 min with no collisions. Five courses passed 4 of 4, in 129 to 179 s each. `rooms_s2` goal 0 aborted after 22.5 s, 4.29 m from the goal ([issue 126](https://github.com/aic3/auto_rover/issues/126)).
- **Tests.** `tools/test_ci_nav2_courses.py` has 9 tests with a fake docker. Three fail against the script before the review fixes, and planted bugs (one ROS domain for every course, a gate run that ignores `score_gate`, a failed route that passes, an unfiltered editor log) each fail at least one. CI at a32dc61 passed all 7 jobs: 440 package tests passed with 3 skipped, and 137 tool tests passed with 22 skipped.

## Changes since the previous review

- `.github/workflows/unity.yml`: the `smoke-test` and `nav2-route` jobs become `sim`, which has `packages: write` for the ROS image. New triggers are a nightly schedule and a `courses` input for runs started by hand. The artifact is now `sim-results`, without the editor logs.
- New `tools/ros_ci_image.sh`, `tools/ci_nav2_courses.sh` and `tools/test_ci_nav2_courses.py`. `WorldBuilder` gains the static `CourseOverride`, and `Nav2RouteTest` sets it from `TWINROVER_ROUTE_COURSE`.
- `unity/README.md`, `twinrover_eval/README.md`, `route_drive.sh`'s header and `docs/iterations.md` describe the new job.
- Review findings ([review](https://github.com/aic3/auto_rover/pull/125#pullrequestreview-6230317794), [re-review](https://github.com/aic3/auto_rover/pull/125#pullrequestreview-6230504908)):
  - F1 (issue, blocking): no CHANGELOG entry. Added in a32dc61.
  - F2 (issue): a ROS side that never started left Unity waiting 1800 s per course. The script now skips Unity when `docker exec -d` fails, and gives Unity 900 s per course. Fixed in a32dc61 with 2 tests.
  - F3 (issue): the nightly gate starts red on `rooms_s2`. Issue 126 tracks it, and the CHANGELOG names it.
  - F4 (suggestion): the 16 to 19 min gate run can get a pending push run canceled in the shared concurrency group. The workflow's comment now says so.
  - F5 (nitpick): course names from the manual input weren't checked. They must now be committed courses. Fixed in a32dc61 with a test.
  - F6 (nitpick): the PR description was out of date. Updated.

## Roadmap

| Section | Done | Open |
| --- | --- | --- |
| Iteration 0 — Sim first | 11 | 1 |
| Iteration 1 — Rolling chassis | 0 | 11 |
| Iteration 2 — Lidar autonomy | 1 | 6 |
| Iteration 3 — Near-field safety | 0 | 5 |
| Iteration 4 — Voice, remote, shell | 0 | 4 |
| Iteration 5 — Learned policy | 0 | 3 |
| Iteration 6 — Second rover, fleet | 0 | 5 |
| Iteration 7 — Outdoor | 0 | 5 |
| Later — GNSS add-on (optional) | 0 | 4 |

Still open in Iteration 0 — Sim first:

- Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)

### Roadmap changes since the previous review

- Added to Iteration 0 — Sim first (done): CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test; headless Unity smoke test (the `unity` workflow loads both scenes without ROS, issue #112); a short Nav2 route in the sim (the `sim` job drives `clutter_s1` with ROS beside Unity) and the whole gate every night
- Removed or reworded in Iteration 0 — Sim first: CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test; headless Unity smoke test (the `unity` workflow loads both scenes without ROS, issue #112); a short Nav2 route in the sim (the `nav2-route` job drives `clutter_s1` with ROS beside Unity)

<details><summary>Full checklist at this review</summary>

#### Iteration 0 — Sim first

- [x] Install ROS 2 Lyrical and Unity 6 LTS; build `ros2_ws`
- [x] Unity project with the `com.twinrover.sim` package skeleton and `IRosBridge`
- [x] Import the URDF generated from `twinrover_v1.yaml`
- [x] Sensor twins: lidar, ToF, IMU, encoders, reading parameters from the profile
- [x] Skid-steer drive twin: reads `cmd_vel` as `TwistStamped` and drops stale commands ([ADR 0007](adr/0007-stamped-velocity-commands.md))
- [x] Seeded course generator and the iteration-0 course set (`twinrover_eval`)
- [x] Unity builds the seeded worlds from the course files
- [x] Gate scoring and a gate runner node, unit-tested without ROS (`twinrover_eval`)
- [x] First gate run: the gate runner drives Nav2 through every iteration-0 course in the sim
- [x] Nav2 + slam_toolbox + EKF running against the sim
- [ ] Print the PLA tolerance coupon; record offsets in the profile (the TPU coupon waits for TPU tires)
- [x] CI: profile check, URDF render, prose check, Python tests, ROS 2 build and bringup smoke test; headless Unity smoke test (the `unity` workflow loads both scenes without ROS, issue #112); a short Nav2 route in the sim (the `sim` job drives `clutter_s1` with ROS beside Unity) and the whole gate every night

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

- Watch the nightly gate on `main` for `rooms_s2` goal 0 ([issue 126](https://github.com/aic3/auto_rover/issues/126)). If it fails again, read `launch.log` in the run's `sim-results` artifact for why `bt_navigator` aborted.
- The `ros2-build` job in `checks.yml` still installs its dependencies with apt on every run, about 2 min. It could use the same registry image with test dependencies added.
- Iteration 1's printed parts, starting with the PLA coupon's hole and insert rows once the M3 screws and inserts arrive.

## Risks and open questions

- The gate isn't green in CI yet. One run failed one goal, so we don't know how often `rooms_s2` goal 0 fails on the runner. The nightly run will be red until it passes reliably.
- While the nightly gate holds the seat, about 18 min, a second push cancels the first push's pending `sim` run. Push again, or start the workflow by hand, to test that commit.
- The ROS image is in the registry under the owner's account. If it's deleted, or the push permission changes, each run builds it again, which costs about 1 min, and warns.
- `ros2 launch` doesn't stop within 10 s of SIGINT on any course, which costs about 1 min per gate run (noted in the review as out of scope).
