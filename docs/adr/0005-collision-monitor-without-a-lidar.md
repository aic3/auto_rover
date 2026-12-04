# 0005. The collision monitor passes commands through on a rover with no lidar

- **Status:** Accepted (by the repo owner on 2026-12-04)
- **Date:** 2026-12-04

## Context

The Nav2 collision monitor is the last step before the drive: twist_mux publishes `cmd_vel_mux`, and the monitor turns it into `cmd_vel`. It's in bringup from iteration 0, so every command source goes through it, in the sim and on the rover.

Its only obstacle source is the lidar scan. When the scan is missing, or older than `source_timeout` (1.0 s), it publishes a stop for every command. That's the right default for a rover that has a lidar.

The iteration-1 rover doesn't have one. It's a rolling chassis with the ESP32, the RC receiver and the e-stop, and the LD19 and the Pi 5 arrive in iteration 2. With the scan source on, nothing could drive it through ROS: not teleop, and not the odometry square in its gate.

## Decision

A profile says whether the rover has a lidar. If it has no enabled `lidar_2d` sensor, `twinrover_navigation/params.py` turns off the collision monitor's scan source and logs a warning. The monitor stays in the chain and passes commands through, so the topics and the launch files don't change between iterations.

On such a rover, safety comes from the layers below ROS: the ESP32 watchdog stops the motors when `cmd_vel` goes stale, and the RC e-stop works even if Wi-Fi drops. The iteration-1 gate measures the e-stop (under 0.5 s).

A rover whose profile enables the lidar keeps the fail-safe behavior. If the scan stops, so does the rover.

## Consequences

- The iteration-1 rover runs the `variants/chassis.yaml` profile, which sets `sensors.lidar.enabled: false`. CI smoke-tests it, so the pass-through path runs on every push. When the LD19 is fitted in iteration 2, the rover must switch back to `twinrover_v1.yaml`. Forgetting that leaves it with no obstacle stops, so the iteration-2 checklist says to switch.
- A profile can't turn off the collision monitor by accident with a typo in the lidar topic. The scan source is on whenever a lidar is enabled, and a wrong topic means no scan, which stops the rover.
- Iteration 3 adds the ToF imagers as a second source. Then this decision should be revisited: a rover with ToF but no lidar would still have near-field stops.
