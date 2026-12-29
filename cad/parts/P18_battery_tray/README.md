# P18 battery tray

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. It screws to the tub's floor ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/tub_floor.scad](../../joints/tub_floor.scad).

The tray holds the 3S pack in [docs/bom.md](../../../docs/bom.md), the Tenergy 31084-07 with its board on top. Tenergy lists it as 111 × 73 × 20 mm or 116 × 67 × 20 mm, and the pocket takes either. Our order of 2026-12-17 gives 111 × 73 mm. The pack lies flat in the middle of the P01 tub with its long side across the rover. The center is the only part of the floor that's clear of the pods for 116 mm, since the pods' floor notches and motors take everything past 49 mm from center along the rover.

- **Plate.** 88 × 132 × 3 mm. It rests on all twelve floor bosses, 8 mm above the tub's underside, and four countersunk screws hold it at x = 0. On tub rB they're M3 × 10, into nuts in the tub's underside. On the printed rA they're M3 × 8, into heat-set inserts. Their heads sit flush, so the pack lies on them.
- **Wall.** 2 mm thick and 10 mm tall, around a 75 × 118 mm pocket. The 111 × 73 mm pack has 1 mm beside each long side and 3.5 mm at each end. The 116 × 67 mm pack has 4 mm beside each long side and 1 mm at each end. Each end wall has a 30 mm gap for the leads, so the pack can face either way.
- **Strap slots.** Two 3 × 22 mm slots just outside each long wall, 30 mm either side of center. Each of the two straps, a 20 mm hook-and-loop strap or two cable ties, goes down one slot, under the plate between the bosses, up the slot on the other side and over the pack.
- **Fuse holder ledge.** Each end has a 5 mm ledge past the wall with two 5 × 2 mm slots, for cable ties around the inline fuse holder.

The pack's top is 31 mm above the tub's underside, which leaves 19 mm under the lid for P19 and the wiring. The tray covers the whole floor grid, so P19 and the IMU hang under the lid instead ([issue 164](https://github.com/aic3/auto_rover/issues/164)).

Fit it in this order:

1. On tub rB, push out the thin skin above each of the four pockets at x = 0 with an M3 screw, from above. The nuts go in from below as you screw the plate down in step 3.
2. Thread the straps through their slots and under the plate.
3. Screw the plate down with four countersunk screws: M3 × 10 on tub rB, M3 × 8 on rA. On rB, tip the tub onto its side and hold each nut in its pocket on the tub's underside with a fingertip until its screw catches. An M3 × 8 barely reaches rB's nuts.
4. Put the pack in with its leads through a gap, and tighten the straps over it.
5. Tie the fuse holder to the ledge on the leads' side.

| | |
| --- | --- |
| Size | 88 × 132 × 13 mm |
| Print | Plate on the bed, wall up. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | 2 h 56 min and 39.3 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | 4 × M3 × 10 countersunk and 4 M3 nuts on tub rB, or 4 × M3 × 8 countersunk on rA. Two 20 mm hook-and-loop straps or 4 cable ties, and 2 small cable ties for the fuse holder |

## Export

```bash
cd cad/parts/P18_battery_tray/src
openscad --hardwarnings -o P18_battery_tray_rA_PLA.stl P18_battery_tray.scad
```

## Not measured yet

- The pack's size is from Tenergy's listing and our order. Check the pack against the pocket when it arrives.
- Nobody has tried a strap under the plate yet. The gap is 5 mm tall and 22 mm wide between the bosses.
- The fuse holder's size isn't known yet, so the ledge's slots are a guess.
- Not weighed yet.

## Revisions

- **rA** (2026-12-17): first version, for iteration 1.
