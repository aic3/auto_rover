# CAD

Parametric CAD for every printed part, plus print-ready exports. Parts are written in OpenSCAD ([ADR 0008](../docs/adr/0008-openscad-for-part-cad.md)). Work starts in iteration 1; iteration 0 only needs the tolerance coupons.

## Layout

```
cad/
  params/                  Generated from the robot profile; never edit by hand
  coupons/                 Tolerance coupons per material (PLA, TPU, ASA)
  parts/
    P01_tub/
      README.md            What it is, joints it uses, print orientation, current revision
      src/                 OpenSCAD source (ADR 0008)
      export/
        P01_tub_rA_PLA.3mf
        P01_tub_rB_ASA.3mf
    P02_lid_deck/
    ...
  assemblies/              Assembly files referencing parts by ID
```

## Rules that keep it maintainable

- **Part IDs are permanent.** `P01`–`P23` are assigned in [docs/parts.md](../docs/parts.md). A new part takes the next free number; a retired part keeps its number, marked retired. Never reuse an ID.
- **Revisions are letters.** A change that alters fit or a joint bumps the revision (`rA` → `rB`) and gets a line in the part's README and in the CHANGELOG.
- **Material is in the export name**, because PLA and ASA prints use different tolerance offsets.
- **Dimensions come from the profile.** Shared numbers (wheel radius, wheelbase, track, tub size, sensor poses) are read from the profile, so the CAD, URDF and Unity twin cannot drift apart. Generate `params/` with the profile tool; don't hand-edit it.
- **Joints are interfaces.** Joints A–K in [docs/parts.md](../docs/parts.md) are the contract between parts. Change one side of a joint only together with the other.
- **Every part fits the Prusa i3 MK3S,** 250 × 210 × 210 mm ([ADR 0009](../docs/adr/0009-pla-for-every-part-for-now.md)). Slice with PrusaSlicer's "Original Prusa i3 MK3S & MK3S+" printer profile. A file sliced for the MK3 makes the printer warn "sliced for another printer". `tools/test_parts.py` renders each part in CI and checks it. Add a new part to its `PIECES` table.
- **Shared joint geometry lives in `joints/`,** one file per joint, included by the parts on both sides. **Fits** come from `lib/fits.scad`, which reads the profile and falls back to placeholders until the coupon is measured.
- **Weigh every printed part** and update `mass` in the profile, so the simulation matches the real rover.

## Shared numbers

`cad/params/<profile>.scad` holds the numbers a part shares with the URDF and the Unity twin: wheel size, wheelbase, track, tub and shell size, sensor poses, and the fits measured with the coupons. Lengths are in mm and angles in degrees. A fit that hasn't been measured yet is `undef`, so each part says what it falls back to. A part reads them with:

```openscad
include <../../../params/twinrover_v1.scad>
```

After you change a profile, regenerate them. `test_profile.py` fails until you do.

```bash
cd ros2_ws/src/twinrover_description
PYTHONPATH=. python3 -m twinrover_description.profile profiles --cad ../../../cad/params
```

## Big binary files

Exports (STL, 3MF, STEP) can grow large. If the repo gets heavy, move `cad/**/export/` to Git LFS. The `.gitattributes` entry is ready but commented out.
