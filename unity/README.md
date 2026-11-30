# Unity simulator and digital twin

Unity 6 LTS. One project serves four modes: **Sim** (twins feed ROS 2, Unity physics moves the rover), **Shadow** (mirror a live rover), **Hybrid** (real rover, virtual obstacles injected into `/scan`) and **Replay** (play back MCAP recordings). Work starts in iteration 0.

## Planned layout

```
unity/
  TwinRoverSim/                     The Unity project (scenes, settings)
  Packages/
    com.twinrover.sim/              Reusable code as a local UPM package
      Runtime/
        Bridge/                     IRosBridge interface + ROS-TCP-Connector implementation
        Robot/                      Profile loader, URDF import glue, skid-steer drive model
        Sensors/                    One twin per sensor type: Lidar2D, TofImager, Imu, Encoder, plus Gnss for the add-on
        Modes/                      Sim, Shadow, Hybrid, Replay
        World/                      Seeded procedural world generator
        Fleet/                      Spawn N rovers from profiles
      Tests/
```

## Dependencies

- [ROS-TCP-Connector](https://github.com/unity-technologies/ros-tcp-connector) and URDF Importer from the [Unity Robotics Hub](https://github.com/Unity-Technologies/Unity-Robotics-Hub).
- ML-Agents 4.x (Unity 6000.0 or later) for training in iteration 5.

## Rules that keep it changeable

- **Bridge behind an interface.** ROS-TCP-Connector is in maintenance mode, so all ROS traffic goes through `IRosBridge`. Swapping to another bridge touches one folder.
- **Twins read the profile.** Each sensor twin takes its rate, range, field of view and noise from the robot profile's `sensors.<name>.params`, so a new rover or sensor setting needs no code change.
- **One twin per sensor type**, matched to the `type` values in the profile. Adding a type means one new twin class.
- **Coordinate conversion in one place:** Unity is Y-up and left-handed; convert with ROS-TCP-Connector's `To<FLU>()` helpers inside the bridge only.
- **Seeded worlds**, so any failure can be replayed exactly.
- **Headless smoke test** in CI once the project exists: load a world, drive a short Nav2 route, check for no collisions.
