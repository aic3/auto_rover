# TwinRover design

Status: proposed, November 2026. Dimensions and gate numbers are proposals until measured. Decisions that change this design get an ADR in [adr/](adr/).

## Summary

One platform, where the same ROS 2 software drives a 3D-printed four-wheel rover and its Unity twin. The rover navigates with a 2D lidar, two 8×8 time-of-flight imagers, an IMU and wheel encoders. Unity models those sensors from their datasheets, so navigation and AI policies are developed in sim first and then moved to the rover unchanged. The same Unity project subscribes to a live rover or a recording and renders it as a digital twin.

Scope note on "printable": motors, bearings, batteries, PCBs, wiring and fasteners can't be printed. Every frame, mount, wheel, tire, bumper, enclosure, shell and bracket is printed, and the bought list is off-the-shelf electronics plus M3 hardware.

## Prior art and what we borrow

| Project | What it is | What we borrow |
| --- | --- | --- |
| [Donkey Car](https://docs.donkeycar.com/guide/deep_learning/simulator/) + [sdsandbox](https://github.com/armando-fandango/sdsandbox) | RC-car autopilot with a Unity simulator and a Gym wrapper | Train in Unity first, then port to the car; Gym-style env API |
| [linorobot2 hardware (ESP32)](https://github.com/hippo5329/linorobot2_hardware/wiki) | micro-ROS firmware for ESP32 mobile robots, LD19 examples | Firmware layout and EKF config. We use our own link instead of micro-ROS (ADR 0011) |
| [ExoMy (ESA)](https://discourse.ros.org/t/introducing-an-open-source-3d-printed-rover-powered-by-ros/16713) | Fully 3D-printed ROS rover | Print-everything approach, parts sized to a common bed |
| [3D Printed ROS 2 SLAM Robot](https://github.com/pliam1105/3D-Printed-ROS-SLAM-Robot) | Printed chassis, lidar SLAM + Nav2 | Printed chassis with lidar on top |
| [Robotont 3](https://frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2024.1406645/pdf) | FDM-printed ROS research robot | FDM is viable for research robots |
| [Bungy](https://makerworld.com/en/models/3348065-bungy-the-modular-robot) | Printed ROS 2 robot with an open mounting grid | Standard grid so modules move without redesign |
| [Unity Robotics Hub](https://github.com/Unity-Technologies/Unity-Robotics-Hub) | ROS-TCP-Connector, URDF Importer | Unity to ROS 2 bridge and URDF import |
| [SLAV-Sim](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10611232/) | Unity RL simulator using raycast sensors | Raycast sensor twins for RL |
| [LeKiwi + Nav2 (Foxglove)](https://foxglove.dev/blog/autonomous-navigation-with-lekiwi-and-nav2) | IMU + wheel odometry EKF, slam_toolbox, Nav2 | Reference localization and mapping recipe |

Most projects use Unity only as a training sim or only as a visualizer. TwinRover uses one project for both.

## Architecture

The ROS 2 topic contract is the spine ([ADR 0001](adr/0001-ros2-contract-as-spine.md)): Unity and the rover both plug into it, so Nav2 and the learned policy run unchanged on either.

```mermaid
flowchart TB
  subgraph Unity["Unity 6 project — Sim, Shadow, Hybrid, Replay"]
    W[World generator<br/>seeded, randomized]
    T[Sensor twins<br/>lidar, ToF, IMU, encoders]
    ML[ML-Agents trainer<br/>PPO/SAC → ONNX]
    R[Twin renderer<br/>scan, map, path, health]
  end
  subgraph ROS["ROS 2 Lyrical graph — one contract for sim, real and replay"]
    C[/scan /tof/* /imu/data /wheel/odom /bumper /tf /cmd_vel/]
    EKF[EKF] --- SLAM[slam_toolbox] --- NAV[Nav2] --- POL[Policy node]
  end
  subgraph Rover["3D-printed rover"]
    ESP[ESP32-S3<br/>motors, PID, encoders, IMU, ToF, e-stop]
    PI[Raspberry Pi 5<br/>ROS 2 graph, lidar, bridges]
  end
  subgraph Data["Data and research"]
    MCAP[MCAP recorder] --> FOX[Foxglove]
    MCAP --> REP[Unity Replay]
  end
  T -- twin sensor topics --> C
  C -- cmd_vel, tf, map --> R
  ESP -- real sensor topics --> C
  C -- cmd_vel --> ESP
  C --> MCAP
```

## Vehicle (v1, condensed)

A four-wheel skid-steer, about 240 × 238 × 166 mm and under 3.5 kg. Skid-steer is commanded like differential drive, so it maps onto Nav2 and `cmd_vel` and turns in place.

- **Drive:** Ø 100 × 36 mm TPU lug tires on dished hubs; the motor pods nest inside the hubs, so they add no width. Wheelbase 140 mm, track 202 mm, 40 mm ground clearance. No caster, which would dig into grass and gravel.
- **Body:** an electronics tub (190 × 160 × 50 mm) whose lid doubles as the sensor deck, with an M3 grid at 10 mm pitch. A one-piece shell clips over the lid with quarter-turn latches and a TPU edge seal. Four fenders clip to the pods. A translucent light pipe at the shoulder shows mode and fleet color.
- **Height stack:** tub floor 40 mm, lid 90 mm, shell top 122 mm, lidar top 158 mm, rain hood 166 mm. The add-ons (speaker, mic and e-stop) sit on the lid under the shell, and there's room left for a GNSS antenna. The lidar's scan plane clears the shell.

Exact geometry and sensor poses live in the robot profile, [`twinrover_v1.yaml`](../ros2_ws/src/twinrover_description/profiles/twinrover_v1.yaml). The design boards in [design-boards/](design-boards/) show the general arrangement, exterior, exploded view and joints.

### Sensors

Each sensor has a published spec we copy into its Unity twin.

| Sensor | Role | Key spec to model | Interface |
| --- | --- | --- | --- |
| LDROBOT LD19 2D lidar | Mapping, SLAM, obstacles | 0.02–12 m, 4500 samples/s, 10 Hz, ≤1° resolution ([Waveshare](https://waveshare.com/wiki/DTOF_LIDAR_LD19)) | UART 230400, 5 V, 180 mA |
| 2 × ST VL53L5CX 8×8 ToF | Near-field obstacles the lidar misses; curb detection | 45° FoV, up to 4 m, 8×8 zones ([ST](https://st.com/content/st_com/en/campaigns/vl53l5cx-time-of-flight-sensor-multizone.html)); up to 15 Hz at 8×8 ([SparkFun](https://sparkfun.com/products/18642)) | I2C |
| 9-axis IMU (BNO085 class) | Heading and yaw rate for odometry | Bias, noise density, rate from datasheet | I2C / SPI |
| Wheel encoders | Wheel odometry | Counts per wheel rev, radius, track | ESP32 PCNT |
| Bumper microswitches | Contact stop | Binary | GPIO |
| RTK GNSS (u-blox ZED-F9P class) | Optional add-on, not in v1. Gives position in open outdoor areas ([ADR 0004](adr/0004-gnss-as-optional-add-on.md)) | Fix states, noise, multipath | UART |
| Mic array, I2S amp + speaker | Voice in, audio out | — | USB / I2S |

### Electronics

- **Real-time tier, ESP32-S3**: motor PWM and PID, encoders, IMU, ToF, bumpers, RC receiver and a hardware e-stop. It talks to `twinrover_base` on the Pi with our own framed protocol over serial or Wi-Fi UDP ([ADR 0011](adr/0011-own-protocol-for-the-esp32-link.md), [docs/base-protocol.md](base-protocol.md)), because the micro-ROS agent only speaks Fast DDS and the fleet runs on `rmw_zenoh`.
- **Autonomy tier, Raspberry Pi 5 (8 GB)** running ROS 2 [Lyrical Luth](https://discourse.openrobotics.org/t/ros-2-lyrical-luth-released/55021), the LTS release supported to May 2031: lidar driver, EKF, SLAM, Nav2, voice, policy inference and the bridges to Unity and Foxglove.
- **Power:** 3S Li-ion pack with BMS, 5 V buck for Pi, lidar and logic, inline fuse, physical kill switch.
- **Motors:** four 12 V gearmotors with Hall encoders (JGA25-370 class) through two dual H-bridges.

### Materials

PLA for iterations 0–6, indoors; ASA for exposed parts in iteration 7 ([ADR 0002](adr/0002-pla-first-asa-for-outdoor.md)). Tires, bumper and seals are designed for TPU, but for now every part prints in PLA, tires and bumper included ([ADR 0009](adr/0009-pla-for-every-part-for-now.md)). Standard PLA softens around 55–65 °C ([JLC3DP](https://jlc3dp.com/blog/pla-temperature-resistance)), so PLA rovers stay indoors. PETG yellows and loses toughness under UV, while ASA holds up in direct sun ([QIDI](https://qidi3d.com/blogs/print-lab/asa-vs-petg-filament-direct-sunlight)).

## Indoor and outdoor

One chassis serves both. The profile's `environment` switches localization, speed limits and sensor trust.

| Area | Indoor | Outdoor (iteration 7) |
| --- | --- | --- |
| Structure | PLA | ASA for exposed parts; PETG only inside the tub |
| Sealing | Not needed | TPU lid gasket, printed glands, membrane vent, shell edge seal; splash- and dust-resistant goal, not a certified IP rating |
| Lidar | LD19 | LD19 is rated for 30 klux ambient light; the cheaper LD06 can't work outdoors ([driver notes](https://github.com/Myzhar/ldrobot-lidar-ros2)). Rain hood on slim pillars whose angles are masked |
| ToF | 8×8 | Trusted less in sun: users report about 30 cm outdoors ([ST community](https://community.st.com/imaging-sensors-49/vl53l5cx-outdoor-performance-or-a-suggested-alternative-155954)). 4×4 mode, used mainly for curb detection |
| Positioning | slam_toolbox map + EKF | Same as indoors: slam_toolbox map + EKF. This works where walls, fences or buildings are within lidar range (about 12 m). Open fields need the GNSS add-on (global EKF + `navsat_transform`) |
| Links | Wi-Fi | Wi-Fi plus long-range RC for manual drive and an e-stop that works if Wi-Fi drops |

The profile sets the environment, you can override it by hand, and the rover announces any change by voice. Once the GNSS add-on is fitted, switching can follow RTK fix quality. A 2D lidar can't see slopes, holes or tall grass; v1 handles that with lower outdoor speeds, the curb-watching ToF row and IMU tilt limits. A depth camera or 3D lidar is the later upgrade.

## Software

**Rule:** sim and rover publish the same topics, frames and units. The full list is [ros2-contract.md](ros2-contract.md).

1. **Firmware** (ESP-IDF): PID at 100 Hz or more, sensor frames to the Pi, and a watchdog that stops the motors when wheel commands stop coming.
2. **Robot description:** profiles drive the URDF, CAD parameters and Unity twins; one source of truth.
3. **Localization and navigation:** `robot_localization` EKF (wheel odometry + IMU), `slam_toolbox` async, Nav2, following [Nav2's guide](https://docs.nav2.org/setup_guides/odom/setup_robot_localization.html).
4. **Unity simulator** (Unity 6 LTS): URDF import, ArticulationBody wheels, sensor twins, seeded world generator, ROS-TCP-Connector behind an interface.
5. **AI training:** ML-Agents 4.x, PPO or SAC, exported to ONNX ([docs](https://docs.unity3d.com/Packages/com.unity.ml-agents@4.0/manual/Inference-Engine.html)).
6. **Policy runtime:** `onnxruntime` node on the Pi, lowest-priority command input, behind the collision monitor and e-stop.

### Sensor twins

- **Lidar:** 450 rays per sweep at 10 Hz, 0.02–12 m, Gaussian range noise, dropouts on dark or glancing surfaces, masked hood-pillar angles.
- **ToF:** 8×8 (or 4×4) ray grid over a 45° frustum, 4 m, 15 Hz, nearest return per zone; sun-angle degradation outdoors.
- **IMU:** rigidbody acceleration and rate plus bias, random walk and noise from the datasheet.
- **Encoders:** joint angle quantized to real counts per revolution, with slip per surface.
- **GNSS (add-on):** fix states, noise and multipath near buildings.
- **Latency:** each twin publishes with a delay measured on the real rover.

All twin parameters come from the profile's `sensors.<name>.params`.

## Live assets and the digital twin

| Mode | Sensor data from | Rover moved by | Used for |
| --- | --- | --- | --- |
| Sim | Unity twins | Unity physics | Developing and training |
| Shadow | Real rover | Real motors; Unity mirrors | Monitoring, demos, debugging |
| Hybrid | Real sensors + virtual obstacles in `/scan` | Real motors | Testing hazards you don't want to build |
| Replay | MCAP recording | Recorded pose | Research, regression tests, labeling |

- Unity reaches the graph through ROS-TCP-Endpoint; Foxglove through `foxglove_bridge`, which ROS docs recommend over rosbridge ([ROS docs](https://docs.ros.org/en/kilted/Related-Projects/Visualizing-ROS-2-Data-With-Foxglove.html)).
- Every run is recorded to MCAP, the default rosbag2 format ([Foxglove](https://foxglove.dev/blog/mcap-as-the-ros2-default-bag-format)), with git commit, firmware version and profile in the metadata.
- A thin adapter turns non-ROS sources (MQTT sensors, motion capture) into ROS 2 topics.
- In a lab, overhead AprilTags or mocap publish `/ground_truth/pose` for localization error.
- Replays re-run through the twins let real and simulated scans of the same pose be compared; that is how twin noise is tuned.

## Fleet, control and voice

Every rover is a common core plus a variant, set by its profile ([variants/](../ros2_ws/src/twinrover_description/profiles/variants/)).

| Variant | What changes | Role |
| --- | --- | --- |
| Scout | Higher top speed | Explorer, mapping lead |
| Hauler | Wider base, bigger tires, cargo bay, slower gearing | Carries payloads, follows |
| Sentry | Camera mast, pan servo, rear ToF | Watches an area |
| Herald | Bigger speaker, LED ring | Talks to people, relays status |

- **Namespaces:** each rover's topics live under its profile namespace, e.g. `/scout/scan`; ROS namespaces suit one station supervising several robots ([Arm learning path](https://learn.arm.com/learning-paths/cross-platform/distributed-ros2-zenoh-lp2/5-isolate-multiple-robots/)).
- **Fast DDS on one machine:** the default middleware between a rover's own nodes. We turn off its type exchange in [`fastdds.xml`](../ros2_ws/src/twinrover_bringup/config/fastdds.xml), because a lost answer there kept two nodes apart for good (issue 116). Source the workspace in every terminal, so its processes use the file too. Fast DDS then compares message types by name only, so rebuild every workspace after a message changes, or a node can read wrong values without an error.
- **Middleware:** `rmw_zenoh` over Wi-Fi with a router per rover and one on the base station; Open-RMF's team routes multi-machine traffic through Zenoh because plain discovery proved unreliable ([discussion](https://discourse.openrobotics.org/t/creating-a-custom-rmf-adapter-package-for-interfacing-with-realworld-hardware-without-zenoh-bridge-652/44557)).
- **Shared world:** one `map` frame; `/fleet/poses` lets each costmap see the others. A coordinator on the base station assigns tasks; Open-RMF can take over traffic later.
- **Events:** `/fleet/events` for "found object", "need help", "blocked".

### Command arbitration

```mermaid
flowchart LR
  E[E-stop lock<br/>255] --> M
  L[Tilt, bumper and battery locks<br/>90, teleop still drives] --> M
  R[RC sticks<br/>110] --> M
  T[Remote teleop<br/>100] --> M
  V[Voice<br/>80] --> M
  N[Nav2 / fleet task<br/>50] --> M
  P[Learned policy<br/>40] --> M
  M[twist_mux] --> CM[Nav2 collision monitor] --> WD[ESP32 watchdog] --> MO[Motors]
```

The configuration is [`twist_mux.yaml`](../ros2_ws/src/twinrover_bringup/config/base/twist_mux.yaml). An input that stops publishing times out and control falls back; every change of control is announced on the speaker.

### Remote control

The RC transmitter: a switch gives the sticks control, and `twinrover_base` publishes them on `cmd_vel/rc`, ahead of every other source. They reach a Pi on USB without Wi-Fi, and on a rover with a lidar the collision monitor still watches them. Also a gamepad (`joy` + `teleop_twist_joy`, with a dead-man button), web or Foxglove panel, Unity fleet console, and a `set_mode` service: autonomous, assisted, manual.

### Voice

Offline on each Pi 5: wake word → speech-to-text → intent → ROS 2 action → spoken feedback. A Pi 5 with 8 GB can run Whisper Tiny and Piper offline ([write-up](https://dev.to/pat9000/raspberry-pi-5-local-voice-ai-what-works-in-2026-21ic)).

| Stage | Component | Notes |
| --- | --- | --- |
| Wake word | openWakeWord, one name per rover plus "all rovers" | Names come from the profile |
| Speech-to-text | whisper.cpp or faster-whisper | Runs only after the wake word |
| Intent | Fixed grammar first; optional local LLM later | An LLM only proposes; actions are validated |
| Action | Nav2 `NavigateToPose`, follow, dock, mode change | Same API as the remote panel |
| Speech out | Piper TTS | Repo archived Oct 2025 but working ([overview](https://dev.to/kunal_d6a8fea2309e1571ee7/local-ai-voice-assistant-stack-2026-whisper-piper-ollama-wired-together-572l)); keep it swappable |

Safety: "stop" and "all rovers stop" are matched at the wake-word stage and act in under a second; voice never clears an e-stop; moves are confirmed out loud.

## Best practices

**Sim-to-real.** Domain randomization from day one (friction, mass, motor strength, wheel radius, noise, latency), as surveyed in [Muratore et al.](https://arxiv.org/pdf/2111.00956). Noise on observations and actions. Measure first, then model. Fixed physics step and realistic acceleration caps. Nav2 is the baseline every policy must beat. Safety sits below any learned controller.

**Printing.** Parametric CAD under version control, fed by the profile. Design for the Prusa i3 MK3S's 250 × 210 × 210 mm build volume. Captive M3 nuts in every bolted joint, and a 0.3 mm membrane over each nut pocket that opens toward the bed. Orient parts so layers aren't loaded in tension. Print a tolerance coupon per printer and material. Weigh parts and update the profile.

**Data and software.** The contract is reviewed like an API and versioned. Every real run recorded with its metadata. Seeded scenes. CI validates profiles and the URDF on every pull request.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| ROS-TCP-Connector is in maintenance ([ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Funity-technologies%2Fros-tcp-connector)) | Bridge breaks on a future release | All bridge code behind `IRosBridge`; alternatives are a swap, not a rewrite |
| Unity contact and slip physics less exact than Gazebo | Policies over-fit the sim | Domain randomization, system ID; Gazebo as a second-opinion sim |
| PLA softens near warm motors | Wheel misalignment | Log pod temperature in iteration 1; reprint P04 in PETG if needed |
| LD19 needs a clear scan plane | Self-occlusion | Lidar above the shell; hood-pillar angles masked in driver and twin |
| ML-Agents 4.x training slowdowns reported ([Unity forum](https://discussions.unity.com/t/ml-agents-4-0-0-is-now-available/1681770)) | Slower training | Pin versions; Gym wrapper with an external RL library as fallback |

## Open decisions

- [ ] Autonomy computer: Raspberry Pi 5 (proposed) or Jetson-class if camera policies become central
- [ ] Fleet size and first two variants
- [ ] Voice fully offline per rover (proposed) or speech-to-text on the base station
- [ ] Wake words and voices per rover
- [ ] License for the repository
