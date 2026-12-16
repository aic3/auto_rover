# Sim demo

The sim demo drives the Unity package's engine-free core, `TwinRover.Sim.Core`, through the six iteration-0 courses without Unity or ROS 2. CI runs it on every push as a check, and it also writes the logs that `render.py` turns into demo videos.

## What's real and what's a stand-in

The demo calls the same Core classes the Unity twins call, unchanged:

- `RobotProfile` reads `twinrover_v1.json`, and `Course` loads the committed course files.
- `SkidSteer`, `StaleCommandFilter` and `DriveCommand` turn each command into wheel rates, as `DriveTwin` does.
- `WheelOdometry` turns the wheel angles into odometry, as `EncoderTwin` does.
- `LidarScan` (450 rays with noise) and `TofGrid` (8×8 zones of 3×3 rays) build each scan, as `LidarTwin` and `TofTwin` do.

Unity, PhysX and Nav2 aren't here, so `Program.cs` has simple stand-ins for them:

- Kinematic body motion at 50 Hz, with a first-order lag on speed.
- Ray casting against the course's boxes and cylinders and the floor, in place of `Physics.Raycast`.
- A* on a 4 cm grid inflated by the footprint's radius (0.17 m on `twinrover_v1`), with pure pursuit at 25 Hz at up to 0.45 m/s, in place of Nav2.
- An assumed 12% yaw slip, so the odometry overstates each turn, as we expect of a skid-steer. Iteration 1 measures the real value.

So a pass here says the Core code works together on every course. It doesn't say Nav2 or the Unity scene does. The first gate run in Unity still decides iteration 0.

## Run the check

```bash
dotnet run --project tools/sim_demo -c Release -- check
```

It passes when the rover reaches all 4 goals on each course with no contact, and when the command-safety scenario stops and restarts the wheels on time. In that scenario a 25 Hz teleop stream has three faults: commands 0.45 s old, no commands, and stamps 0.3 s in the future. Each fault must stop the wheels within the profile's `drive.cmd_timeout_s`, 0.5 s for v1, and fresh commands must start them again within one tick. A goal the planner can't reach fails its course. Add `--profile PATH` to try another profile JSON. The footprint comes from the profile's wheelbase, track and wheels, as `profile.footprint()` works it out, but without the tub, which Core's profile model doesn't carry.

## Make the videos

You need Python with matplotlib and numpy, and ffmpeg.

```bash
mkdir -p tools/sim_demo/out && cd tools/sim_demo/out
for c in slalom_s1 rooms_s1 rooms_s2 clutter_s1 clutter_s2 clutter_s3; do
  dotnet run --project .. -c Release -- course $c $c.jsonl
  python3 ../render.py course $c.jsonl $c.mp4 $c.png
done
dotnet run --project .. -c Release -- safety safety.jsonl
python3 ../render.py safety safety.jsonl safety.mp4 safety.png
```

Each course video plays at 2× sim time, at 1280 × 720. The `out/` folder is ignored by git.
