# 0008. OpenSCAD for the printed part CAD

- **Status:** Accepted
- **Date:** 2026-12-06

## Context

Iteration 1 starts the CAD for 23 printed parts (P01 to P23 in [docs/parts.md](../parts.md)). The parts must read their shared numbers from the robot profile ([ADR 0003](0003-profiles-as-single-source-of-truth.md)), and CI should render every part so a broken one fails a check. `cad/README.md` left the tool open: FreeCAD, build123d or Onshape. The tolerance coupons are already OpenSCAD, and the `cad` CI job already installs it.

We looked at three options:

- **OpenSCAD.** Plain text, renders headless, and CI already runs it. It has no real fillets or STEP export, so rounded edges are built from hulls and Minkowski sums.
- **build123d.** Python with a real B-rep kernel, so fillets and STEP export work, and it can read the profile YAML directly. It adds a large dependency to CI.
- **FreeCAD or Onshape.** Easy to adjust by hand, but the files are binary or live outside the repo, which makes them hard to review and hard to tie to the profile.

## Decision

We write every printed part in OpenSCAD, in `cad/parts/<ID>_<name>/src/`. Each part reads its shared numbers from `cad/params/<profile>.scad`, which `twinrover_description.profile --cad` generates, and CI renders it with `--hardwarnings`. The owner chose this on 2026-12-06.

## Consequences

- One tool for coupons and parts, with no new CI dependency.
- A part change is a text diff that reviewers can read.
- No STEP export, so a part someone wants to edit in a GUI tool has to be imported from STL or redrawn. Fillets cost more effort than in a B-rep tool.
- Switching later means redrawing every part written by then, so a new ADR would have to supersede this one.
