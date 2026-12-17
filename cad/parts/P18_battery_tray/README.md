# P18 battery tray

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. It screws to the tub floor's inserts ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/tub_floor.scad](../../joints/tub_floor.scad).

The tray holds the 3S pack in [docs/bom.md](../../../docs/bom.md), the Tenergy 31084-07 with its board on top, 111 × 73 × 20 mm. The pack lies flat in the middle of the P01 tub with its long side across the rover. The center is the only part of the floor that's clear of the pods for 111 mm, since the pods' floor notches and motors take everything past 49 mm from center along the rover.

- **Plate.** 88 × 132 × 3 mm. It rests on all twelve floor bosses, 8 mm above the tub's underside, and four countersunk M3 × 8 screws go into the inserts at x = 0. Their heads sit flush, so the pack lies on them.
- **Wall.** 2 mm thick and 10 mm tall, around a 75 × 113 mm pocket that leaves 1 mm around the pack. Each end wall has a 30 mm gap for the leads, so the pack can face either way.
- **Strap slots.** Two 3 × 22 mm slots on each side of the pack, 30 mm either side of center. A 20 mm hook-and-loop strap, or two cable ties, goes down one slot, under the plate between the bosses, up the other slot and over the pack.
- **Fuse holder ledge.** Each end has a 7.5 mm ledge past the wall with two 5 × 2.5 mm slots, for cable ties around the inline fuse holder.

The pack's top is 31 mm above the tub's underside, which leaves 19 mm under the lid for P19 and the wiring. The profile puts the IMU at 10 mm above the axle, which is inside the pack now, so P19 has to move it.

Fit it in this order:

1. Thread the straps through their slots and under the plate.
2. Screw the plate down with four M3 × 8 countersunk screws.
3. Put the pack in with its leads through a gap, and tighten the straps over it.
4. Tie the fuse holder to the ledge on the leads' side.

| | |
| --- | --- |
| Size | 88 × 132 × 13 mm |
| Print | Plate on the bed, wall up. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | 2 h 59 min and 39.2 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | 4 × M3 × 8 countersunk. A 20 mm hook-and-loop strap or 4 cable ties, and 2 small cable ties for the fuse holder |

## Export

```bash
cd cad/parts/P18_battery_tray/src
openscad --hardwarnings -o P18_battery_tray_rA_PLA.stl P18_battery_tray.scad
```

## Not measured yet

- The pack's size is from Tenergy's order page. Check the pack against the pocket when it arrives.
- Nobody has tried a strap under the plate yet. The gap is 5 mm tall and 22 mm wide between the bosses.
- The fuse holder's size isn't known yet, so the ledge's slots are a guess.
- Not weighed yet.

## Revisions

- **rA** (2026-12-17): first version, for iteration 1.
