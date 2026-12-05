# Firmware (ESP32-S3)

Real-time tier: motor PWM and PID, encoders, IMU, ToF imagers, bumper switches, RC receiver and the hardware e-stop. It talks to ROS 2 through micro-ROS (serial or Wi-Fi UDP), following the pattern used by [linorobot2_hardware](https://github.com/hippo5329/linorobot2_hardware/wiki). Work starts in iteration 1.

## Planned layout (ESP-IDF + micro-ROS component)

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
    safety/                Watchdog: stop motors when cmd_vel goes stale or e-stop trips; drop late commands by their stamp (ADR 0007)
    microros_bridge/       Topic names and QoS from docs/ros2-contract.md
  boards/
    twinrover_v1_rA.h      Pin map and hardware options for one electronics revision
  test/
```

## Rules

- **One device, one component.** Adding a sensor adds a component and a line in `main/`, not edits across the codebase.
- **Board revisions are files.** A new wiring layout is a new header in `boards/`, chosen at build time, so older rovers keep building.
- **Safety lives here, below everything else.** The watchdog and e-stop must work with the Pi off, Wi-Fi down, or a learned policy misbehaving.
- **Topic names match the contract.** If firmware needs a new topic, change [docs/ros2-contract.md](../docs/ros2-contract.md) first.
- **Firmware version is published** on startup, so every MCAP recording knows which firmware produced it.
