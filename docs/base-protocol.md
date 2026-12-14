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
- **Serial:** 921600 baud, 8N1, on the ESP32-S3's USB port, `/dev/ttyACM0` on the Pi.
- **UDP:** the Pi listens on port 8888. The ESP32 sends its frames there, one or more whole frames per datagram. The Pi talks to the first address that sends it a good frame, and keeps it until that address has been silent for 1 s (`link_timeout_s`), so a second sender can't take over a live link and an ESP32 that restarts on a new port is found again. So only the ESP32 needs to know the other's address.

## Types

| Type | Name | Direction | Body | Rate |
| --- | --- | --- | --- | --- |
| 0x01 | `WHEEL_STATE` | ESP32 to Pi | 4 x f32 wheel angle (rad), then 4 x f32 wheel speed (rad/s), in the order front left, front right, rear left, rear right. Forward is positive on both sides | 50 Hz, proposed |
| 0x02 | `BATTERY` | ESP32 to Pi | f32 pack voltage (V), f32 pack current (A, negative while discharging), from the INA219 | 2 Hz, proposed |
| 0x81 | `WHEEL_CMD` | Pi to ESP32 | f32 left wheel speed, f32 right wheel speed (rad/s, forward positive). Both wheels on a side get the same speed | Each `cmd_vel` the Pi uses, about 20 Hz from Nav2 |

The Pi publishes `WHEEL_STATE` as `joint_states` with the URDF's joint names (`front_left_wheel_joint` and so on) and `BATTERY` as `battery`, both stamped when the frame arrives. We add a type for each sensor the firmware gains (IMU, ToF, bumper, e-stop), with its iteration, and bump the version only for a change an old reader would misread.

## What each end does

- **The Pi** applies the stale-command rule of [ADR 0007](adr/0007-stamped-velocity-commands.md) on the ROS clock, then turns the command into wheel speeds with the profile's `track`, `wheel_radius`, `max_speed`, `max_yaw_rate` and `max_wheel_speed`. A command that asks one wheel for more than `max_wheel_speed` slows both by the same factor, as in the Unity drive twin. When `base_bridge` stops, it sends a last `WHEEL_CMD` of 0 and 0.
- **The ESP32** runs the wheel PID on `WHEEL_CMD` and stops the motors when no good `WHEEL_CMD` has come for `drive.cmd_timeout_s` (proposed 0.5 s). It needs no ROS clock and no profile values for driving.
