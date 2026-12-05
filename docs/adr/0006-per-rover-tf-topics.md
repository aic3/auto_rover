# 0006. Each rover has its own TF topics, with the same frame names on every rover

- **Status:** Proposed
- **Date:** 2026-12-05

## Context

Every rover publishes the same frames: `map` → `odom` → `base_footprint` → `base_link`, plus a `<name>_link` frame for each sensor in its profile. The EKF publishes `odom` → `base_footprint` at 30 Hz, slam_toolbox publishes `map` → `odom` at 20 Hz, and robot_state_publisher publishes the rest.

Contract v1.2 already lists `tf` and `tf_static` among the per-rover topics, so they should be `/rover_1/tf` and `/rover_1/tf_static`. The code doesn't do that. tf2 always uses the absolute `/tf` and `/tf_static` unless a node remaps them, and nothing in bringup does. Today every node publishes to and listens on the global topics.

With one rover that works. With two, both rovers publish `odom` → `base_footprint` on the same `/tf`, so each rover's EKF, slam_toolbox and Nav2 see two parents for one frame, and the tree breaks. Iteration 6 needs two rovers sharing one map, and the Unity twins will soon hard-code frame names, so we need to decide before either happens.

There are three common ways to run several robots on one ROS graph:

1. **Per-rover TF topics.** Each rover remaps `/tf` to its own `tf` under its namespace, and frame names stay the same on every rover. Nav2's own multi-robot launch files work this way.
2. **Frame prefixes on one global `/tf`.** robot_state_publisher's `frame_prefix` turns `base_link` into `rover_1/base_link`, and every frame parameter in every config gets the prefix too.
3. **One ROS domain per rover**, with a bridge or a Zenoh router passing the fleet topics between them.

## Decision

We use option 1. Each rover's TF lives under its namespace, on `/<namespace>/tf` and `/<namespace>/tf_static`, and every rover uses the same frame names: `map`, `odom`, `base_footprint`, `base_link` and `<name>_link`.

- **How:** each TwinRover launch file adds launch_ros's `SetRemap` for `/tf` → `tf` and `/tf_static` → `tf_static` before its nodes, the same way it adds `SetParameter` for `use_sim_time`. Like `SetParameter`, it reaches the files it includes. A shared helper in `twinrover_description.launch_args` keeps the two remaps in one place.
- **Frame names don't change.** The configs, the URDF and the sensor `frame_id`s from the ESP32 and the Unity twins stay as they are. A twin doesn't need to know which rover it belongs to, only its namespace.
- **Fleet poses go through `/fleet/poses`, not TF.** A rover never looks up another rover's frames. The fleet layer in iteration 6 publishes each rover's pose in the shared `map`, as [design.md](../design.md) already plans.
- **A shared map means a shared `map` frame.** For iteration 6, every rover localizes in the same saved map, so `map` is the same physical frame on every rover even though each publishes its own `map` → `odom`. A rover that builds its own map from its start pose has a `map` of its own, and its poses can't go on `/fleet/poses` until it localizes in the shared map.

We tested the mechanism in `ros:lyrical-ros-base`. Two launch groups, `/r1` and `/r2`, each applied the two `SetRemap` actions and included the same rover launch file. That file started robot_state_publisher and a static transform, with the same frame names in both groups. Each group published only on its own `tf` and `tf_static`, nothing published on `/tf` or `/tf_static`, and a `tf2_echo` in each namespace with the same remaps read its own `odom` → `base_link`. A `tf2_echo` on the global topics found no `odom` frame.

Option 2 would put every rover's TF on one topic. Every TF listener on every rover, about 7 per rover with Nav2, would then receive every other rover's transforms over Wi-Fi, at 50 messages per second or more per rover. It would also add a prefix to every frame parameter, to every `frame_id` the ESP32 and the twins publish, and to the profile's sensor frames, so the same code would need to know which rover it runs on.

Option 3 isolates rovers best, but it needs a bridge for `/fleet/*` and `/clock` from the start, and the sim would run one domain per rover. The roadmap already plans Zenoh in the sim for iteration 6. With option 1, a Zenoh router can still choose which topics cross between hosts later, so option 3 stays open if we need it.

## Consequences

- **The contract doesn't change, but the code must catch up.** Contract v1.2 already lists `tf` and `tf_static` per rover. Once this is accepted, a follow-up PR adds the remaps to every launch file. The smoke test then checks that `/<namespace>/tf` has a publisher and that `/tf` has none, and the contract says plainly that TF is never published on the global topics.
- **Tools need the same remaps.** RViz, `tf2_echo` and `view_frames` read `/tf` by default. To look at one rover, run them with `--ros-args -r __ns:=/rover_1 -r /tf:=tf -r /tf_static:=tf_static`. The workspace README will show that.
- **A single view of the whole fleet needs a relay.** RViz can't merge two trees that share frame names. If we want one view of every rover, a small node can republish each rover's TF with a prefix for display only. Nothing on the rovers depends on it, and the fleet console in Unity reads `/fleet/poses` instead.
- **Every new node that uses TF must be started by our launch files, or get the remaps.** A node started by hand without them listens on the empty global `/tf` and times out waiting for transforms. The error says the frame doesn't exist, so it's quick to spot.
- **Third-party launch files can't be included as they are**, unless they're wrapped in a group with the two `SetRemap` actions. We already write our own launch files for slam_toolbox and Nav2, so nothing changes today.
