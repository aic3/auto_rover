# 0004. No GNSS in v1; RTK GNSS is an optional add-on

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

GNSS was planned for iteration 7, so a rover could run outdoors on RTK positioning. It is the most expensive single part (about $250 plus a correction service), and the first rovers will work indoors and in yards with walls, fences or buildings in lidar range, where slam_toolbox localizes without it.

## Decision

The v1 platform has no GNSS. Indoors and outdoors, the rover localizes with slam_toolbox and the local EKF (wheel odometry + IMU). RTK GNSS becomes an optional add-on, fitted only when a rover must work in open areas. The `gnss` profile entry stays (disabled), the `gnss/fix` contract topic stays reserved, part P16 keeps its ID, and P19 keeps space for the board, so adding it later needs no redesign.

## Consequences

- Rover cost drops by about $250; iteration 7 needs no new sensors.
- Iteration 7's gate becomes a mapped outdoor course on lidar SLAM. Open fields, where nothing is within about 12 m, are out of scope until the add-on.
- `twinrover_gnss` and the Unity GNSS twin are deferred to the add-on.
