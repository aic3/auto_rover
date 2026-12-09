# Unity simulator and digital twin

Unity 6 LTS. One project serves four modes: **Sim** (twins feed ROS 2, Unity physics moves the rover), **Shadow** (mirror a live rover), **Hybrid** (real rover, virtual obstacles injected into `/scan`) and **Replay** (play back MCAP recordings). Work starts in iteration 0.

## Layout

`Runtime/Core`, `Runtime/Bridge`, `Runtime/Robot`, the lidar, ToF, IMU and bumper twins in `Runtime/Sensors`, the encoder twin in `Runtime/Robot`, the course builder and fleet spawner in `Runtime/World` and the generated profiles exist. The rest of the tree is planned.

```
unity/
  TwinRoverSim/                     The Unity project (scenes, settings)
  Packages/
    com.twinrover.sim/              Reusable code as a local UPM package
      Runtime/
        Core/                       Engine-free code: contract messages, IRosBridge, RosNames, RosFrames, RobotProfile
        Resources/TwinRover/Profiles/  Resolved robot profiles as JSON, generated from ros2_ws (don't edit)
        Bridge/                     IRosBridge interface + ROS-TCP-Connector implementation
        Robot/                      RoverRig (profile + bridge setup), SimClock (/clock), DriveTwin (cmd_vel to wheels), EncoderTwin (wheel/odom, joint_states)
        Sensors/                    SensorRig, and one twin per sensor type: LidarTwin, TofTwin, ImuTwin, BumperTwin, and GNSS for the add-on
        Modes/                      Sim, Shadow, Hybrid, Replay
        World/                      WorldBuilder (builds a seeded course from ros2_ws), FleetSpawner (more rovers from profiles), GroundTruthTwin
      Tests/
        Core~/, CoreTests~/         dotnet projects that build and test Runtime/Core without Unity
```

## Dependencies

- [ROS-TCP-Connector](https://github.com/unity-technologies/ros-tcp-connector) v0.7.0 and URDF Importer from the [Unity Robotics Hub](https://github.com/Unity-Technologies/Unity-Robotics-Hub). Add the connector with `#v0.7.0` on the end of its git URL. `tools/fetch_ros_tcp_connector.sh` has the version CI builds against, and the two must match.
- **Set Robotics > ROS Settings > Protocol to ROS2** in the Unity project. The connector adds the `ROS2` scripting define only for the build target selected when you set it, so set it again after you add a build target. Without it, `TimeMsg.sec` is a `uint` and `HeaderMsg` has a `seq` field, the ROS 1 layout, and the bridge won't compile.
- ML-Agents 4.x (Unity 6000.0 or later) for training in iteration 5.

## Rules that keep it changeable

- **Bridge behind an interface.** ROS-TCP-Connector is in maintenance mode, so all ROS traffic goes through `IRosBridge`, which carries the plain messages in `Core/Messages.cs`. Swapping to another bridge touches one folder. Each topic declares its QoS, and a bridge that can't honor one, such as transient-local for `tf_static`, must log it and work around it.
- **Twins read the profile.** Each sensor twin takes its rate, range, field of view and noise from the robot profile's `sensors.<name>.params`, so a new rover or sensor setting needs no code change. Twins read the JSON in `Resources/TwinRover/Profiles`, which the Python loader writes with every variant resolved. After you change a profile, regenerate it (a test in `twinrover_description` fails until you do):

  ```bash
  cd ros2_ws/src/twinrover_description
  PYTHONPATH=. python3 -m twinrover_description.profile profiles --unity ../../../unity/Packages/com.twinrover.sim/Runtime/Resources/TwinRover/Profiles
  ```
- **One twin per sensor type**, matched to the `type` values in the profile. Adding a type means one new twin class.
- **Coordinate conversion in one place:** Unity is y-up and left-handed, and ROS is z-up and right-handed. Convert with `Core/RosFrames.cs` and nowhere else. It treats angular velocity as an axial vector, so a Unity yaw rate flips sign, which ROS-TCP-Connector's `To<FLU>()` doesn't do.
- **Commit `.meta` files.** Unity writes a `.meta` file with a GUID beside every asset, and asmdef references and scenes find assets by that GUID. A package used from a git URL ignores any asset without one. The package's `.meta` files were first committed with the project, after the phase C run in issue #60. From now on, every new file gets its `.meta` in the same commit. `tools/test_unity_meta.py` fails on a missing or orphaned `.meta` and on a GUID used twice.
- **Engine-free core.** Code that doesn't need UnityEngine goes in `Runtime/Core`, whose asmdef sets `noEngineReferences`. CI's `unity-core` job builds it as Unity would (netstandard2.1, C# 9) and runs its tests:

  ```bash
  dotnet test unity/Packages/com.twinrover.sim/Tests/CoreTests~
  ```
- **Compile check.** CI also compiles the Unity code in `Runtime` (every asmdef that uses the engine) without Unity, one dotnet project per asmdef in `Tests/CompileCheck~`, with the same references. UnityEngine is stubbed, and the connector's message classes come from its v0.7.0 source with the `ROS2` define, so the check assumes the Unity project has that define too (see Dependencies). It catches C# errors, wrong connector signatures and missing asmdef references. It can't catch a wrong stub, so the first run in Unity still matters. A new asmdef needs a project there too, and `tools/test_unity_compile_check.py` fails until it has one. To run it:

  ```bash
  tools/fetch_ros_tcp_connector.sh /tmp/ros-tcp-connector
  dotnet build "unity/Packages/com.twinrover.sim/Tests/CompileCheck~/TwinRover.Sim.CompileCheck.csproj" -p:RosTcpConnector=/tmp/ros-tcp-connector
  ```
- **Message mapping tests.** `Tests/BridgeTests~` builds the compile check's Bridge project and tests `MessageMap` against the connector's real message classes. Each test fills a message with values that all differ and checks every field of the result, so a swapped constructor argument fails. Every Core message type must also serialize with its default values. `AdvertiseOnTests.cs` checks that each type is advertised as the connector type with the same ROS name. A new Core message needs a test there, and a check that counts the Core message types fails until it has one. To run it, with the same clone:

  ```bash
  dotnet test unity/Packages/com.twinrover.sim/Tests/BridgeTests~ -p:RosTcpConnector=/tmp/ros-tcp-connector
  ```
- **Seeded worlds**, so any failure can be replayed exactly.
- **Headless smoke test.** CI's `unity` workflow opens the project in the batch-mode editor (Unity 6000.3.30f1, in GameCI's `unityci/editor` image) and runs the Play mode tests in `TwinRoverSim/Assets/Tests/PlayMode`. They load `Course` and `Chassis` without ROS, let physics run for 3 s, and check that the profile and course loaded, the rover is upright and it stayed within 5 cm of where it was put. Any error the scene logs fails them too. The workflow runs when `unity/`, `ros2_ws/src`, the route scripts or the workflow change. It takes a Personal license seat with Unity's licensing client, using the `UNITY_EMAIL` and `UNITY_PASSWORD` repo secrets, and returns it at the end. The account can't use MFA, since the client can't answer the prompt. A Personal `Unity_lic.ulf` didn't work: Unity 6 found no `com.unity.editor.headless` entitlement in it. Without the secrets, the job fails in this repo and skips with a warning in a fork. It uploads only `playmode.xml`, because the editor log names the Unity account. Both scenes must stay listed in `EditorBuildSettings`, because the tests load them by name. The same job, `sim`, then drives courses with Nav2. Branch pushes and pull requests drive `clutter_s1` with its 4 goals and save its map. Then they drive it again with two rovers, `rover_1` and `scout`, both localized in that map ([ADR 0010](../docs/adr/0010-one-saved-map-for-the-fleet.md)). `ros2_ws/scripts/fleet_drive.sh` starts both, checks with `fleet_check.py` that each rover's pose on `/fleet/poses` is within 0.2 m of its true pose, drives the goals with `rover_1` while `scout` stands beside the start, and checks again. `Nav2RouteTest` adds `scout` through `WorldBuilder.FleetOverride` when `TWINROVER_ROUTE_FLEET` names it. The nightly run at 03:00 UTC, and a run you start by hand from the Actions tab, drive the whole iteration-0 gate, 6 courses and 24 goals, and score it with `score_gate`. A run started by hand can name courses instead, each with `fleet:` in front for the two-rover drive. Unity and ROS each run in their own container on one runner, with the host's network, so Unity reaches ROS-TCP-Endpoint on its default `127.0.0.1:10000`. Both containers live for the whole job, so the seat is taken once. `tools/ci_nav2_courses.sh` drives each course in turn. `ros2_ws/scripts/route_drive.sh` starts the endpoint, waits for Unity's `/clock`, then runs bringup with Nav2 on sim time and the gate runner, as for a gate run on your PC. The Play mode test `Nav2RouteTest` builds the course named in `TWINROVER_ROUTE_COURSE` through `WorldBuilder.CourseOverride`, holds the `Course` scene until that script is done, and is ignored when `TWINROVER_ROUTE_DIR` isn't set, as in the smoke test. The gate runner's verdict, and `score_gate`'s for the whole gate, fail or pass the job. The job's summary also shows the CPU each ROS process used while the rover drove, measured on the runner's x86 cores, not a Pi 5. The ROS side runs in an image with the workspace's dependencies, kept in this repo's container registry as `ghcr.io/aic3/auto_rover/ros-ci`. `tools/ros_ci_image.sh` builds it once when a `package.xml` changes, and again each week. To run the tests on your PC, open Window > General > Test Runner, pick PlayMode and click Run All.

## Driving the twin in Unity

CI compiles `Runtime/Bridge`, `Runtime/Robot`, `Runtime/Sensors` and `Runtime/World` against stubs ("Compile check" above), but only Unity shows whether they work. The owner's first run of this list, phase C in issue #60, passed on `main` at 8fdaf58 in Unity 6000.3.30f1. Run it again after a change to those folders:

Start with the `twinrover_v1_chassis` profile (`variants/chassis.yaml`), which has the lidar off, so the drive steps don't depend on the lidar twin. With `twinrover_v1` and no scan, the collision monitor stops the rover ([ADR 0005](../docs/adr/0005-collision-monitor-without-a-lidar.md)). Step 7 switches to `twinrover_v1` for the lidar.

1. Open `unity/TwinRoverSim` in Unity 6000.3.30f1 or a later Unity 6. The project already has ROS-TCP-Connector v0.7.0, URDF Importer and this package (from disk) in `Packages/manifest.json`, and the `ROS2` scripting define that Robotics > ROS Settings > Protocol ROS2 adds. That define gives the connector's `HeaderMsg` and `TimeMsg` their ROS 2 fields. The console should show no compile errors. Steps 2 to 8 are already done in its two scenes. `Assets/Scenes/Chassis.unity` has `twinrover_v1_chassis` on a 20 × 20 m floor. `Assets/Scenes/Course.unity` has `twinrover_v1` with `SensorRig`, its colliders on the Ignore Raycast layer, and a `WorldBuilder` for `clutter_s1`. Redo the import after the URDF changes. CI's `profiles-and-urdf` job fails when `Assets/Urdf` no longer matches the profiles.
2. Render the URDF from a resolved profile, from `ros2_ws/src/twinrover_description`:
   ```bash
   PYTHONPATH=. python3 -m twinrover_description.profile profiles/variants/chassis.yaml --out /tmp/chassis.yaml
   xacro urdf/twinrover.urdf.xacro profile:=/tmp/chassis.yaml > /tmp/twinrover_v1_chassis.urdf
   ```
   Import it with the URDF Importer and pick "Articulation Body". Check that the wheel links are named `front_left_wheel` and so on. Remove the `Controller` component the importer adds to the root, because it sets its own drive values at Start.
3. Add `RoverRig` to the imported root and set `profileName` to `twinrover_v1_chassis`. On Play it adds `SimClock`, `DriveTwin` and `EncoderTwin`, and sets each wheel to a velocity drive (stiffness 0, damping and force limit from `DriveTwin`).
4. Start the ROS side. Clone the `main-ros2` branch of [ROS-TCP-Endpoint](https://github.com/Unity-Technologies/ROS-TCP-Endpoint) into `ros2_ws/src` and build it with the workspace. Run `ros2 run ros_tcp_endpoint default_server_endpoint --ros-args -p ROS_IP:=0.0.0.0`, which listens on every interface. In Unity's ROS Settings, set the IP of the machine running ROS (`127.0.0.1` if it's the same machine) and port 10000. Unity can't connect to `0.0.0.0`. In a second terminal, run bringup on sim time:
   ```bash
   ros2 launch twinrover_bringup bringup.launch.py profile:=variants/chassis.yaml use_sim_time:=true
   ```
   Press Play, then check `ros2 topic hz /clock`.
5. Drive it with the keyboard command in `ros2_ws/README.md`. If `i` drives the rover backward, set `RoverRig.wheelSign` to -1 and report it as a bug, so the default can change. If it turns the wrong way, report that too: the left and right wheel lists are swapped.
6. Stop publishing. The rover should stop within 0.5 s (`DriveCommand.DefaultArrivalTimeout`).
7. Try the lidar. Render and import `twinrover_v1` as in step 2 (`profiles/twinrover_v1.yaml`), set `profileName` to `twinrover_v1`, and run bringup with only `use_sim_time:=true`, which loads `twinrover_v1`. Add `SensorRig` next to `RoverRig` and put the rover's own colliders on a layer that `LidarTwin.layers` leaves out. `ros2 topic hz /rover_1/scan` should show about 10 Hz. In RViz, with TF remapped to `/rover_1/tf` and the fixed frame `base_link`, the scan should line up with the walls. If it's mirrored left to right, the frame conversion is wrong, so report it. Driving should still work, and the rover should stop short of a wall.
8. Try a course. Add `WorldBuilder` to an empty GameObject and set `courseName`, such as `clutter_s1`. On Play it builds the course from `ros2_ws/src/twinrover_eval/courses/iteration0`, or from another gate's folder such as `iteration7` for `yard_s1`, and puts the rover on the start pose. `ros2 topic echo /rover_1/ground_truth/pose` should show the course's `start` x and y in frame `world`. Drive forward: x and y should move along the start's yaw.
9. With the course loaded, run `ros2 topic echo /rover_1/bumper` and drive into a wall. It should read `true` while the rover touches the wall, and `false` on open floor. If it stays `false`, Unity isn't reporting contacts on the ArticulationBody GameObjects, so report it.
10. Check the IMU with the rover still. `ros2 topic hz /rover_1/imu/data` should show about 100 Hz, which is twice the default physics rate, so each step publishes two samples. `ros2 topic echo /rover_1/imu/data` should show `linear_acceleration.z` near 9.81 and the other values near 0. Drive in a circle: `angular_velocity.z` should be positive when the rover turns left. If `z` reads -9.81, or the yaw rate has the wrong sign, report it.
11. Check the ToF imagers with the course loaded. `ros2 topic hz /rover_1/tof/left` and `/rover_1/tof/right` should each show about 15 Hz. `tof_left_link` sits 0.07 m above the floor (`wheel_radius` 0.05 m plus `xyz` z 0.02 m in `base.yaml`) and looks 20° left of the rover's heading and 10° down (`rpy`), so the floor fills most of its view. On open floor, `ros2 topic echo /rover_1/tof/left --field ranges` should show 64 values, row-major from the top-left zone as seen from behind the sensor. Rows 0 and 1 should read `nan` (status 255), and the other rows should fall from about 1.4 m in row 2 to about 0.13 m in row 7. If they rise toward the bottom, the rows are flipped, so report it. Then put a box at least 0.3 m tall about 1 m out along the sensor's own axis, 20° left of the rover's heading, and move it a little further left. A box straight ahead of the rover is to the sensor's right. It should read about 1 m in rows 0 to 2 of the left-hand columns (low column numbers). If it shows up in the right-hand columns, the columns are flipped, so report that too.
12. Check the encoders. `ros2 topic hz /rover_1/wheel/odom` and `/rover_1/joint_states` should each show about 50 Hz, the physics rate. If neither topic exists, look in the console for `the wheel joint is a ..., not a RevoluteJoint`, which means the import made a wheel joint of another type. Then drive straight forward at 0.1 m/s for 10 s, about 1 m. Drive this slowly on purpose: above 0.137 m/s a joint reported in degrees aliases, and the reading looks like a sign error. A zero stamp counts as now, so this works on sim time:
   ```bash
   timeout 10 ros2 topic pub -r 10 /rover_1/cmd_vel/teleop geometry_msgs/msg/TwistStamped "{header: {frame_id: base_footprint}, twist: {linear: {x: 0.1}}}"
   ```
   In `ros2 topic echo /rover_1/wheel/odom`, `pose.pose.position.x` should grow by about 1 m with `y` near 0, and `twist.twist.linear.x` should read about 0.1 while the rover moves. Each of the four `position` values in `ros2 topic echo /rover_1/joint_states` should grow by about 20 rad (1 m over the 0.05 m wheel radius). If they shrink by about 20, the encoder sign is wrong while the drive's is right, so report it and leave `wheelSign` alone, because it also sets the drive. If they grow by about 1150, Unity reports the joints in degrees. Report any other value far from 20 as you see it. Turn left in place: `twist.twist.angular.z` should be positive. With a course loaded, turn a full circle and compare the yaw in `wheel/odom` with `ground_truth/pose`. The difference is wheel slip, so note it for iteration 1.
13. Check the Newtonsoft.Json version Unity loaded (select `Newtonsoft.Json.dll` under Packages and read its version in the Inspector). If it isn't 13.0.2, change the pin in `Tests/Core~/TwinRover.Sim.Core.csproj` to match.
14. Try a second rover. In the `Course` scene, set `WorldBuilder.fleet` to `scout` and press Play. A clone of the rover named `scout` should start 0.44 m to the left of the course start, facing the same way. That's two footprint radii of 0.169 m plus the 0.1 m `FleetSpawner.Margin`. A spot blocked by a wall or obstacle moves it to the right or behind. `ros2 topic list` should show both `/rover_1/...` and `/scout/...` topics, and `ros2 topic echo /scout/ground_truth/pose` should show the clone's start. Run a second bringup with `profile:=variants/scout.yaml use_sim_time:=true` to drive it. The two rovers' maps don't line up yet, so don't run Nav2 on both. Each rover's ToF imagers see the other rover. Its lidar doesn't, because the scan plane is 2.3 cm above the body's collision box, and the lidar link has no collider.
15. Commit the `.meta` file Unity makes for any new file in the package, so every checkout gets the same GUIDs.
