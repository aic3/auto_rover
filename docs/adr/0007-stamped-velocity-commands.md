# 0007. Velocity commands are `TwistStamped` (contract 2.0)

- **Status:** Accepted (the repo owner delegated the decision on 2026-12-05)
- **Date:** 2026-12-05

## Context

Contract v1.0 sends every velocity command as `geometry_msgs/Twist`: the four `cmd_vel/*` inputs, `cmd_vel_mux` and `cmd_vel`. Since then the upstream defaults have moved to `geometry_msgs/TwistStamped`. twist_mux, Nav2's controller and behavior servers, and the collision monitor all default to it in Lyrical, and so does ros2_control's diff drive controller. To follow v1.0, we set `use_stamped: false` on twist_mux and `enable_stamped_cmd_vel: false` on three Nav2 nodes, and CONTRIBUTING.md tells you to set it on any new one. A node that misses the flag publishes or subscribes with the other type, the two never connect, and the rover just doesn't move.

Reviews 0002 to 0008 carried this as an open question. Nothing consumes the commands yet: the ESP32 firmware is iteration 1 and the Unity drive twin is iteration 0 work that hasn't started. Once either exists, switching costs a firmware release and a Unity change, so we decide now.

The two options:

1. **Stay on `Twist`** and keep the flags. The smoke test already checks the type on `cmd_vel_mux` and `cmd_vel`.
2. **Move to `TwistStamped`** in contract 2.0, and drop the flags.

## Decision

We take option 2. Contract 2.0 sends every velocity command as `geometry_msgs/TwistStamped`: `cmd_vel/teleop`, `cmd_vel/voice`, `cmd_vel/nav`, `cmd_vel/policy`, `cmd_vel_mux` and `cmd_vel`. The `header.frame_id` is `base_link`, and `header.stamp` is the time the source made the command, on the ROS clock (sim time in the sim).

- **Why:**
  - **The stamp lets the base drop stale commands.** The ESP32's watchdog stops the motors when commands stop arriving, but Wi-Fi can stall and then deliver a burst of queued commands. With a stamp, the firmware can drop any command older than a limit once micro-ROS has synced its clock with the agent. We propose 0.3 s and set it from measurements in iteration 1. The Unity drive twin applies the same rule with sim time.
  - **Recordings show command latency.** With the stamp, an MCAP recording gives the delay from each source to `cmd_vel`, which the twins need (design.md: "each twin publishes with a delay measured on the real rover").
  - **We stop fighting the defaults.** The upstream nodes we use, and the ones we're likely to add (Nav2's velocity smoother and docking server, ros2_control), work with no flag. A forgotten flag can't leave the rover unable to move.
- **How:** twist_mux sets `use_stamped: true`, and the three Nav2 nodes set `enable_stamped_cmd_vel: true`. We write the values out rather than rely on the defaults, so a change upstream can't flip them silently. The tests and the smoke test check `TwistStamped`.
- **No transition period.** The contract's rules say to keep the old topic for one iteration where practical. Here nothing reads or writes the old type outside this repo, so we switch in one step.

## Consequences

- **Contract 2.0** changes six rows. It's a breaking change, so the major version goes up, as the contract's rules require.
- **Firmware (iteration 1)** subscribes to `cmd_vel` as `TwistStamped`. micro-ROS needs memory set aside for the `frame_id` string, which `micro_ros_utilities_create_message_memory` handles. The message is about 30 bytes longer than `Twist`, which is nothing at 20 Hz. The firmware syncs its clock with `rmw_uros_sync_session` before it checks a command's age, and falls back to the arrival watchdog alone until it has synced.
- **The Unity drive twin** reads `TwistStamped` from the start. ROS-TCP-Connector ships `TwistStampedMsg`.
- **Hand-driving gets one more step.** `teleop_twist_keyboard` needs `--ros-args -p stamped:=true`, `teleop_twist_joy` needs `publish_stamped_twist: true`, and `ros2 topic pub` needs a header. The workspace README shows the keyboard command.
- **Our own sources** (the voice and teleop packages in iteration 4, the policy in iteration 5, the fleet tasks in iteration 6) stamp each command with the node's clock when they make it, not when they publish it.
- **We don't check `frame_id`.** Every command is in `base_link` today. A source that wanted another frame would need a new ADR.
