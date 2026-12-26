# twinrover_eval

Seeded test courses for the sim, and the gate that decides whether an iteration passes. Iteration 0's gate is "Nav2 finishes the seeded sim courses with no collisions", and this package makes that a command with a pass or fail answer.

## Courses

A course is a JSON file describing one test world: its bounds, walls, obstacles, the start pose and an ordered list of goals. Coordinates use the ROS 2 contract's conventions: meters and radians, x forward, y left, z up. The full format is in the docstring of [course.py](twinrover_eval/course.py).

Courses come from a kind and a seed, so the same pair always gives the same file:

| Kind | What it tests |
| --- | --- |
| `clutter` | One room with boxes and posts scattered across it |
| `rooms` | Three rooms joined by 0.9 m doorways, with a little clutter |
| `slalom` | A 1.8 m corridor with posts on alternating sides |
| `yard` | An outdoor yard for iteration 7: a 2.5 m house wall and 1.2 m fences, trees, planters and a shed, up to 3 low hills, and 20 to 100 klux of sun |

A yard's hills and sun are optional course keys, `terrain` and `sun`. A hill is a raised cosine at most 10° steep, which the rover drives over, so the clearance checks ignore it. Course names are unique across gates, so CI finds a course by name alone.

Before a course is written, the generator checks it against the robot's footprint from its profile. Every goal must be reachable with at least the robot's circumscribed radius plus 5 cm of room, and goals keep another 15 cm from anything, so none sit tight in a corner.

The courses for a gate are listed in its gate file, such as [gates/iteration0.yaml](gates/iteration0.yaml), and committed under `courses/`. After you change a gate file or the generator, regenerate them:

```bash
cd ros2_ws/src/twinrover_eval
PYTHONPATH=.:../twinrover_description python3 -m twinrover_eval.generate gates/iteration0.yaml --out courses/iteration0
```

CI fails if the committed courses don't match what the generator produces.

**In Unity,** `WorldBuilder` (`unity/Packages/com.twinrover.sim/Runtime/World`) builds each wall as a box along its segment, with the given thickness and height and running thickness/2 past each end. It builds each obstacle at its pose and size, places the rover at `start`, and publishes `ground_truth/pose` in frame `world`, the course frame. A course with hills gets a mesh ground in place of the flat floor, and its sun shortens the ToF twin's range and adds noise (`TofSun` in `Runtime/Core/Sensors`).

## Running the gate

Run one course at a time. Start the sim on the course, with the rover at the start pose, then bringup and Nav2 on the sim's clock:

```bash
ros2 launch twinrover_bringup bringup.launch.py navigation:=true use_sim_time:=true
```

Then run the gate runner on the sim's clock too, so its goal stamps match the rest of the graph:

```bash
ros2 run twinrover_eval gate_runner --gate gates/iteration0.yaml \
  --course courses/iteration0/clutter_s1.json --out runs/clutter_s1.json --ros-args -p use_sim_time:=true
```

With `use_sim_time:=true`, the gate's time limits are measured on the sim's clock, so a sim that runs slower than real time isn't failed for it. If the sim's clock stops for 30 s of wall time, the runner ends that goal as `clock_stalled` instead of waiting forever. Before the first goal it waits up to 30 s for the first `/clock` message, and if none comes every goal is logged as `clock_stalled`. If the clock goes backward, because the sim was reset, that goal and the rest of the course end as `clock_reset`. If something else cancels a goal, as `goal_guard` does after an e-stop, that goal and the rest end as `canceled`, so the rover doesn't drive on by itself.

The runner sends each goal to Nav2's `navigate_to_pose`, counts presses on `bumper` as collisions, and measures how far the rover stopped from each goal using `ground_truth/pose`. It writes a run log and prints whether that course passed. It talks to the rover under the namespace in the gate's robot profile. Pass `--profile` or `--namespace` to run another rover.

When every course has a run log, score the whole gate:

```bash
ros2 run twinrover_eval score_gate gates/iteration0.yaml runs/*.json
```

A course passes when every goal succeeds within its time limit and tolerance and the rover hits nothing. The gate passes when every course passes. The limits live in the gate file's `pass` section. The number of goals each course should have comes from the course files in `courses/<gate name>/`.

**In CI,** the `unity` workflow's `sim` job drives courses this way with `tools/ci_nav2_courses.sh` and `ros2_ws/scripts/route_drive.sh`, Unity and ROS side by side on one runner. Branch pushes and pull requests drive `clutter_s1`, which shows that the sim, the bridge, bringup and Nav2 still work together. The nightly run drives the whole gate on `main` and scores it with `score_gate`, and you can start the same run by hand from the Actions tab (`unity/README.md` has the job's details). Start it with `gate:iteration7` to drive the iteration-7 yards with the outdoor profile.

## Tests

```bash
cd ros2_ws
PYTHONPATH=src/twinrover_description:src/twinrover_eval pytest -q src/twinrover_eval/test
```
