# Status review 0053: lidar and bumper rates refused in Unity

- **Date:** 2026-12-06
- **Stage:** [aic3/auto_rover#104](https://github.com/aic3/auto_rover/pull/104), 5 commits of code, tests and docs besides this review, 10 files
- **Previous review:** [0052](0052-2026-12-06-five-ways-wording-and-bringup-timing.md)

## Accomplished

- **Unity's lidar settings refuse NaN and infinite values with an error that names the sensor.** `LidarSettings.FromSpec` tested `rate_hz <= 0`, `range_min < 0` and `range_max <= range_min`, and a NaN passes all three. An infinite `rate_hz` or `range_max` passed too. `LidarTwin`'s `PeriodicSchedule` then refused a bad rate with an `ArgumentOutOfRangeException` that didn't say which sensor. Now each test fails on a NaN, the rate and `range_max` must be finite, and every lidar error starts with `sensors.<name>.params`, `masked_angles_deg` included.
- **The bumper's rate check moved into Core.** The new `BumperSettings.FromSpec` sits next to `ContactLatch`, refuses an infinite `rate_hz` itself, and keeps the 20 Hz default. `BumperTwin` calls it, so dotnet tests now cover the check, as they do for `TofSettings` and `ImuSettings`.
- **`profile.py` refuses lidar values a 32-bit float can't hold.** `LidarSettings` reads `range_max` and `rate_hz` as floats, so Unity turns `1e39` into infinity and `1e-50` into 0. Python now refuses both, and a whole number like `10**39` too. The reviewer ran 17 edge values through Python on 3.11, 3.12 and 3.13 and through Newtonsoft on .NET 8, and both agree on every one. For whole numbers just under the float limit, Python refuses some that Unity reads as the float maximum, so Python is only ever stricter.
- **The smoke test's `use_sim_time` check looks past a stale ros2 daemon.** After the code was approved, `ros2-build` failed on 60cd5be, a commit with only this review in it, in run 47654762899. For scout, `ros2 param get` answered "Node not found" through the daemon for 90 s for `robot_state_publisher`, the EKF, the collision monitor and the global costmap. In the same log those nodes ran and reached active. The lifecycle checks have asked again with `--no-daemon` on that answer since PR 96, but the `use_sim_time` check didn't. In 4d023fd both share one helper, `ask_node`, in `smoke_lib.sh`, and the failure report prints the parameter both ways. The reviewer checked in ros2cli's `lyrical` source that `ros2 param get` takes `--no-daemon` and writes "Node not found" to stderr, as `ros2 lifecycle get` does.
- **The docstrings no longer count wrong.** The lidar docstring said Unity lets a NaN or infinite rate through. It now lists the ways our check is stricter than Unity's without a count, since there are more than five. The ToF docstring says Unity reads every number param but `zones` as a 64-bit double.

## Changes since the previous review

- The dotnet Core tests go from 291 to 303: 6 lidar cases that each check the message names the sensor, and 6 bumper tests. `test_profile.py` goes from 144 to 149. Planted bugs in the lidar finite-rate test, the bumper infinity test and the Python float check fail 1, 1 and 3 tests.
- `test_smoke_lib.py` goes from 35 to 37 tests. Putting back the old `use_sim_time` line fails 1 of them.
- Tests on 4d023fd in CI (run 47655781037): all 6 jobs passed. 401 Python tests passed and 3 skipped, 88 tool tests passed and 5 skipped, 303 dotnet Core tests and 15 Bridge tests passed, the compile check had 0 warnings and 0 errors, and 6 coupon tests passed in the `cad` job. The ROS 2 build job ran 408 tests with 2 skipped and 0 failures, then passed bringup in 228 s. gdb started the EKF 2 times on each of the 4 profiles, and no crash warning was printed.
- The `aic3` account re-ran the failed run 47654762899 at 13:31, and attempt 2 passed. Neither this session nor its reviewer started it.
- CI caught one bug on the way. On 5b77aa7, `python-tests` failed in job 146091655163 because `struct.pack("f", 1e39)` rounds to infinity on Python 3.11 and 3.12, which CI runs, and raises `OverflowError` on 3.13, which we ran locally. a34a45b handles both, and the failure reproduced under `uv run --python 3.12` first.
- Review: one review and three re-reviews, 7 findings. F1 to F5 are fixed in this PR's code, and F6 in this review.
  - F1 (issue, non-blocking): Unity refused a float-overflowing `range_max` that `--check` accepted. Fixed in 5b77aa7 and a34a45b.
  - F2 (issue, non-blocking): "five ways" undercounted for the lidar. Fixed in 5b77aa7.
  - F3 (nitpick): the lidar errors and tests didn't name the sensor. Fixed in 5b77aa7.
  - F4 (issue, non-blocking): on Python 3.13, a whole number above about 3.4e38 crashed `--check` with `struct.error`. Fixed in 0b0f5a1.
  - F5 (nitpick): the ToF docstring said every value is a double, but `zones` is an int. Fixed in 0b0f5a1.
  - F6 (issue, non-blocking): this review was written on 0b0f5a1 and didn't cover 4d023fd. Fixed here.
  - F1 from the PR 103 review, the "as for the lidar" wording, is fixed here too.

## Risks

- **CI runs Python 3.12 in `python-tests` and 3.14.4 in the `ros:lyrical-ros-base` container.** F4 showed `struct` behaves differently from 3.13 on, and only the 3.12 job caught the 3.12 behavior. We tested 3.11 to 3.13 locally, and the 3.14 job passed on 0b0f5a1.
- **The ros2 daemon missed running nodes again**, after runs 47622374684 and 47654762899. Each smoke check that looks up a node now asks again without the daemon. `ros2 topic info` and `ros2 action list` don't look up a node, so they don't need to, and they passed in the failed run.
- **`BumperTwin` and `LidarTwin` themselves only run in Unity.** The compile check builds them, and the logic they call is tested with dotnet.
- **No EKF crash has been caught under gdb yet.**
- **The `bt_navigator` hang fix from PR 98 isn't proven by repeat CI runs yet.** The smoke test passed on all 4 profiles again.

## Blocked on the owner

Nothing new. The first Unity run, [aic3/auto_rover#60](https://github.com/aic3/auto_rover/issues/60), and the coupons, [aic3/auto_rover#7](https://github.com/aic3/auto_rover/issues/7), are ready. [aic3/auto_rover#85](https://github.com/aic3/auto_rover/pull/85), from another session, is still open for the drive twin's force limit. Every other open iteration 0 item needs the Unity editor, a printer or the rover.

## Next

- Look for other settings in the Unity package that let a NaN or infinite profile value through, the way `LidarSettings` did. `DriveCommand`'s `arrivalTimeout` check, `!(arrivalTimeout > 0)`, lets infinity through.
- Pick the next open iteration 0 item that doesn't need the Unity editor or the rover, and stay clear of `DriveTwin.cs` while #85 is open.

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
