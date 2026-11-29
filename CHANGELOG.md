# Changelog

All notable changes, newest first. Group entries by iteration; note contract version bumps and part revisions.

## Unreleased

### Iteration 0 — Sim first

- Seeded the repository with the design, iteration plan, ROS 2 contract v1.0, parts registry (P01–P23, joints A–K), BOM and design boards.
- Robot profiles with inheritance: `base`, `twinrover_v1`, `twinrover_v1_outdoor`, `variants/scout`; validator in `twinrover_description.profile`.
- URDF generated from the profile, with sensors as plug-in frames.
- `twinrover_bringup` with layered config (base + environment): local EKF and twist_mux arbitration.
- `twinrover_interfaces` with `TofGrid`.
- CI: profile validation and URDF render.
