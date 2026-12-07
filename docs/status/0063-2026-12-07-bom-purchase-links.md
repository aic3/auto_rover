# Status review 0063: every BOM item has a purchase link

- **Date:** 2026-12-07
- **Stage:** [aic3/auto_rover#113](https://github.com/aic3/auto_rover/pull/113), 7 commits besides this review, 3 files, +75 / -35 lines
- **Previous review:** [0062](0062-2026-12-07-unity-smoke-test.md)

## Accomplished

- **`docs/bom.md` links a listing for every item.** We chose the cheapest listing that fits each row and took Amazon when its price was close. The table gains a "Where to buy" column, and the M3 hardware and power rows are split into one row per part, so the BOM goes from 21 rows to 34.
- **Each price says how we know it.** "Checked" prices were read on the seller's page between 2026-10-26 and 2026-12-07. "About" prices are estimates, because our tools can't load Amazon listings. Most Amazon rows are estimates.
- **The total is fixed.** A v1 rover now comes to about $766, up from $660. The old rows summed to $687, so the old total was $27 short. Most of the rise is the Raspberry Pi 5 (8 GB), now $175 at PiShop.us and $199.76 on Amazon after the 2026 memory price rises. The GNSS add-on rises from about $250 to about $300 with its antenna. The reviewer recomputed every figure from the table rows.
- **Non-Amazon picks where they were clearly cheaper or Amazon didn't stock it:** the Pi 5 and Camera Module 3 (PiShop.us), 2 × VL53L5CX (Pololu, $19.95 each against SparkFun's $32.50), the BNO085 and the Pi cooler (Adafruit), the ReSpeaker Lite (Seeed) and the ZED-F9P board (SparkFun).
- **An eBay column** links a saved search for each item, sorted by lowest price with shipping. For the costlier parts it shows only used and refurbished items. All 34 searches loaded in the owner's Chrome on 2026-12-07. Four found no used items (RC receiver, lidar, ToF and mic array), so those show new listings.
- **Other stores we opened** are listed in the notes: Elegoo and Overture for filament, 3DJake for the inserts, Mouser for the ESP32-S3, Pololu for a 5.5 A regulator, Adafruit for the INA219, amp and speaker, and RadioMaster for the receiver. The RobotShop LD19 page opened in Chrome at $103.99.
- **A "Ways to cut the cost" section** lists about $22 of savings that keep the same parts (eBay ESP32, motors and drivers, Overture ASA). It adds about $80 more if the owner takes a 4 GB Pi 5 ($110 against $175) and an unbranded BNO085. That takes a v1 rover from about $766 to about $664. A used ZED-F9P board ($88.95 on eBay) would take the GNSS add-on from about $300 to about $130.
- **`docs/iterations.md` follows:** new per-iteration costs, and the GNSS item now says about $300.
- **Verified:** CI passed all six jobs on 25cc683, the last commit the re-review covered in full. The prose check passes. No code or profile changed. The 29 Amazon links are not verified: our server, the Claude app's browser and the Chrome extension all refuse Amazon. Every Amazon link came from a search result for that product.

## Changes since the previous review

- Docs only: `docs/bom.md`, `docs/iterations.md` and `CHANGELOG.md`.
- Review findings, all four resolved over two re-reviews:
  - **F1, question:** four Amazon links were `/clp/` pages, one on `us.amazon.com`. They now use `www.amazon.com/dp/<ASIN>`.
  - **F2, issue (non-blocking):** a plain 5 V buck can't tell the Pi 5 it gives 5 A, so the Pi limits its USB ports to 600 mA. The buck row now says to set `usb_max_current_enable=1` and to keep the buck's other loads small or give them their own regulator.
  - **F3, suggestion:** the gearmotor note now says 130 RPM is at no load, so under load the rover will likely run near or below 0.6 m/s.
  - **F4, nitpick:** the rounded per-iteration costs add to $775. The text now says so next to the $766 total.
  - **F5, nitpick:** the LD19 cost cell now says checked, like the other rows.
  - **F6, suggestion:** the 4 GB Pi 5 option linked a category page. It now links the product page, which we opened ($110.00).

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

1. **The owner confirms four choices before buying:** the 4 GB or 8 GB Pi 5, the gearmotor's RPM against torque and its shaft's D-flat for the P05 bore, the 3S pack size and its BMS current, and the boards on P19.
2. **Print the PLA tolerance coupon** and record its offsets in the profile, which the P05 and P06 parts wait on.
3. **Order the iteration 1 parts** from the BOM, about $250 plus filament.

## Risks and open questions

- Most Amazon prices are estimates, and the 29 Amazon links weren't opened. Check each listing before you buy.
- The eBay searches sort by price, so the first results can be accessories or other models. Read the titles.
- The 130 RPM motor may be short of 0.6 m/s under load, and the 77 RPM one would cap us near 0.4 m/s. That's a trade-off for the owner.
- The 3S pack listed is a general 3S2P 18650 pack. Its BMS current rating isn't stated, so it may not carry four motors at stall.
- The ToF cover windows are plain acrylic. They need a crosstalk test before iteration 7.
- Pi prices rose three times in 2026. The 4 GB Pi 5 is $110 but was out of stock, and the 8 GB choice is for voice models.
