# 0011. The ESP32 talks to the Pi with our own serial and UDP protocol, not micro-ROS

- **Status:** Accepted by the repo owner on 2026-12-13, who chose this option of four.
- **Date:** 2026-12-13

## Context

The design had the ESP32-S3 run micro-ROS, with a micro-ROS agent on the Pi (or the PC in iteration 1) over serial or Wi-Fi UDP, as linorobot2 does. When we started `twinrover_base` in iteration 1, we found that this doesn't fit the middleware we chose for the fleet.

The micro-ROS agent is a Micro XRCE-DDS agent. It creates its publishers and subscribers in Fast DDS directly, not through a ROS middleware layer, so it can't switch to another one. Since issue 36, every ROS process on a fleet host runs on `rmw_zenoh_cpp`, with a Zenoh router per host. Nodes on `rmw_zenoh_cpp` never see topics in Fast DDS, so the rover's EKF, robot_state_publisher and collision monitor would never hear from the ESP32. Nothing has been written for the firmware yet, so changing course now costs nothing but docs.

We looked at four options:

1. **Our own small protocol.** The ESP32 sends framed binary messages over serial or UDP, and a normal ROS node on the Pi turns them into the contract's topics.
2. **Keep micro-ROS and bridge DDS to Zenoh** with `zenoh-bridge-ros2dds` on the rover. Forum reports from 2025 say the bridge's key format doesn't match `rmw_zenoh`, so this may not work at all.
3. **Run the rover's own nodes on Fast DDS** and use Zenoh only between hosts. The agent works unchanged, but the fleet's router layout and its smoke test (issue 36) would have to be redone.
4. **micro-ROS on `rmw_zenoh_pico`.** The firmware would speak Zenoh directly, but that RMW is a prototype, describes only Wi-Fi, and doesn't promise to talk to `rmw_zenoh_cpp`.

## Decision

We take option 1. The ESP32 and `twinrover_base` talk with the protocol in [docs/base-protocol.md](../base-protocol.md): COBS-framed messages with a version, a type, a sequence number and a CRC-16, the same on USB serial (921600 baud) and on Wi-Fi UDP (port 8888 on the Pi). `base_bridge` in `twinrover_base` is an ordinary rclpy node, so it runs on whatever middleware the rest of the rover runs on.

- **The Pi does the ROS work.** `base_bridge` publishes `joint_states` with the URDF's joint names and `battery` with the charge looked up on the profile's new `power.battery.cell_curve`, both stamped when the frame arrives.
- **The Pi applies the stale-command rule and the skid-steer math.** It checks each `cmd_vel` against the ADR 0007 rule on the ROS clock, which needs no clock on the ESP32. Then it turns the command into left and right wheel speeds with the profile's limits, including `drive.max_wheel_speed`, in Python next to the same tests the Unity twin's numbers pass.
- **The ESP32 keeps the safety below everything.** It runs the wheel PID on the speeds it gets and stops the motors when no good wheel command has arrived for `drive.cmd_timeout_s` (proposed 0.5 s). That watchdog still works with the Pi off or Wi-Fi down, as `firmware/README.md` requires.

## Consequences

- **The firmware gets simpler.** It needs no ROS message memory, no time sync with the Pi and no profile values for driving. It needs a COBS and CRC-16 routine and a struct per message type, which is less code than a micro-ROS component.
- **Each new firmware sensor adds a frame type**, with the Pi node that publishes it: IMU, wheel odometry, ToF, bumper and e-stop come with their iterations. The contract's topics don't change, only who publishes them.
- **Iteration 1 changes.** The firmware item drops micro-ROS. The item that ported the stale-command rule, the skid-steer math and the wheel cap to the firmware is done on the Pi instead, by `twinrover_base`. The ESP32's sole time rule is its arrival watchdog. ADR 0007's line about the ESP32 syncing its clock with `rmw_uros_sync_session` no longer applies.
- **We own the protocol.** We keep its version, document every type, and test the Python reader against the doc. A change an old reader would misread bumps the version, and both ends drop frames from another version.
- **We lose micro-ROS's tools**, such as `ros2 topic echo` straight from the ESP32. `base_bridge` logs bad frames and a silent link, and the frames' sequence numbers count the lost ones.
- **Contract 2.6** names `twinrover_base` as the real source of `joint_states` and `battery` and the stage between the collision monitor and the ESP32 on `cmd_vel`. It's an additive change.
