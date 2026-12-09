# twinrover_fleet

The fleet layer for iteration 6 ([issue 37](https://github.com/aic3/auto_rover/issues/37)). Contract 2.4 defines its two topics, both under `/fleet/`, so every rover and the base station share them.

| Node | Where | Reads | Publishes |
| --- | --- | --- | --- |
| `fleet_member` | On each rover, in its namespace. Bringup starts it with `navigation:=true` | Its own `map` → `base_footprint`, `/fleet/poses`, `navigate_to_pose/_action/status` | `/fleet/poses` at 2 Hz, `fleet/peers`, and `BLOCKED` on `/fleet/events` when Nav2 aborts a goal |
| `fleet_coordinator` | On the base station: `ros2 launch twinrover_fleet coordinator.launch.py` | `/fleet/poses`, `/fleet/events` | `LOST_CONTACT` after 3 s without a rover's pose, `BACK_IN_CONTACT` when they start again. It logs every event |

`fleet/peers` is a PointCloud2 in `map`: points every 5 cm around each other rover's footprint circle, for the rovers heard from in the last 2 s. Both Nav2 costmaps mark it as the `fleet` source of their obstacle layer, and the inflation layer keeps the rover clear of it. A rover that moves on leaves its old marks until this rover's lidar clears them, as with any obstacle.

The poses only line up once every rover's `map` is the same place. How the fleet shares a map is still open in `docs/iterations.md`.

The rules live in `twinrover_fleet/fleet.py`, so `test/test_fleet.py` checks them without ROS. Every number in `config/fleet.yaml` is proposed until two rovers drive together.
