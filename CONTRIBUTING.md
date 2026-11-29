# Contributing

This project grows in iterations ([docs/iterations.md](docs/iterations.md)) and keeps sim and rover in step. The recipes below are the expected way to change things, so additions land in predictable places.

## Workflow

- Work on a branch named `it<N>/<short-topic>` (e.g. `it1/motor-pid`) or `fix/<topic>`; open a pull request to `main`.
- One iteration = one GitHub milestone; each checklist item in the iteration plan is an issue.
- Fill in the PR template. CI must pass: profile validation and URDF render.
- Add a line to [CHANGELOG.md](CHANGELOG.md) under "Unreleased".
- Decisions that are hard to reverse or cross subsystems get an ADR ([docs/adr/](docs/adr/)).

## Add a sensor

1. **Profile:** add an entry under `sensors:` in `base.yaml` (or only in the variant that has it): `type`, `model`, `enabled`, `parent`, `xyz`, `rpy`, `topic`, `params`.
2. **New sensor type?** Add it to `KNOWN_SENSOR_TYPES` in `twinrover_description/profile.py` and a `<type>_visual` macro plus one dispatch line in `urdf/sensors/sensor_frames.xacro`.
3. **Contract:** add its topic to [docs/ros2-contract.md](docs/ros2-contract.md) (minor version bump).
4. **Firmware or driver:** a new component in `firmware/components/` or config in the relevant ROS package.
5. **Unity twin:** one class in `Packages/com.twinrover.sim/Runtime/Sensors/`, reading `params` from the profile.
6. **Printed mount:** a new part ID in [docs/parts.md](docs/parts.md) if it needs one.

## Add a rover variant

1. Create `profiles/variants/<name>.yaml` with `extends: ../twinrover_v1.yaml` and only the differences.
2. Run the profile check. Launch with `profile:=<path>`; no code changes needed.
3. If drive geometry changes, system-identify the new variant and record the values in its profile.

## Add or change a printed part

1. New part: take the next free ID in [docs/parts.md](docs/parts.md); create `cad/parts/<ID>_<name>/`.
2. Changed fit or joint: bump the revision letter, update both sides of the joint, note it in the part README and CHANGELOG.
3. Weigh the printed part and update `mass` in the profile.

## Change the ROS 2 contract

Edit [docs/ros2-contract.md](docs/ros2-contract.md) first. Additive change: minor version. Breaking change: major version plus an ADR. Update firmware, Unity twins and the CHANGELOG in the same PR.

## Add an environment or config overlay

Add `ros2_ws/src/twinrover_bringup/config/env/<name>/`, add the name to `ENVIRONMENTS` in `profile.py`, and document it in [docs/design.md](docs/design.md). Base config stays in `config/base/`; overlays only override.

## Add a ROS 2 package

Name it `twinrover_<area>` and add it to the package table in [ros2_ws/README.md](ros2_ws/README.md). Planned packages and their iterations are listed there.
