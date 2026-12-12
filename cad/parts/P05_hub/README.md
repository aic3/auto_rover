# P05 dished wheel hub

Revision **rA**. Four per rover, plus four side rings. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

The hub is a cup. Its face flange sits in the tire's outboard counterbore, its rim carries the tire, and the motor pod (P04) nests inside the rim. Six lugs on the rim drive the tire. The lug at 0° is 6 mm wide and the others 4 mm, which fixes the tire's rotation. The side ring is 2 mm larger across than the flange and screws onto the rim's open end. A tire put on flipped won't take it, so the tire's access hole always lines up with the set screw. The gearmotor's D-shaft goes into the center boss, and an M3 set screw in a radial insert bears on the flat. You reach it with a hex key through the hole in the tire and the rim.

| | |
| --- | --- |
| Size | Hub Ø 89.9 × 33 mm, side ring Ø 91.9 × 3 mm (STL bounding boxes) |
| Print | Hub face down (dish up), ring flat. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Hardware per wheel | 1 M3 × 8 set screw, 3 × M3 × 8 screws, 4 M3 heat-set inserts |

## Export

```bash
cd cad/parts/P05_hub/src
openscad --hardwarnings -o P05_hub_rA_PLA.stl P05_hub.scad
openscad --hardwarnings -D 'piece="ring"' -o P05_side_ring_rA_PLA.stl P05_hub.scad
```

## Test fit

On 2026-12-11 the owner printed one hub, one side ring and one P06 tire on the Prusa i3 MK3S at the measured slot fit, `latch_clearance` 0.10 mm. The tire went onto the rim, a tight fit. We keep it, since a tight tire doesn't rattle on the rim. The six lugs carry the torque, and the flange and side ring hold the tire on. The side ring's fit in the tire's inboard counterbore isn't confirmed yet, since it needs the M3 screws to fasten.

PrusaSlicer estimated 4 h 16 min and 48.6 g for the hub and 47 min and 9.5 g for the ring. If a tire is too hard to push on, sand the rim's outer face lightly.

That print used PrusaSlicer's Generic PLA temperatures, 215 °C for the first layer and 210 °C after, and left a few strings. For the other three wheels we propose 205 °C after the first layer, which stays at 215 °C. It's not yet confirmed that this cuts the strings.

## Not measured yet

- The shaft is a placeholder: a 4 mm D-shaft, 3.5 mm across the flat, 12 mm into the boss (`SHAFT_*` in `joint_D.scad`). It's common on JGA25-370 gearmotors. Measure ours before you fit the motors.
- The hole and insert fits are placeholders until the PLA coupon's holes and bores are measured: 0.20 mm on holes and a 4.10 mm insert bore (`cad/lib/fits.scad`). The render says so. The slot fit, `latch_clearance`, is measured: 0.10 mm, from the snug fit in the `+10` slot of the 2026-12-06 coupon.
- Not weighed yet.

## Revisions

- **rA** (2026-12-06): first version.
