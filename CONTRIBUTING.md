# Contributing

This project grows in iterations ([docs/iterations.md](docs/iterations.md)) and keeps sim and rover in step. The recipes below are the expected way to change things, so additions land in predictable places.

## Workflow

- Work on a branch named `it<N>/<short-topic>` (e.g. `it1/motor-pid`) or `fix/<topic>`; open a pull request to `main`.
- One iteration = one GitHub milestone; each checklist item in the iteration plan is an issue.
- Fill in the PR template. CI must pass: profile validation, URDF render and the prose check.
- Add a line to [CHANGELOG.md](CHANGELOG.md) under "Unreleased".
- Decisions that are hard to reverse or cross subsystems get an ADR ([docs/adr/](docs/adr/)).

## Writing style

Everything we write goes in this repository's voice: docs, ADRs, code comments, YAML comments, commit messages, and PR and issue text. Write it the way you'd explain it to a teammate. That applies whether a person or a tool wrote the first draft.

- **US English.** color, center, meter, gray, tire, aluminum, license, favor, behavior, catalog. Use -ize (randomize, quantize, organize), -yze (analyze) and a single l (modeled, labeling, traveled).
- **Plain words.** Say "use", not "utilize" or "leverage". Drop filler such as "in order to", "it's worth noting" and "seamless". Skip hype words like "cutting-edge", "game-changer" and "state-of-the-art". If something is good, say what it does. <!-- prose-ok: lists the words to avoid -->
- **Full sentences in prose.** One idea per sentence, and keep most sentences short. Don't chain clauses with semicolons. Tables, checklists and code comments can stay terse.
- **Talk to the reader.** Write "we" for project decisions ("We print in PLA first") and "you" for instructions ("Run the profile check").
- **Be concrete.** Give numbers with units (12 m, 0.5 s, about $250), name the part or file, and say what's measured versus proposed.
- **Sentence-case headings**, ISO dates (2026-11-29), SI units with a space before the symbol.
- **No emoji or exclamation marks** in docs.

CI runs `python3 tools/check_prose.py`, which flags British spellings and the filler phrases above. It can't judge tone, so reviewers still read for that. If a line has to keep a flagged word, such as a product name or a quote, add `prose-ok` to that line.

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

In every ROS parameter file, start each node key with `/**/`, for example `/**/twist_mux:`. Rovers run under a namespace, and rclcpp reads a bare `twist_mux:` as `/twist_mux`, so the node under `/rover_1` would silently ignore the file. `tools/test_ros_config_keys.py` checks this.

Contract 2.0 sends velocity commands as `geometry_msgs/TwistStamped` ([ADR 0007](docs/adr/0007-stamped-velocity-commands.md)), which is also the default for twist_mux and Nav2. We still write it out, `use_stamped: true` for twist_mux and `enable_stamped_cmd_vel: true` for every Nav2 node that sends or receives `cmd_vel`, so an upstream change can't flip it. A new command source stamps each command when it makes it. `tools/test_ros_config_keys.py` checks the flags, and the bringup smoke test checks the type on `cmd_vel/nav`, `cmd_vel_mux` and `cmd_vel` and that the header gets through. Stamp commands in `base_footprint`.

## Add a ROS 2 package

Name it `twinrover_<area>` and add it to the package table in [ros2_ws/README.md](ros2_ws/README.md). Planned packages and their iterations are listed there.
