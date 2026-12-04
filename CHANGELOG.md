# Changelog

All notable changes, newest first. Group entries by iteration; note contract version bumps and part revisions.

## Unreleased

### Iteration 0 — Sim first

- Added slam_toolbox and Nav2 to `twinrover_navigation`. `navigation:=true` on bringup starts them: slam_toolbox maps from the scan, NavFn plans, Regulated Pure Pursuit follows the path, and the output goes to `cmd_vel/nav` as `Twist`. The footprint, the scan topic and the laser range come from the profile. The profile's `max_speed` and `max_yaw_rate` cap every Nav2 speed, so the outdoor overlay can lower them but nothing can raise them past the profile. A profile with no lidar can't start navigation. The smoke test has a `--navigation` mode, and CI runs it for `twinrover_v1.yaml`.
- Contract v1.1 adds `map` (`nav_msgs/OccupancyGrid`, from slam_toolbox) and says Nav2 and slam_toolbox internal topics aren't part of the contract.
- Accepted [ADR 0005](docs/adr/0005-collision-monitor-without-a-lidar.md) and added the `variants/chassis.yaml` profile, which is `twinrover_v1` with the lidar off. Iteration 1 drives with it until the LD19 arrives in iteration 2. CI smoke-tests it with the other profiles.
- Added `twinrover_navigation`, starting with the Nav2 collision monitor. Bringup now includes it, so `cmd_vel_mux` reaches `cmd_vel` for the first time. It slows the rover so its footprint stays 1 s from contact, and stops it if the scan is missing or more than 1 s old. A lifecycle manager of its own brings it back after a crash. The footprint and the scan topic come from the profile, in `twinrover_navigation/params.py`. A profile with no lidar, such as the iteration-1 chassis, passes commands through instead ([ADR 0005](docs/adr/0005-collision-monitor-without-a-lidar.md)). `twinrover_description.profile` gained `launch_profile()` and `config_layers()`, and all three launch files use them, so `profile:=` also takes a name such as `variants/scout.yaml`. The smoke test checks that the collision monitor is active and publishes `cmd_vel` as `Twist`.
- Fixed bringup config that never loaded. rclcpp reads a bare `ekf_filter_node:` key as `/ekf_filter_node`, so under `/rover_1` the EKF and twist_mux ran on their defaults, and twist_mux muxed no inputs. Every node key now starts with `/**/`, and a repo test checks it. twist_mux now publishes `geometry_msgs/Twist` on `cmd_vel_mux` as contract v1.0 says, where its default is `TwistStamped`. The bringup smoke test checks both: twist_mux and the EKF subscribe to their inputs, and `cmd_vel_mux` carries `Twist`.
- Added status reviews. Each merged PR ends with a review in `docs/status/` that covers what the stage did, what changed since the previous review, and what's left on the roadmap. `tools/roadmap_status.py` builds the roadmap part from `docs/iterations.md`, and the `status-review` skill has the steps. Before a merge, `tools/unreviewed_changes.sh` lists anything that changed after the last code review other than `docs/status/` and clean merges from `main`.
- Profiles are found and listed in one place. `twinrover_description.profile` gained `profiles_dir()`, `find_profile()`, `--list` and `--get`, and the generator, gate runner, CI and smoke test all use them.
- The gate runner reads the rover's namespace from the profile, subscribes to ground truth with a best-effort QoS, and records the ground-truth frame in the run log. Its per-goal logic is now plain functions with unit tests. Gate files are loaded in one place, and the gate scorer reads each course's goal count from the course files.
- CI runs on a push to any branch, and once per commit: pull requests from this repo skip the duplicate `pull_request` run, while fork PRs keep it. The bringup smoke test checks that each topic has a publisher.
- Added two Claude Code skills: `pr-review` reviews a PR against this repo's rules and posts the findings, and `steward` takes a PR from opened to merged. `CLAUDE.md` records the owner's rule that Claude reviews, follows up and merges every PR it opens.
- Added `twinrover_eval`: a seeded course generator (clutter, rooms and slalom), the six iteration-0 courses, a gate runner that drives Nav2 through a course, and gate scoring. Courses are checked for clearance against the rover's footprint.
- Added tests for the profile loader and a `footprint()` helper that gives the rover's size and turning radius from its profile.
- CI now runs the Python tests, builds the workspace with colcon in a ROS 2 Lyrical container, runs `colcon test`, and launches bringup for every buildable profile.
- Added a writing style (US English, plain words) to CONTRIBUTING.md, a `CLAUDE.md` that applies it to Claude Code, and a CI prose check, `tools/check_prose.py`. Converted the existing British spellings.
- Took GNSS out of the v1 platform. RTK GNSS is now an optional add-on for later ([ADR 0004](docs/adr/0004-gnss-as-optional-add-on.md)), and in iteration 7 the rover uses lidar SLAM outdoors. The BOM still lists the GNSS board and the Pi camera as later-phase items, so a v1 rover comes to about $640.
- Seeded the repository with the design, iteration plan, ROS 2 contract v1.0, parts registry (P01–P23, joints A–K), BOM and design boards.
- Robot profiles with inheritance: `base`, `twinrover_v1`, `twinrover_v1_outdoor`, `variants/scout`; validator in `twinrover_description.profile`.
- URDF generated from the profile, with sensors as plug-in frames.
- `twinrover_bringup` with layered config (base + environment): local EKF and twist_mux arbitration.
- `twinrover_interfaces` with `TofGrid`.
- CI: profile validation and URDF render.
