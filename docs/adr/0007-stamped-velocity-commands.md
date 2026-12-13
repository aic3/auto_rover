# 0007. Velocity commands are `TwistStamped` (contract 2.0)

- **Status:** Accepted by Claude on 2026-12-05, under the repo owner's request that day to write this ADR and decide it without asking. The owner can reopen it. [ADR 0011](0011-own-protocol-for-the-esp32-link.md) moves the rule from the ESP32 to `twinrover_base` on the Pi, which checks it on the ROS clock, so the ESP32 needs no clock sync.
- **Date:** 2026-12-05

## Context

Contract v1.0 sends every velocity command as `geometry_msgs/Twist`: the four `cmd_vel/*` inputs, `cmd_vel_mux` and `cmd_vel`. Since then the upstream defaults have moved to `geometry_msgs/TwistStamped`. twist_mux, Nav2's controller and behavior servers, and the collision monitor all default to it in Lyrical, and ros2_control's diff drive controller accepts nothing else. To follow v1.0, we set `use_stamped: false` on twist_mux and `enable_stamped_cmd_vel: false` on three Nav2 nodes, and CONTRIBUTING.md tells you to set it on any new one. A node that misses the flag publishes or subscribes with the other type, the two never connect, and the rover just doesn't move.

Reviews 0002 to 0008 carried this as an open question. Nothing consumes the commands yet: the ESP32 firmware is iteration 1 and the Unity drive twin is iteration 0 work that hasn't started. Once either exists, switching costs a firmware release and a Unity change, so we decide now.

The two options:

1. **Stay on `Twist`** and keep the flags. The smoke test already checks the type on `cmd_vel_mux` and `cmd_vel`.
2. **Move to `TwistStamped`** in contract 2.0, and drop the flags.

## Decision

We take option 2. Contract 2.0 sends every velocity command as `geometry_msgs/TwistStamped`: `cmd_vel/teleop`, `cmd_vel/voice`, `cmd_vel/nav`, `cmd_vel/policy`, `cmd_vel_mux` and `cmd_vel`. The `header.frame_id` is `base_footprint`, which is what Nav2 stamps, because our `nav2.yaml` makes it the robot base frame. `base_link` sits straight above it, so the twist is the same in either. `header.stamp` is the time the source made the command, on the ROS clock (sim time in the sim). twist_mux and the collision monitor pass the source's header through unchanged, and the smoke test checks that.

- **Why:**
  - **The stamp lets the base drop stale commands.** The ESP32's watchdog stops the motors when commands stop arriving, but Wi-Fi can stall and then deliver a burst of queued commands. With a stamp, the base can drop late ones. We propose a 0.3 s limit, and iteration 1 sets it from measurements.
  - **Recordings show command latency.** With the stamp, an MCAP recording gives the delay from each source to `cmd_vel`, which the twins need (design.md: "each twin publishes with a delay measured on the real rover").
  - **We stop fighting the defaults.** The upstream nodes we use, and the ones we're likely to add (Nav2's velocity smoother and docking server, ros2_control), work with no flag. A forgotten flag can't leave the rover unable to move.
- **The stale-command rule**, for the ESP32 and the Unity drive:
  - The age is the receiver's clock minus `header.stamp`. Drop a command whose age is more than the limit, or less than -0.1 s (a stamp from the future, which means the clocks disagree). Log each drop, at most once per second.
  - A zero stamp means "now", with a warning, as ros2_control's diff drive controller does. Hand tools such as `ros2 topic pub` leave the stamp at zero.
  - One clock for everyone. In the sim, every command source runs with `use_sim_time:=true`. On a real rover, every machine that sends commands keeps its clock synced with the Pi, for example with chrony, and the ESP32 syncs with `rmw_uros_sync_session`. Until it has synced, the ESP32 uses its arrival watchdog alone.
  - The limit will be a profile key, `drive.cmd_max_age_s`. Iteration 1 adds it once the Wi-Fi latency is measured.
- **How:** twist_mux sets `use_stamped: true`, and the three Nav2 nodes set `enable_stamped_cmd_vel: true`. We write the values out rather than rely on the defaults, so a change upstream can't flip them silently. A repo test fails if any parameter file sets either flag to anything else.
- **No transition period.** The contract's rules say to keep the old topic for one iteration where practical. Here nothing reads or writes the old type outside this repo, so we switch in one step.

## Consequences

- **Contract 2.0** changes six rows. It's a breaking change, so the major version goes up, as the contract's rules require.
- **Firmware (iteration 1)** subscribes to `cmd_vel` as `TwistStamped` and applies the stale-command rule. micro-ROS needs memory set aside for the `frame_id` string, which `micro_ros_utilities_create_message_memory` handles. In CDR the header adds 32 bytes with `base_footprint`, which is nothing at 20 Hz.
- **The Unity drive twin** reads `TwistStamped` from the start and applies the same rule on sim time. ROS-TCP-Connector ships `TwistStampedMsg`.
- **Hand-driving gets one more step.** `teleop_twist_keyboard` needs `stamped:=true` and `frame_id:=base_footprint`. `teleop_twist_joy` needs `publish_stamped_twist: true` and `frame: base_footprint`, since its default frame is `teleop_twist_joy`. In the sim, both also need `use_sim_time:=true`. With `ros2 topic pub`, fill `header.frame_id` and leave the stamp at zero. The workspace README shows the keyboard command.
- **Our own sources** (the voice and teleop packages in iteration 4, the policy in iteration 5, the fleet tasks in iteration 6) stamp each command with the node's clock when they make it, not when they publish it.
- **We don't check `frame_id`.** Every command is in `base_footprint` today. A source that wanted another frame would need a new ADR.
