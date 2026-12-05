# 0006. Each rover has its own TF topics, with the same frame names on every rover

- **Status:** Accepted (by the repo owner on 2026-12-05)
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

- **How:** every `Node` and `LifecycleNode` in our launch files passes `remappings` for `/tf` → `tf` and `/tf_static` → `tf_static`, from one list in `twinrover_description.launch_args`, as Nav2's own `bringup_launch.py` does. launch_ros passes them as `-r` arguments for the whole process, so they also reach the internal nodes that Nav2's costmaps use for TF. We use launch_ros's `SetRemap` only to wrap a third-party launch file we include as it is. `SetRemap` isn't scoped like `SetParameter`: in launch_ros 0.29.9, a `GroupAction` copies the launch configurations shallowly, so once an outer scope has a remap, a remap set inside a group is appended to the same list and reaches every node started after the group too. The review of this ADR showed that in `ros:lyrical-ros-base`.
- **Frame names don't change.** The configs, the URDF and the sensor `frame_id`s from the ESP32 and the Unity twins stay as they are. A twin doesn't need to know which rover it belongs to, only its namespace.
- **Fleet poses go through `/fleet/poses`, not TF.** A rover never looks up another rover's frames. The fleet layer in iteration 6 publishes each rover's pose in the shared `map`, as [design.md](../design.md) already plans.
- **`/fleet/poses` needs one `map` frame for every rover.** Each rover publishes its own `map` → `odom`, so `map` means the same place on every rover only if they share a map, for example by localizing in one saved map, or by merging their maps. Today slam_toolbox maps from each rover's start pose, so each rover has a `map` of its own. How the fleet shares a map is an iteration-6 decision, and it's on that checklist. This ADR only needs the result to be one `map` frame.

We tested the mechanism in `ros:lyrical-ros-base`. Two launch groups, `/r1` and `/r2`, each applied the two remaps and included the same rover launch file. That file started robot_state_publisher and a static transform, with the same frame names in both groups. Each group published only on its own `tf` and `tf_static`, nothing published on `/tf` or `/tf_static`, and a `tf2_echo` in each namespace with the same remaps read its own `odom` → `base_link`. A `tf2_echo` on the global topics found no `odom` frame.

Option 2 has real strengths. One RViz or Foxglove view shows the whole fleet with no relay, and a node can look up another rover's pose with tf2, which the Hauler's "follows" role in design.md could use. Option 1 covers both with `/fleet/poses` and a display relay (below).

Its costs are bigger, though. Every rover's TF would go to every other rover, at about 50 messages per second per rover (the EKF at 30 Hz and slam_toolbox at 20 Hz, plus the wheel joints). With `rmw_zenoh` and a router per rover, as iteration 6 plans, Wi-Fi carries each message once per remote rover. But each rover's 7 TF listeners (the EKF, slam_toolbox, the collision monitor, `behavior_server`, `bt_navigator` and both costmaps) would then read and drop every other rover's transforms, which costs CPU on the Pi 5. robot_state_publisher's `frame_prefix` would prefix the URDF frames, but the prefix would also have to reach every `frame_id` the ESP32, the lidar driver and the Unity twins stamp, and every frame parameter in `ekf.yaml`, `slam_toolbox.yaml`, `nav2.yaml` and `collision_monitor.yaml`. Then the same code would need to know which rover it runs on.

Option 3 isolates rovers best, but it needs a bridge for `/fleet/*` and `/clock` from the start, and the sim would run one domain per rover. The roadmap already plans Zenoh in the sim for iteration 6. With option 1, a Zenoh router can still choose which topics cross between hosts later, so option 3 stays open if we need it.

## Consequences

- **The contract doesn't change, but the code must catch up.** Contract v1.2 already lists `tf` and `tf_static` per rover. Once this is accepted, a follow-up PR adds the remaps to every launch file. The smoke test then checks that `/<namespace>/tf` has a publisher, and that `/tf` and `/tf_static` have no publishers and no subscribers, so a listener left on the global topics fails too. The contract will say plainly that TF is never published on the global topics, and list the EKF and slam_toolbox beside robot_state_publisher as sources of `tf`. When `IRosBridge` lands, check that ROS-TCP-Endpoint subscribes to `tf_static` with transient-local QoS, or the Unity side misses the static transforms.
- **Tools need the same remaps.** RViz, `tf2_echo` and `view_frames` read `/tf` by default. To look at one rover, run them with `--ros-args -r __ns:=/rover_1 -r /tf:=tf -r /tf_static:=tf_static`. The workspace README will show that.
- **Foxglove and recordings need care.** We think Foxglove's 3D panel builds its tree from every topic with a transform schema, not only `/tf`, but we haven't checked that. If it does, a live `foxglove_bridge` session or an MCAP recording with two rovers would merge both trees, with two parents for `base_footprint`. Until we know, a Foxglove layout should subscribe to one rover's topics, and a base-station recording should be split per rover, or include the display relay's output in place of the raw TF. We'll check before iteration 6, when a recording first has two rovers.
- **A single view of the whole fleet needs a relay.** RViz can't merge two trees that share frame names. If we want one view of every rover, a small node can republish each rover's TF with a prefix for display only. Nothing on the rovers depends on it, and the fleet console in Unity reads `/fleet/poses` instead.
- **Every new node that uses TF must be started by our launch files, or get the remaps.** A node started by hand without them listens on the empty global `/tf` and times out waiting for transforms. The error says the frame doesn't exist, so it's quick to spot.
- **Third-party launch files can't be included as they are**, unless they're wrapped in a group with the two `SetRemap` actions. That group should hold only the TF remaps, because any other remap in it leaks to the nodes after it. We already write our own launch files for slam_toolbox and Nav2, so nothing changes today.
