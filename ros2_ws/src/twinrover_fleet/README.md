# twinrover_fleet

The fleet layer for iteration 6 ([issue 37](https://github.com/aic3/auto_rover/issues/37)). Contract 2.4 defines its two topics, both under `/fleet/`, so every rover and the base station share them.

| Node | Where | Reads | Publishes |
| --- | --- | --- | --- |
| `fleet_member` | On each rover, in its namespace. Bringup starts it with `navigation:=true` | Its own `map` → `base_footprint`, `/fleet/poses`, `navigate_to_pose/_action/status` | `/fleet/poses` at 2 Hz, `fleet/peers`, and `BLOCKED` on `/fleet/events` when Nav2 aborts a goal that no newer goal preempted |
| `fleet_coordinator` | On the base station: `ros2 launch twinrover_fleet coordinator.launch.py` | `/fleet/poses`, `/fleet/events` | `LOST_CONTACT` after 3 s without a rover's pose, `BACK_IN_CONTACT` when they start again. It logs every event |

`fleet/peers` is a PointCloud2 in `map`: points every 5 cm around each other rover's footprint circle, for the rovers heard from in the last 2 s. It stays inside the rover's namespace and isn't part of the contract. Both Nav2 costmaps mark it as the `fleet` source of their obstacle layer, out to 3 m from the rover, and the inflation layer keeps the rover clear of it.

The obstacle layer keeps a mark until something clears it. The `fleet` source only marks, so a peer that moves on, or goes quiet for 2 s, leaves its old marks. This rover's lidar clears them when a ray that hits something crosses those cells, as with any obstacle. A ray that hits nothing reads +Inf and clears nothing, because the scan sources leave `inf_is_valid` false, so in open ground the marks stay until the behavior tree's clear-costmap recovery wipes them after a failed plan. We only mark peers within the lidar's 3 m raytrace range, so no mark is out of the lidar's reach. A layer that forgets old marks on its own is left for when two rovers drive together.

The poses only line up once every rover's `map` is the same place. How the fleet shares a map is still open in `docs/iterations.md`.

The rules live in `twinrover_fleet/fleet.py`, so `test/test_fleet.py` checks them without ROS. Every number in `config/fleet.yaml` is proposed until two rovers drive together.
