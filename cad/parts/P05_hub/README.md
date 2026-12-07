# P05 dished wheel hub

Revision **rA**. Four per rover, plus four side rings. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

The hub is a cup. Its face flange sits in the tire's outboard counterbore, its rim carries the tire, and the motor pod (P04) nests inside the rim. Six lugs on the rim drive the tire. The lug at 0° is 6 mm wide and the others 4 mm, which fixes the tire's rotation. The side ring is 1 mm larger than the flange and screws onto the rim's open end. A tire put on flipped won't take it, so the tire's access hole always lines up with the set screw. The gearmotor's D-shaft goes into the center boss, and an M3 set screw in a radial insert bears on the flat. You reach it with a hex key through the hole in the tire and the rim.

| | |
| --- | --- |
| Size | Hub Ø 89.7 × 33 mm, side ring Ø 89.7 × 3 mm |
| Print | Hub face down (dish up), ring flat. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Hardware per wheel | 1 M3 × 8 set screw, 3 × M3 × 8 screws, 4 M3 heat-set inserts |

## Export

```bash
cd cad/parts/P05_hub/src
openscad --hardwarnings -o P05_hub_rA_PLA.stl P05_hub.scad
openscad --hardwarnings -D 'piece="ring"' -o P05_side_ring_rA_PLA.stl P05_hub.scad
```

## Not measured yet

Print one hub, one ring and one tire and check they fit before you print four. The tire slides onto the rim with the slot fit, `latch_clearance`, which the coupon measures on a 5 mm tab. Shrinkage on the Ø 84 mm rim can be larger.


- The shaft is a placeholder: a 4 mm D-shaft, 3.5 mm across the flat, 12 mm into the boss (`SHAFT_*` in `joint_D.scad`). It's common on JGA25-370 gearmotors. Measure ours before printing four.
- The hole and insert fits are placeholders until the PLA coupon's holes and bores are measured: 0.20 mm on holes and a 4.10 mm insert bore (`cad/lib/fits.scad`). The render says so. The slot fit, `latch_clearance`, is measured: 0.10 mm, from the 2026-12-06 coupon. The tab fit snugly in the `+10` slot, the narrowest on that coupon, so test-fit one tire on one hub before you print four.
- Not printed or weighed yet.

## Revisions

- **rA** (2026-12-06): first version.
