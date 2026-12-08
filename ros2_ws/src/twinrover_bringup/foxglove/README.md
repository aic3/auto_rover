# Foxglove layout

`twinrover.json` is a [Foxglove](https://foxglove.dev) layout for one rover, `rover_1`. It works the same on a live rover, the Unity sim and a recording.

| Panel | Shows |
| --- | --- |
| 3D | The map, the lidar scan colored by range, Nav2's plan, the rover model, ground truth (sim only) and the collision monitor's points. It follows `base_footprint`. Its pose tool sends a Nav2 goal on `goal_pose` |
| Forward speed | Nav2's command, the command after twist_mux and the collision monitor, and the EKF's speed, in m/s |
| Yaw rate | The same three, plus the IMU, in rad/s. A turn in place that doesn't start shows as a command with no IMU rate |
| Bumper, e-stop | The latest `bumper` and `e_stop` messages |
| Nav2 feedback | `navigate_to_pose` feedback: distance left, recoveries, time so far |

## Live

```bash
ros2 launch twinrover_bringup bringup.launch.py navigation:=true foxglove:=true
```

`foxglove:=true` starts `foxglove_bridge` on port 8765. It isn't a dependency of `twinrover_bringup`, because we haven't confirmed a Lyrical release of it, so install it first: `sudo apt install ros-lyrical-foxglove-bridge`, or build it from [source](https://github.com/foxglove/foxglove-sdk) in `ros2_ws/src` if apt doesn't have it. In Foxglove, open a connection to `ws://<pi or pc>:8765`, then use Layouts > Import from file and pick `twinrover.json`.

## Recordings

```bash
ros2 launch twinrover_bringup bringup.launch.py navigation:=true record:=true
```

`record:=true` writes an MCAP file under `~/twinrover_bags/<profile>_<start time>/`, with the topics in `record/record.yaml`. Open the folder's `.mcap` file in Foxglove with the same layout. `ros2 bag info <folder>` lists the metadata the recording carries in `custom_data`: the git commit and whether the checkout had changes, the profile's name, file and SHA-256, the namespace, iteration and environment, the contract version, and whether it came from the sim or the rover. The firmware version joins it once the firmware publishes one (iteration 1).

## Other rovers

Every topic in the layout starts with `/rover_1/`. For another rover, replace that prefix in a copy of the file, or edit the panels' topics in Foxglove.

## Not checked yet

- Each rover's TF is on `/rover_1/tf` and `/rover_1/tf_static`, not `/tf` ([ADR 0006](../../../../docs/adr/0006-per-rover-tf-topics.md)). We expect Foxglove to read transforms from any topic with the `tf2_msgs/msg/TFMessage` schema, but nobody has opened this layout in Foxglove yet. If the 3D panel shows "missing transform", that's the first thing to check.
