# P06 tire

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). Four per rover. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

A rigid ring, Ø 100 × 36 mm over the tread, from the profile's `wheel_radius` and `wheel_width`. Eighteen transverse lugs stand 3 mm proud of a Ø 94 mm base. Six key slots in the bore take the hub's lugs with `latch_clearance`, and one is wider, which fixes its rotation. The outboard counterbore takes the hub's flange and the 1 mm larger inboard one the side ring, so it only assembles one way round. A Ø 6 mm hole between two tread lugs lines up with the hub's set screw. Two grooves through the tread lugs take 4 mm cord O-rings if PLA slips on our floors. The grooves are off center, at 18 mm and 27 mm from the outboard face, to stay clear of the access hole.

The file refuses to render unless the profile's `materials.flexible` is `PLA`. A TPU tire needs `key_clearance` and isn't drawn yet.

| | |
| --- | --- |
| Size | Ø 100 × 36 mm |
| Print | Flat on its side. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA. The step into the bottom counterbore is a 3 mm overhang, which may sag a little |
| Optional | 2 O-rings per tire, 4 mm cord, about 90 mm inside diameter, so they stretch about 5 % onto the Ø 94 mm groove floor and stand 1 mm proud of the tread |

## Export

```bash
cd cad/parts/P06_tire/src
openscad --hardwarnings -o P06_tire_rA_PLA.stl P06_tire.scad
```

## Not measured yet

Print one tire with one hub and ring and check the fit before you print four (see the P05 README).


- The slot fit is measured: `latch_clearance` is 0.10 mm, from the 2026-12-06 coupon. The tab fit snugly in the `+10` slot, the narrowest on that coupon, so test-fit one tire first.
- Grip and slip with PLA tires: iteration 1's system identification measures them.
- Not printed or weighed yet.

## Revisions

- **rA** (2026-12-06): first version, PLA.
