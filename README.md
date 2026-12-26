# auto_rover — TwinRover

A 3D-printed autonomous rover and its Unity digital twin, driven by the same ROS 2 software.

The rover navigates with a 2D lidar, two 8×8 time-of-flight imagers, an IMU and wheel encoders. Unity models those exact sensors, so navigation and AI policies are developed in simulation first and then moved to the real vehicle unchanged. The same Unity project also runs in reverse: it subscribes to a live rover, or a recorded run, and renders it as a digital twin for research and debugging.

**Status:** Iteration 0 (sim first). Nothing is built yet; this repo holds the design and a starter layout.

## Goals

1. A rover whose structural and mechanical parts are all printable on a 220 × 220 mm bed. Motors, electronics, bearings and fasteners are bought.
2. A Unity world with sensor twins matched to the real sensors' datasheets, used to develop and train navigation.
3. One ROS 2 message contract for sim, real and replay, so code never knows which it is talking to.
4. A live and replay visualizer that turns rover data into a 3D scene for R&D.
5. A fleet: several rover variants sharing one world. Each can run autonomously, take remote control, respond to voice and talk back.

## The rover (v1, proposed)

| | |
| --- | --- |
| Size | 240 × 238 × 166 mm, under 3.5 kg |
| Drive | 4WD skid-steer, Ø 100 mm TPU lug tires, motor pods nested in dished hubs, 40 mm clearance |
| Body | Sealed tub, lid doubles as sensor deck, latched printed shell, fenders, light pipe |
| Sensors | LDROBOT LD19 2D lidar, 2 × ST VL53L5CX 8×8 ToF, 9-axis IMU, wheel encoders, bumper switches. GNSS isn't in v1, but an RTK GNSS add-on can be fitted later for open outdoor areas |
| Compute | ESP32-S3 (real-time, linked to the Pi over serial or Wi-Fi, [ADR 0011](docs/adr/0011-own-protocol-for-the-esp32-link.md)) + Raspberry Pi 5 (ROS 2 Lyrical, Nav2, voice, policy) |
| Materials | Every part in PLA for now, printed on a Prusa i3 MK3S ([ADR 0009](docs/adr/0009-pla-for-every-part-for-now.md)). Later: TPU for tires, bumper and seals, ASA for iteration 7 (outdoor) |

All dimensions are proposals until the CAD is done.

## Iteration plan

Each iteration adds one capability with the sensors it needs, updates the Unity twin, and ends at a measured gate. Details, buy lists and costs are in [docs/iterations.md](docs/iterations.md).

| # | Iteration | Gate (proposed) |
| --- | --- | --- |
| 0 | Sim first | Nav2 finishes the seeded sim courses with no collisions |
| 1 | Rolling chassis | Odometry error under 5% on a 5 m square; e-stop halts in under 0.5 s |
| 2 | Lidar autonomy | Maps a room and reaches 10 goals; the same config passes in sim |
| 3 | Near-field safety | Stops for low objects and drop-offs the lidar cannot see |
| 4 | Voice, remote, shell | "Stop" acts in under 1 s; 9 of 10 commands understood in a quiet room |
| 5 | Learned policy | Beats the Nav2 baseline in sim and on the rover |
| 6 | Second rover, fleet | Two rovers share one map and pass each other without contact |
| 7 | Outdoor | Drives a mapped outdoor course on lidar SLAM and passes the splash test |

## Repository layout

```
docs/
  design.md, iterations.md, ros2-contract.md, parts.md, bom.md
  adr/                    Decision records; add one for anything hard to reverse
  design-boards/          Design canvas sources (general arrangement, exploded view, joints…)
ros2_ws/src/
  twinrover_description/
    profiles/             Robot profiles: the single source of truth for every rover
      base.yaml             Common core
      twinrover_v1.yaml     First rover (extends base)
      variants/             Fleet variants (extend a rover, override only differences)
    urdf/                 URDF generated from a profile; sensors are plug-in frames
  twinrover_bringup/      Launch files; config layered base/ → env/<indoor|outdoor>/
  twinrover_interfaces/   Custom messages (only where no standard one fits)
cad/                      Parametric CAD per part ID and revision        — from iteration 1
firmware/                 ESP32-S3, one component per device             — from iteration 1
deploy/pi/                Setup for the rover's Pi: start on power-up, shutdown, clock, USB names
unity/                    Unity 6 project + reusable sim package         — from iteration 0
training/                 ML-Agents configs, experiments, ONNX exports   — from iteration 5
.github/                  CI (profile + URDF checks), PR and issue templates
```

## Built to grow

The layout is set up so new rovers, sensors, parts and iterations slot in without rework. [CONTRIBUTING.md](CONTRIBUTING.md) has a step-by-step recipe for each.

- **New rover variant:** one profile file that `extends` an existing rover; every launch file takes `profile:=`.
- **New sensor:** a profile entry, plus one URDF macro, one Unity twin and one firmware component if it's a new type.
- **New printed part:** the next free part ID, with letter revisions for changes. IDs are never reused.
- **Interface changes:** the [ROS 2 contract](docs/ros2-contract.md) is versioned, and breaking changes need an ADR.
- **New environment:** a config overlay folder; the base config is untouched.
- **Planned ROS packages:** listed in [ros2_ws/README.md](ros2_ws/README.md) with the iteration that creates them.

## Key documents

- [Design](docs/design.md): architecture, hardware, software, indoor/outdoor, fleet and voice, best practices, risks, sources
- [Iteration plan](docs/iterations.md): what to print, buy and build in each iteration, with gates
- [ROS 2 contract](docs/ros2-contract.md): the topics, frames and units shared by sim, rover and replay
- [Printed parts and joints](docs/parts.md): P01–P23 and joints A–K
- [Bill of materials](docs/bom.md)
- [Design boards](docs/design-boards/): general arrangement, exterior, exploded view, joints, print plan

Originals: [design doc](https://claude.ai/artifact/1gPW3DDNV9jkyFDWsPH9v6) and [design canvas](https://claude.ai/artifact/9YDuxrsUY6zF2vz2v8wCCS) (private until shared).

## Getting started (iteration 0)

1. Install ROS 2 Lyrical Luth (Ubuntu 26.04) and Unity 6 LTS.
2. Build the description package and view the rover:
   ```bash
   cd ros2_ws
   colcon build --symlink-install
   source install/setup.bash
   ros2 launch twinrover_description description.launch.py rviz:=true
   ```
3. Print the tolerance coupons in PLA (see [docs/iterations.md](docs/iterations.md#iteration-0--sim-first)).
4. Create the Unity project under `unity/` (see [unity/README.md](unity/README.md)).
