# twinrover_fleet

The fleet layer for iteration 6 ([issue 37](https://github.com/aic3/auto_rover/issues/37)). Contract 2.4 defines its two topics, both under `/fleet/`, so every rover and the base station share them.

| Node | Where | Reads | Publishes |
| --- | --- | --- | --- |
| `fleet_member` | On each rover, in its namespace. Bringup starts it with `navigation:=true` | Its own `map` → `base_footprint`, `/fleet/poses`, `navigate_to_pose/_action/status` | `/fleet/poses` at 2 Hz, `fleet/peers`, and `BLOCKED` on `/fleet/events` when Nav2 aborts a goal that no newer goal preempted |
| `fleet_coordinator` | On the base station: `ros2 launch twinrover_fleet coordinator.launch.py` | `/fleet/poses`, `/fleet/events` | `LOST_CONTACT` after 3 s without a rover's pose, `BACK_IN_CONTACT` when they start again. It logs every event |

`fleet/peers` is a PointCloud2 in `map`: points every 5 cm around each other rover's footprint circle, for the rovers heard from in the last 2 s. It stays inside the rover's namespace and isn't part of the contract. Both Nav2 costmaps mark it as the `fleet` source of their obstacle layer, out to 3 m from the rover, and the inflation layer keeps the rover clear of it.

The obstacle layer keeps a mark until something clears it. The `fleet` source only marks, so a peer that moves on, or goes quiet for 2 s, leaves its old marks. This rover's lidar clears them when a ray that hits something crosses those cells, as with any obstacle. A ray that hits nothing reads +Inf and clears nothing, because the scan sources leave `inf_is_valid` false, so in open ground the marks stay until the behavior tree's clear-costmap recovery wipes them after a failed plan. We only mark peers within the lidar's 3 m raytrace range, so no mark is out of the lidar's reach. A layer that forgets old marks on its own is left for when two rovers drive together.

The poses only line up when every rover's `map` is the same place. So the rovers of a fleet localize in one saved map ([ADR 0010](../../../docs/adr/0010-one-saved-map-for-the-fleet.md)): start each one with `map:=` and `map_pose:=`, as the [workspace README](../../README.md#sharing-one-map) shows.

## Running the fleet on Zenoh

The fleet runs on `rmw_zenoh_cpp` ([issue 36](https://github.com/aic3/auto_rover/issues/36)), as `docs/design.md` plans. Every host runs one Zenoh router before its ROS nodes start. A host's nodes connect to their own router on `tcp/localhost:7447`, and each rover's router connects to the base station's, so nothing depends on DDS multicast over Wi-Fi.

On the base station:

```bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='scouting/gossip/autoconnect={"router":[],"peer":["peer"]}'
ros2 launch twinrover_fleet router.launch.py
ros2 launch twinrover_fleet coordinator.launch.py
```

On each rover, with `base.local` standing for the base station's name or address:

```bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='scouting/gossip/autoconnect={"router":[],"peer":["peer"]}'
ros2 launch twinrover_fleet router.launch.py connect:=tcp/base.local:7447
ros2 launch twinrover_bringup bringup.launch.py profile:=<profile> navigation:=true
```

Set both variables in every shell that runs a ROS command, `ros2 topic` included. The override is `twinrover_fleet.zenoh.NODE_OVERRIDE`. It's a guard. rmw_zenoh's nodes autoconnect to routers that gossip names, and while zenoh's routing code suggests a router keeps its own nodes apart from other routers, we haven't seen that on two machines. With the override, a node never dials another host's router, whatever gossip says. It still connects to its own router and to the other nodes on its host. `router.launch.py` keeps the override and adds its own `listen` and `connect`. `listen` and `connect` take comma-separated endpoints, and a bare host means `tcp/HOST:7447`. `twinrover_fleet/zenoh.py` checks them and builds the router's `ZENOH_CONFIG_OVERRIDE`. Each rover's topics stay under its profile's namespace, so the rovers' topics never collide.

`scripts/smoke_zenoh.sh` runs the bringup smoke test with the launched nodes on one router, with the override above, and every check in Zenoh client mode on a second router that the first connects to. A client talks only to the router it names, so the checks can only pass through the link between the routers. It first checks that a client with no router fails, which shows that `ros2` runs on `rmw_zenoh_cpp`. CI runs it for `twinrover_v1.yaml` with Nav2. We haven't run two routers over Wi-Fi yet, so the router layout is proposed until the second rover drives.

## Tests

The rules live in `twinrover_fleet/fleet.py`, so `test/test_fleet.py` checks them without ROS. `test/test_zenoh.py` checks the router settings. Every number in `config/fleet.yaml` is proposed until two rovers drive together.
