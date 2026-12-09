# Environment overlays

Config is layered: `config/base/` applies to every rover, and `config/env/<environment>/` adds or overrides parameters for the profile's `environment` (`indoor` or `outdoor`). Later layers win.

This folder holds the overlays for bringup's own configs, the EKF and twist_mux. Their only one so far would be the GNSS add-on: its global EKF and `navsat_transform` go in `outdoor/` here. The slam_toolbox, Nav2 and tilt guard overlays are in `twinrover_navigation/config/env/`, with the same layering: `outdoor/` there has the lower speeds, the tilt limits and slam_toolbox's outdoor settings (iteration 7).

To add an environment (for example `lab` with motion-capture ground truth), create `config/env/lab/`, add the value to `ENVIRONMENTS` in `twinrover_description/profile.py`, and note it in `docs/design.md`.
