# P27 pod nut holder

Revision **rA**. A workshop tool, not part of the rover. It holds the four M3 nuts in a P04 rC pod's flange while you drive joint C's screws through the tub wall ([cad/joints/joint_C.scad](../../joints/joint_C.scad)). The owner asked for it on 2026-12-30, since the flange's nut pockets are the nut plus 0.3 mm and a nut can drop out of a pocket that faces down.

A 2.4 mm plate covers the flange's inner face above the motor, and four round pins go into the nut pockets. Each pin stops 0.1 mm short of its nut, which sits against the pocket's roof, so the nut can't fall back out. The pins are 5.7 mm across, 0.1 mm under the pocket's 5.8 mm across the flats, so the holder stays on by itself. A hole through each pin lets the screw's tip pass. A 16 × 12 mm tab stands above the flange's top, inside the open tub, so you can pull the holder off once the screws are in.

| | |
| --- | --- |
| Size | 39.8 × 33.5 × 5.3 mm |
| Print | Plate on the bed, pins up. No supports. 0.2 mm layers, PLA |
| Slicer estimate | Two holders on one plate: 33 min 48 s and 5.95 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | None |

## Export

```bash
cd cad/parts/P27_nut_holder/src
openscad --hardwarnings -o P27_nut_holder_rA_PLA.stl P27_nut_holder.scad
```

## Use

1. With the pod in its slot and the flange flat on the wall, drop an M3 nut into each of the four pockets.
2. Press the holder onto the flange, pins into the pockets and the tab up, until the plate sits flat on the flange.
3. Drive the four M3 × 8 countersunk screws from outside the wall into the nuts.
4. Pull the holder off by its tab.

`tools/test_parts.py` checks that the pins go into the pod's pockets and stop just short of the nuts, that a holder 0.3 mm off center won't go on, and that the plate clears the motor can.

## Not measured yet

- Two printed on 2026-12-30. The owner fitted the four corners on 2026-12-31 but hasn't said whether the holder was used or how it fit, so the pins' fit in the pockets isn't confirmed.

## Revisions

- **rA** (2026-12-30): first version.
