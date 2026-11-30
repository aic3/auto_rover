# 0004. No GNSS in v1; RTK GNSS is an optional add-on

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

We had planned to add GNSS in iteration 7 so the rover could navigate outdoors with RTK positioning. It's the most expensive single part, at about $250 plus a correction service. The first rovers will run indoors and in yards with walls, fences or buildings within lidar range, and slam_toolbox can localize there without GNSS.

## Decision

The v1 platform won't have GNSS. Indoors and outdoors, the rover localizes with slam_toolbox and the local EKF, which fuses wheel odometry and the IMU. RTK GNSS becomes an optional add-on that we fit only when a rover needs to work in open areas.

We're keeping the hooks for it in place. The `gnss` profile entry stays (disabled), the `gnss/fix` topic stays reserved in the contract, part P16 keeps its ID, and the electronics plate (P19) keeps room for the board. Adding GNSS later won't need a redesign.

## Consequences

- Each rover costs about $250 less, and iteration 7 doesn't need any new sensors.
- The iteration 7 gate is now a mapped outdoor course on lidar SLAM. Open fields, where nothing is within about 12 m of the rover, are out of scope until the add-on.
- The `twinrover_gnss` package and the Unity GNSS twin wait for the add-on.
