# Architecture decision records

Short records of decisions that shape the project, so later changes know what they are changing and why.

- Copy [template.md](template.md) to `NNNN-short-title.md` with the next number.
- Write one when a decision is hard to reverse, affects more than one subsystem, or changes the ROS 2 contract, a joint, or the iteration plan.
- Never delete an ADR. To change course, write a new one that supersedes it and mark the old one "Superseded by NNNN".

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-ros2-contract-as-spine.md) | One ROS 2 contract for sim, rover and replay | Accepted |
| [0002](0002-pla-first-asa-for-outdoor.md) | PLA for iterations 0–6, ASA for outdoor | Accepted, TPU part superseded by 0009 |
| [0003](0003-profiles-as-single-source-of-truth.md) | Robot profiles are the single source of truth | Accepted |
| [0004](0004-gnss-as-optional-add-on.md) | No GNSS in v1; RTK GNSS is an optional add-on | Accepted |
| [0005](0005-collision-monitor-without-a-lidar.md) | The collision monitor passes commands through on a rover with no lidar | Accepted |
| [0006](0006-per-rover-tf-topics.md) | Each rover has its own TF topics, with the same frame names on every rover | Accepted |
| [0007](0007-stamped-velocity-commands.md) | Velocity commands are `TwistStamped` (contract 2.0) | Accepted (delegated) |
| [0008](0008-openscad-for-part-cad.md) | The printed parts are written in OpenSCAD | Accepted |
| [0009](0009-pla-for-every-part-for-now.md) | Every part prints in PLA on the Prusa i3 MK3S for now, TPU parts included | Accepted |
| [0010](0010-one-saved-map-for-the-fleet.md) | The rovers of a fleet localize in one saved map | Accepted |
| [0011](0011-own-protocol-for-the-esp32-link.md) | The ESP32 talks to the Pi with our own serial and UDP protocol, not micro-ROS | Accepted |
