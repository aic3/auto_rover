# P06 tire

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). Four per rover. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

A rigid ring, Ø 100 × 36 mm over the tread, from the profile's `wheel_radius` and `wheel_width`. Eighteen transverse lugs stand 3 mm proud of a Ø 94 mm base. Six key slots in the bore take the hub's lugs with `latch_clearance`, and one is wider so it goes on one way. Counterbores on both sides take the hub's flange and side ring. A Ø 6 mm hole between two tread lugs lines up with the hub's set screw. Two 3 mm grooves in the tread take O-rings if PLA slips on our floors.

The file refuses to render unless the profile's `materials.flexible` is `PLA`. A TPU tire needs `key_clearance` and isn't drawn yet.

| | |
| --- | --- |
| Size | Ø 100 × 36 mm |
| Print | Flat on its side. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA. The step into the bottom counterbore is a 3 mm overhang, which may sag a little |
| Optional | 2 O-rings per tire, 3 mm cord, about 94 mm inside diameter |

## Export

```bash
cd cad/parts/P06_tire/src
openscad --hardwarnings -o P06_tire_rA_PLA.stl P06_tire.scad
```

## Not measured yet

- The key slot fit is a placeholder until the PLA coupon is measured.
- Grip and slip with PLA tires: iteration 1's system identification measures them.
- Not printed or weighed yet.

## Revisions

- **rA** (2026-12-06): first version, PLA.
