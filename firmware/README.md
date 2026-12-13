# Firmware (ESP32-S3)

Real-time tier: motor PWM and PID, encoders, IMU, ToF imagers, bumper switches, RC receiver and the hardware e-stop. It talks to `twinrover_base` on the Pi with our own framed protocol over USB serial or Wi-Fi UDP ([docs/base-protocol.md](../docs/base-protocol.md), [ADR 0011](../docs/adr/0011-own-protocol-for-the-esp32-link.md)). The Pi applies the stale-command rule and the skid-steer math and sends wheel speeds. Work starts in iteration 1.

## Planned layout (ESP-IDF)

```
firmware/
  main/                    Wiring only: reads the board config, starts components
  components/
    motor_driver/          One component per device or function
    encoder/
    imu_bno085/
    tof_vl53l5cx/
    bumper/
    rc_receiver/
    safety/                Watchdog: stop the motors when wheel commands stop coming or the e-stop trips
    pi_link/               Frames to and from the Pi, from docs/base-protocol.md
  boards/
    twinrover_v1_rA.h      Pin map and hardware options for one electronics revision
  test/
```

## Rules

- **One device, one component.** Adding a sensor adds a component and a line in `main/`, not edits across the codebase.
- **Board revisions are files.** A new wiring layout is a new header in `boards/`, chosen at build time, so older rovers keep building.
- **Safety lives here, below everything else.** The watchdog and e-stop must work with the Pi off, Wi-Fi down, or a learned policy misbehaving.
- **Frames match the protocol doc.** If the firmware needs a new message, add its type to [docs/base-protocol.md](../docs/base-protocol.md) and to `twinrover_base` first, and the topic to [docs/ros2-contract.md](../docs/ros2-contract.md) if it's new.
- **Firmware version is sent** on startup, so every MCAP recording knows which firmware produced it. It needs a frame type, added with the firmware.
