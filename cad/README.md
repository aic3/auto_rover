# CAD

Parametric CAD for every printed part, plus print-ready exports. Work starts in iteration 1; iteration 0 only needs the tolerance coupons.

## Layout

```
cad/
  params/                  Generated from the robot profile; never edit by hand
  coupons/                 Tolerance coupons per material (PLA, TPU, ASA)
  parts/
    P01_tub/
      README.md            What it is, joints it uses, print orientation, current revision
      src/                 CAD source (FreeCAD, build123d or Onshape export)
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
- **Weigh every printed part** and update `mass` in the profile, so the simulation matches the real rover.

## Big binary files

Exports (STL, 3MF, STEP) can grow large. If the repo gets heavy, move `cad/**/export/` to Git LFS. The `.gitattributes` entry is ready but commented out.
