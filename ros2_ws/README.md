# ROS 2 workspace

Target: ROS 2 Lyrical Luth (LTS) on Ubuntu 26.04, on the Raspberry Pi 5 and the development PC.

```bash
cd ros2_ws
rosdep install --from-paths src --ignore-src -y
colcon build --symlink-install
source install/setup.bash
ros2 launch twinrover_bringup bringup.launch.py joint_state_publisher:=true
```

Add `navigation:=true` to also start slam_toolbox and Nav2. It needs a profile with a lidar and a scan from the sim or the LD19. Add `use_sim_time:=true` when you run against the Unity sim or a replay, so every node follows `/clock`.

## Packages

| Package | Holds | Since |
| --- | --- | --- |
| `twinrover_description` | Robot profiles (single source of truth), URDF built from them, profile loader | Iteration 0 |
| `twinrover_bringup` | Launch files; config layered as `base/` then `env/<environment>/` | Iteration 0 |
| `twinrover_interfaces` | Custom messages (only where no standard message fits) | Iteration 0 |
| `twinrover_eval` | Seeded test courses, the gate runner and gate scoring ([README](src/twinrover_eval/README.md)) | Iteration 0 |
| `twinrover_navigation` | The collision monitor (`cmd_vel_mux` in, `cmd_vel` out), slam_toolbox and Nav2 (out on `cmd_vel/nav`). The footprint, scan topic and speed caps come from the profile | Iteration 0 |
| `twinrover_fleet` | Each rover's `fleet_member` (its pose on `/fleet/poses`, the other rovers on `fleet/peers` for its costmaps, and "blocked" on `/fleet/events`), and the base station's `fleet_coordinator` ([README](src/twinrover_fleet/README.md)) | Iteration 6 |

## Planned packages

Create each when its iteration starts, with the `twinrover_` prefix, so the layout stays predictable.

| Package | Purpose | Iteration |
| --- | --- | --- |
| `twinrover_base` | micro-ROS agent launch, joint_states, battery, safety watchdog glue | 1 |
| `twinrover_drivers` | Lidar driver config, ToF grid adapters, masked-angle filter | 2–3 |
| `twinrover_sim_bridge` | ROS-TCP-Endpoint launch and Unity mode switching (Sim, Shadow, Hybrid, Replay) | 0–2 |
| `twinrover_voice` | Wake word, speech-to-text, intent grammar, TTS, earcons | 4 |
| `twinrover_teleop` | Gamepad and web teleop, mode service | 4 |
| `twinrover_policy` | ONNX policy runtime node | 5 |
| `twinrover_gnss` | GNSS driver config, global EKF, navsat_transform | GNSS add-on |

## Profiles

Profiles live in `src/twinrover_description/profiles/`. Validate them all:

```bash
PYTHONPATH=src/twinrover_description python3 -m twinrover_description.profile --check src/twinrover_description/profiles
```

Every launch file takes `profile:=<path>`, so a new variant needs no code changes.

## Tests

`colcon test` runs the profile, course and gate tests. Without a ROS install, you can run them with plain pytest:

```bash
PYTHONPATH=src/twinrover_description:src/twinrover_eval:src/twinrover_navigation:src/twinrover_fleet pytest -q src/twinrover_description/test src/twinrover_eval/test src/twinrover_navigation/test src/twinrover_fleet/test
```

To check that bringup starts for a profile, source the workspace and run `scripts/smoke_bringup.sh <profile>`. It reads the namespace from the profile, and CI runs it for every buildable profile. Add `--navigation` to also check that slam_toolbox and Nav2 configure, and `--sim-time` to run on a stand-in `/clock` and check that the nodes follow it. CI runs `twinrover_v1.yaml` with `--navigation`, and `variants/scout.yaml` with `--navigation --sim-time`. `scripts/smoke_zenoh.sh` runs the same test on `rmw_zenoh_cpp`, with the launched nodes on one Zenoh router and the checks, as Zenoh clients, on a second router connected to it (see the [fleet README](src/twinrover_fleet/README.md)). The smoke test also checks that `/<namespace>/tf` has a publisher, and that nothing uses the global `/tf` or a TF topic nested under the rover, such as a costmap's `/<namespace>/global_costmap/tf`.

### Looking at one rover's TF

Each rover's TF is on `/<namespace>/tf` and `/<namespace>/tf_static` ([ADR 0006](../docs/adr/0006-per-rover-tf-topics.md)), and our launch files remap every node to it with `twinrover_description.launch_args.TF_REMAPS`. Tools read the global `/tf` by default, so give them the same remaps:

```bash
ros2 run tf2_ros tf2_echo odom base_link --ros-args -r __ns:=/rover_1 -r /tf:=tf -r /tf_static:=tf_static
```

```bash
rviz2 --ros-args -r __ns:=/rover_1 -r /tf:=tf -r /tf_static:=tf_static
```

A node you start by hand without the remaps listens on the empty `/tf`, and it reports that the frame doesn't exist.

To see the rover's model, add `rviz:=true` to the description launch. It opens RViz in the rover's namespace with the remaps and `rviz/description.rviz`, which shows the model and TF with `base_link` as the fixed frame:

```bash
ros2 launch twinrover_description description.launch.py rviz:=true
```

Bringup takes `rviz:=true` too. Under WSL 2, RViz crashes at start on Wayland with `RenderingAPIException: Invalid parentWindowHandle`, so the launch runs it on X11 (`QT_QPA_PLATFORM=xcb`) unless you've set `QT_QPA_PLATFORM` yourself. Set the same variable when you start `rviz2` by hand.

### Driving one rover by hand

Velocity commands are `geometry_msgs/TwistStamped` ([ADR 0007](../docs/adr/0007-stamped-velocity-commands.md)), so tell the keyboard teleop to stamp them in `base_footprint`, and publish to the teleop input. This is for the sim, so it runs on sim time. On a real rover, leave out `use_sim_time` and sync your clock with the Pi first:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r __ns:=/rover_1 -r cmd_vel:=cmd_vel/teleop -p stamped:=true -p frame_id:=base_footprint -p use_sim_time:=true
```

twist_mux gives teleop the highest priority, and the collision monitor still stops the rover short of obstacles.
