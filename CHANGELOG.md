# Changelog

All notable changes, newest first. Group entries by iteration; note contract version bumps and part revisions.

## Unreleased

### Iteration 0 — Sim first

- GNSS removed from the v1 platform and made an optional add-on ([ADR 0004](docs/adr/0004-gnss-as-optional-add-on.md)). Iteration 7 now localizes outdoors with lidar SLAM. BOM keeps GNSS and the Pi camera as later-phase items; v1 rover about $640.
- Seeded the repository with the design, iteration plan, ROS 2 contract v1.0, parts registry (P01–P23, joints A–K), BOM and design boards.
- Robot profiles with inheritance: `base`, `twinrover_v1`, `twinrover_v1_outdoor`, `variants/scout`; validator in `twinrover_description.profile`.
- URDF generated from the profile, with sensors as plug-in frames.
- `twinrover_bringup` with layered config (base + environment): local EKF and twist_mux arbitration.
- `twinrover_interfaces` with `TofGrid`.
- CI: profile validation and URDF render.
