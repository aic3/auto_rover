# 0003. Robot profiles are the single source of truth

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The same numbers (wheel radius, track, sensor poses, sensor rates and noise) appear in the CAD, the URDF, the Unity twins, the firmware and the runtime config. The project will grow to several rover variants and many sensor changes. Copies of those numbers drift apart, and a drifted twin breaks sim-to-real transfer.

## Decision

Each rover is described by one YAML profile in `ros2_ws/src/twinrover_description/profiles/`. Profiles inherit with `extends`, so a variant states only what differs. The URDF is generated from the profile; Unity twins, CAD parameters and launch files read it too. A schema version and a validator (`twinrover_description.profile --check`) run in CI.

## Consequences

- A new variant or sensor change is a profile edit, not a code change.
- Measurements from the real rover (masses, encoder counts, noise) go into the profile once and reach every consumer.
- Changing the profile format means bumping `schema_version` and updating the validator and every consumer together.
