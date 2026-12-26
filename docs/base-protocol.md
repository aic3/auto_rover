# ESP32 link protocol

**Version 1.** How the ESP32 firmware and `twinrover_base` on the Pi talk, over USB serial or Wi-Fi UDP ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md)). The Pi turns these frames into the contract's topics, so nothing else in ROS sees this protocol. `ros2_ws/src/twinrover_base/twinrover_base/protocol.py` is the reference code, and its tests check this page's tables.

## Frames

Every frame is the same on both transports:

```
COBS( version u8 | type u8 | seq u16 | body | crc16 u16 ) 0x00
```

- **Byte order:** little-endian. Floats are IEEE 754 `f32`.
- **version:** 1. A reader drops a frame with any other version.
- **type:** one of the types below. A reader drops a type it doesn't know and counts it.
- **seq:** each sender counts its own frames from 0, wrapping at 65536. The reader counts the gaps as lost frames.
- **crc16:** CRC-16/CCITT-FALSE (polynomial 0x1021, initial value 0xFFFF, no reflection, no final XOR) over version, type, seq and body. The check value for the ASCII bytes `123456789` is 0x29B1.
- **COBS** (consistent overhead byte stuffing) removes every zero byte from the frame, so one 0x00 ends it. A reader that starts in the middle of a stream drops bytes up to the next 0x00 and is then in step. Before COBS, a frame is at most 256 bytes.
- **Serial:** 921600 baud, 8N1, on the ESP32-S3's USB port, `/dev/twinrover-esp32` on a Pi set up with [deploy/pi](../deploy/pi/README.md) and `/dev/ttyACM0` elsewhere.
- **UDP:** the Pi listens on port 8888. The ESP32 sends its frames there, one or more whole frames per datagram. The Pi talks to the first address that sends it a good frame, and keeps it until that address has been silent for 1 s (`link_timeout_s`), so a second sender can't take over a live link and an ESP32 that restarts on a new port is found again. So only the ESP32 needs to know the other's address.

## Types

| Type | Name | Direction | Body | Rate |
| --- | --- | --- | --- | --- |
| 0x01 | `WHEEL_STATE` | ESP32 to Pi | 4 x f32 wheel angle (rad), then 4 x f32 wheel speed (rad/s), in the order front left, front right, rear left, rear right. Forward is positive on both sides | 50 Hz, proposed |
| 0x02 | `BATTERY` | ESP32 to Pi | f32 pack voltage (V), f32 pack current (A, negative while discharging), from the INA219 | 2 Hz, proposed |
| 0x03 | `IMU` | ESP32 to Pi | f32 quaternion x, y, z, w (the BNO085's orientation), then 3 x f32 angular velocity (rad/s), then 3 x f32 specific force (m/s², gravity included, so +9.81 on z at rest), all in the IMU's frame | 100 Hz, the profile's `rate_hz` |
| 0x04 | `STATUS` | ESP32 to Pi | u8 flags, in the table below | 20 Hz, the bumper's `rate_hz`, and at once when a flag changes |
| 0x05 | `FIRMWARE` | ESP32 to Pi | u8 major, u8 minor, u8 patch version, then the git commit it was built from (12 bytes) and the board header's name (16 bytes), both ASCII padded with zero bytes | At startup and every 5 s, so a Pi or a recording that starts later still gets it |
| 0x06 | `HEALTH` | ESP32 to Pi | u8 reason, u8 stalled wheels, u8 wheels that gave up, u8 missing sensors, u16 stalls since startup, u16 sensor restarts since startup, explained below | 1 Hz, and at once when anything in it changes |
| 0x07 | `RC` | ESP32 to Pi | u8 on, then f32 forward and f32 turn, each -1 to 1, forward and left positive: the RC transmitter's sticks | 20 Hz while the drive switch is on, and once with on = 0 when it goes off. After an e-stop, centered sticks aren't sent until the wheels may turn, so letting go counts as the pause |
| 0x81 | `WHEEL_CMD` | Pi to ESP32 | f32 left wheel speed, f32 right wheel speed (rad/s, forward positive). Both wheels on a side get the same speed | Each `cmd_vel` the Pi uses, about 20 Hz from Nav2 |

## STATUS flags

| Bit | Name | Set while |
| --- | --- | --- |
| 0x01 | `BUMPER_LEFT` | the left bumper microswitch is pressed |
| 0x02 | `BUMPER_RIGHT` | the right bumper microswitch is pressed |
| 0x04 | `E_STOP_BUTTON` | the hardware e-stop is pressed |
| 0x08 | `E_STOP_RC` | the RC transmitter's e-stop switch is on, or the RC link is lost |

A reader ignores bits it doesn't know, so we can add flags without a version bump.

## HEALTH

The reason says why the wheels are stopped, or that they aren't:

| Reason | Means |
| --- | --- |
| 0 | driving |
| 1 | no wheel command yet |
| 2 | wheel commands stopped |
| 3 | e-stop button |
| 4 | RC e-stop or RC link lost |
| 5 | e-stop cleared, waiting for the wheel commands to stop |
| 6 | battery nearly empty |
| 7 | a wheel stalled |

The two wheel bytes have bit 0x01 for the front left wheel, 0x02 front right, 0x04 rear left and 0x08 rear right. A wheel that gave up has stalled three times in a row and stays braked until the commands stop. In the missing sensors, 0x01 is the IMU and 0x02 the battery monitor. We add new reasons at the end, and a reader shows one it doesn't know by its number. A Pi from before this frame counts it as a bad frame and logs it, so update the Pi before the ESP32.

## Topics

The Pi stamps each message when its frame arrives.

| Frame | Topic | How |
| --- | --- | --- |
| `WHEEL_STATE` | `joint_states` | The URDF's joint names (`front_left_wheel_joint` and so on), with the angles and speeds as sent |
| `WHEEL_STATE` | `wheel/odom` | Each side moves the mean of its two wheels, as in the Unity encoder twin. The pose integrates the angle changes, each taken nearest what the wheel speeds predict, so lost frames don't alias it. The twist comes from the wheel speeds. Frame `odom`, child `base_footprint`, with the Unity twin's proposed covariances |
| `BATTERY` | `battery`, `battery_lock` | The charge from the profile's `power.battery`. The lock goes on below `cell_critical_v` and off above `cell_low_v`. A pack under `cell_low_v` at the first reading starts locked |
| `IMU` | `imu/data` | Frame `<name>_link` of the profile's IMU sensor, covariances from its `*_std` params, sensor-data QoS. A frame with a zero or non-finite quaternion is dropped, since contract 2.3 requires the orientation |
| `STATUS` | `bumper`, `e_stop` | `bumper` is true while either bumper bit is set, and `e_stop` while either e-stop bit is |
| `FIRMWARE` | `firmware` | One line, such as `0.1.0 (1a2b3c4d) on twinrover_v1_rA`, published when it changes, latched (transient local), and logged |
| `HEALTH` | `diagnostics` | Two statuses, the drive and the sensors, each with a level, a message in plain words and the counts. Changes are logged. When frames stop coming, both are published once as stale |
| `RC` | `cmd_vel/rc` | The sticks times the profile's `max_speed` and `max_yaw_rate`. They go through twist_mux, ahead of every other source, and the collision monitor |

We add a type for each sensor the firmware gains, such as the ToF imagers in iteration 3, and bump the version only for a change an old reader would misread.

## What each end does

- **The Pi** applies the stale-command rule of [ADR 0007](adr/0007-stamped-velocity-commands.md) on the ROS clock, then turns the command into wheel speeds with the profile's `track`, `wheel_radius`, `max_speed`, `max_yaw_rate` and `max_wheel_speed`. A command that asks one wheel for more than `max_wheel_speed` slows both by the same factor, as in the Unity drive twin. When `base_bridge` stops, it sends a last `WHEEL_CMD` of 0 and 0.
- **The ESP32** runs the wheel PID on `WHEEL_CMD` and stops the motors when no good `WHEEL_CMD` has come for `drive.cmd_timeout_s` (proposed 0.5 s). That key is in the profile, and the Unity drive twin stops at the same age. It also stops them while either e-stop is on, and after an e-stop clears it ignores every `WHEEL_CMD` until none has come for 1 s (proposed). So a source that kept sending through the stop can't restart the rover. It also stops them when the pack stays under the profile's `cell_cutoff_v` for 5 s, and after a wheel stalls. Commands lost for 1 s on a poor Wi-Fi link look the same as a pause, which is one reason to use serial on the rover. It needs no ROS clock and no profile values for driving. [firmware/README.md](../firmware/README.md) has the details.
- **On serial**, the ESP32 sends a lone 0x00 when the link starts, so a reader that saw the ROM's boot text drops it and is in step for the first frame.
