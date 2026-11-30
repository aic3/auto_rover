# Environment overlays

Config is layered: `config/base/` applies to every rover, and `config/env/<environment>/` adds or overrides parameters for the profile's `environment` (`indoor` or `outdoor`). Later layers win.

- `indoor/`: slam_toolbox and Nav2 settings for mapped indoor spaces (iteration 2).
- `outdoor/`: slam_toolbox settings for outdoors, plus lower speed and tilt limits (iteration 7). If you fit the GNSS add-on, its global EKF, `navsat_transform` and rolling global costmap go here too.

To add an environment (for example `lab` with motion-capture ground truth), create `config/env/lab/`, add the value to `ENVIRONMENTS` in `twinrover_description/profile.py`, and note it in `docs/design.md`.
