# twinrover_base

The Pi's end of the link to the ESP32 for iteration 1 ([ADR 0011](../../../docs/adr/0011-own-protocol-for-the-esp32-link.md)). The ESP32 and this package talk with our own framed protocol, over USB serial or Wi-Fi UDP, which [docs/base-protocol.md](../../../docs/base-protocol.md) describes. We don't use micro-ROS, because its agent only speaks Fast DDS and the rover runs on `rmw_zenoh_cpp`.

| Node | Reads | Publishes | Sends to the ESP32 |
| --- | --- | --- | --- |
| `base_bridge` | `cmd_vel`, and the ESP32's `WHEEL_STATE`, `BATTERY`, `IMU`, `STATUS`, `FIRMWARE` and `HEALTH` frames | `joint_states` with the URDF's four wheel joints, `wheel/odom`, `battery`, `imu/data`, `bumper`, `e_stop`, `firmware` and `diagnostics` | `WHEEL_CMD`, the left and right wheel speeds in rad/s |

## Running it

Bringup starts it with `base:=`. Leave out `joint_state_publisher:=true`, since the ESP32 publishes the wheels, and bringup refuses the two together.

```bash
ros2 launch twinrover_bringup bringup.launch.py base:=udp      # the ESP32 on Wi-Fi sends to port 8888
ros2 launch twinrover_bringup bringup.launch.py base:=serial   # the ESP32 on USB, /dev/ttyACM0
ros2 launch twinrover_base base.launch.py transport:=serial device:=/dev/ttyUSB0   # on its own, with another device
```

In iteration 1 the chassis has no Pi yet, so the ESP32 sends over Wi-Fi to the PC that runs bringup, with the `variants/chassis.yaml` profile. Point the firmware at that PC's address. The PC talks to the first address that sends it a good frame and keeps it until that address has been silent for `link_timeout_s` (1 s), so it needs no address for the ESP32, and a second sender can't take over while the ESP32 is live. It logs frames it ignored from another sender. The serial user needs to be in the `dialout` group to open the port.

The settings are in `config/base.yaml`: the transport, device, baud rate and port, the stale-command limit `cmd_max_age_s` (0.3 s, proposed in ADR 0007), how long a silent link waits before a warning (1 s), and the battery smoothing (10 s). All of them are proposed until the rover drives.

## What it does with each message

- **Commands.** Each `cmd_vel` gets the ADR 0007 stale-command rule on the ROS clock. A command more than 0.3 s old, or more than 0.1 s in the future, is dropped with a warning. A zero stamp counts as now. The rest go through the same skid-steer math as the Unity drive twin, with the profile's `track`, `wheel_radius`, `max_speed`, `max_yaw_rate` and `max_wheel_speed`, so a turn faster than the wheels can go slows down and keeps its radius. The ESP32's watchdog stops the motors when commands stop coming. When `base_bridge` stops, it sends one last stop command.
- **Wheels.** `WHEEL_STATE` becomes `joint_states`, stamped when it arrives. robot_state_publisher reads it to move the wheel frames. It also becomes `wheel/odom`, with the same model as the Unity encoder twin: each side moves the mean of its two wheels, and the pose integrates the angle changes at the mid-step heading. The twist is from the wheel speeds the ESP32 measures, so a late frame doesn't change it. The yaw rate runs high in a turn because skid-steer wheels slip, and the EKF reads only the forward speed (issue 112). When a frame comes from a new address or after 1 s of silence (`link_timeout_s`), as from an ESP32 that restarted, the odometry starts from its new angles and the pose carries on. A wheel angle can wrap, so we take each change nearest 0. When the seq numbers show lost frames, we take it nearest what the wheel speeds predict over the time since the last `WHEEL_STATE` instead, which keeps the pose right when a wheel turned more than half a turn. We don't predict for frames that were only delayed, because they arrive together after a stall and the first would get the whole stall as its time step.
- **IMU.** `IMU` becomes `imu/data` in the profile's `imu_link`, with the covariances from the IMU's `*_std` params, on sensor-data QoS as in the sim. tilt_guard and the EKF read it. A frame with no usable orientation is dropped with a warning.
- **Bumper and e-stop.** `STATUS` becomes `bumper` and `e_stop`. twist_mux's e-stop lock blocks every command while `e_stop` is true. The ESP32 stops the motors on its own when the e-stop trips, and this only reports it. After the e-stop clears, the ESP32 ignores commands until none has come for 1 s, so let go of the controls before you drive again.
- **Battery.** `BATTERY` carries the INA219's pack voltage and current. We smooth the voltage over 10 s, divide it by `power.battery.cells`, and look up the charge on `power.battery.cell_curve`. `battery` then has the voltage, the current, the charge as `percentage` (0 to 1), charging or discharging from the sign of the current, and the health: overvoltage above the curve's top plus 0.05 V, dead below its bottom. The node logs a warning when a cell drops below `cell_low_v` (3.50 V) and an error below `cell_critical_v` (3.30 V). From then until the pack is charged `battery_lock` is true, and twist_mux then lets only teleop and the RC sticks drive. A pack below `cell_low_v` at the node's first reading starts locked too. Coming back up takes 0.05 V more, so it doesn't flap. The voltage sags while the motors pull current, so the charge reads low on a drive. The curve and both levels are proposed until iteration 1 measures the pack.
- **RC sticks.** `RC` becomes `cmd_vel/rc`, scaled to the profile's `max_speed` and `max_yaw_rate`. The frames only come while the transmitter's drive switch is on.
- **Health.** `HEALTH` becomes `diagnostics`: why the wheels are stopped, which wheels stalled or gave up, and which sensors give no readings. Look here first when the rover doesn't move. Each change is logged too.
- **Firmware.** `FIRMWARE` becomes one line on `firmware`, such as `0.1.0 (1a2b3c4d) on twinrover_v1_rA`, latched so a recording that starts later still gets it. The ESP32 sends it every 5 s, and we publish and log it only when it changes. The firmware itself is in [firmware/](../../../firmware/README.md).
- **Bad frames.** A frame with a bad CRC, a wrong length, an unknown type or another protocol version is counted and logged at most once a second, and the node keeps going. Gaps in the sequence numbers count as lost frames, and the node logs how many it lost, at most once a second.

## Tests

`test/test_base.py` runs without ROS: the protocol against the doc's tables and a hand-built frame, the stale-command rule, the skid-steer numbers from Unity's `DriveTests`, the battery model, and the link over UDP on localhost with a fake ESP32. The joint names are checked against the URDF and the Unity twin. The python-tests CI job and `colcon test` run it. In CI, `scripts/smoke_bringup.sh variants/chassis.yaml --base` also starts bringup with `base:=udp` beside `twinrover_base.fake_esp32`. It checks that `joint_states`, `wheel/odom`, `battery`, `imu/data`, `bumper` and `e_stop` come from the fake ESP32's frames, that tilt_guard reads the fake's level IMU and clears `tilt_lock`, that commands with an old stamp are dropped and fresh ones reach the fake as `WHEEL_CMD` frames, and that bringup refuses `joint_state_publisher:=true` with `base:=udp`.
