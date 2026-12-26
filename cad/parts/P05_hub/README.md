# P05 dished wheel hub

Revision **rC**, not printed yet. The four hubs on the rover are rB, which take heat-set inserts. Four per rover, plus four side rings. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

The hub is a cup. Its face flange sits in the tire's outboard counterbore, its rim carries the tire, and the motor pod (P04) nests inside the rim. Six lugs on the rim drive the tire. The lug at 0° is 6 mm wide and the others 4 mm, which fixes the tire's rotation. The side ring is 2 mm larger across than the flange and screws onto the rim's open end. A tire put on flipped won't take it, so the tire's access hole always lines up with the set screw. The gearmotor's D-shaft goes into the center boss, and an M3 set screw bears on the flat. Since rC the set screw and the side ring's screws go into captured M3 nuts, not heat-set inserts, so you don't need a soldering iron. You reach it with a hex key through the hole in the tire and the rim.

| | |
| --- | --- |
| Size | Hub Ø 89.9 × 33 mm, side ring Ø 91.9 × 3 mm (STL bounding boxes) |
| Print | Hub face down (dish up), ring flat. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Hardware per wheel | 1 M3 × 8 cup-point set screw, 3 × M3 × 8 button head screws for the side ring, 4 M3 hex nuts (ISO 4032, 5.5 mm across the flats). rB took 4 M3 × 5.7 heat-set inserts instead of the nuts. The ring's screw heads turn 3 mm from the tub wall, so a 3 mm socket head would rub it |

## Export

```bash
cd cad/parts/P05_hub/src
openscad --hardwarnings -o P05_hub_rC_PLA.stl P05_hub.scad
openscad --hardwarnings -D 'piece="ring"' -o P05_side_ring_rC_PLA.stl P05_hub.scad
```

## Assembly (rC)

1. Slide a nut into each of the three pockets inside the rim, near its open end. They open toward the hub's center, and each nut stops on a corner, centered on its screw hole.
2. Drop the fourth nut into the slot in the top of the center boss, beside the shaft hole.
3. From outside, through the 6 mm hole in the rim, thread the set screw two turns into that nut with a 1.5 mm hex key. That holds the nut while you handle the hub, and the screw's tip stays clear of the shaft hole.
4. Put the tire on, then the side ring, and fasten the ring with the three button head screws into their nuts.
5. Slide the wheel onto the shaft, flat toward the set screw, and tighten the set screw onto the flat through the tire's hole. Snug it, about a quarter turn after it touches. Don't crank it.
6. Check the set screws after the first few drives, and again after a long run. PLA relaxes a little under steady pressure, so a set screw can lose some of its grip.

## Reliability

Checked in the CAD for rC, with the shaft and motor numbers that are still from the seller's drawing.

- **The set screw's nut can't pull out.** Tightening pushes the nut outward, against 2.5 mm of plastic between the slot and the boss's surface. An insert holds only by its grip in the plastic. The nut also can't turn, because its flats sit against the slot's sides. `joint_D.scad` asserts each of these walls, and `tools/test_parts.py` checks that the nut fits and has plastic behind it.
- **The boss grows from 16 to 18 mm across** to give that 2.5 mm wall. The pod's front stays 1 mm from the boss's end, so nothing else moves.
- **Layer direction.** The hub prints face down, so the set screw's push and the nut's load run along the layers, not across them. That's the strong direction for a print.
- **The ring screws' nuts** pull toward the ring when you tighten them, so the 1.2 mm of plastic above each nut is squeezed between the nut and the ring, not pulled off.
- **Drive torque.** The D-flat carries the motor's torque, and the set screw keeps the flat pressed against the shaft. The 130 RPM motor is rated at 1 kg·cm. Its stall torque isn't listed, but JGA25-370 motors of this kind usually stall at around 4 to 5 kg·cm, about 0.45 N·m. At stall that's about 15 MPa on the flat's 8.6 mm of contact, under PLA's roughly 50 MPa. That's fine for short stalls. A wheel held stalled for a long time could wear the flat, so the firmware's current limit matters.
- **The weak point is a loose set screw.** If it backs off, the shaft can rock and round out the flat. That's why step 6 says to check them. We don't use threadlocker, because many threadlockers crack PLA.

## Test fit

On 2026-12-11 the owner printed one rA hub, one rA side ring and one P06 tire on the Prusa i3 MK3S at the measured slot fit, `latch_clearance` 0.10 mm. The tire went onto the rim, a tight fit. We keep it, since a tight tire doesn't rattle on the rim. The six lugs carry the torque, and the flange and side ring hold the tire on. The side ring's fit in the tire's inboard counterbore isn't confirmed yet, since it needs the M3 screws to fasten.

PrusaSlicer estimated 4 h 16 min and 48.6 g for the hub and 47 min and 9.5 g for the ring. If a tire is too hard to push on, sand the rim's outer face lightly.

That print used PrusaSlicer's Generic PLA temperatures, 215 °C for the first layer and 210 °C after, and left a few strings. For the other three wheels we propose 205 °C after the first layer, which stays at 215 °C. It's not yet confirmed that this cuts the strings.

## Not measured yet

- The shaft is a placeholder: a 4 mm D-shaft, 3.5 mm across the flat, 12 mm into the boss (`SHAFT_*` in `joint_D.scad`). It's common on JGA25-370 gearmotors. The motors arrived on 2026-12-23, and a test fit on 2026-12-24 put one shaft about 9 mm past the pod's front, judged from a photo. It's not measured.
- Since rB, the D-bore is drawn at the shaft's nominal size, 4.0 mm with a 3.5 mm flat, because `hole_offset` is 0.00 mm. The coupon only shows that an M3 screw passes, and a ground 4.0 mm shaft may not. If the shaft won't go in, trim the bore with a hobby knife or a small file, keeping the flat. A 4.0 mm drill would cut the flat away. Don't force the shaft, or the boss can split.
- rC's nut slots are the nut's size plus 0.3 mm, as in the lid's nut pockets (joint J). Nobody has printed one yet. The slot fit, `latch_clearance`, is measured: 0.10 mm, from the snug fit in the `+10` slot of the 2026-12-06 coupon. The hole fit, `hole_offset`, is measured too: 0.00 mm, since an M3 screw fit the `0` hole of the same coupon.
- Not weighed yet.

## Revisions

- **rC** (2026-12-26): captured M3 nuts replace the four heat-set inserts, so the hub needs no soldering iron. The set screw's nut drops into a slot in the boss, and the boss grows from 16 to 18 mm across to keep 2.5 mm of plastic behind it. Each ring screw's nut slides into a pocket in its boss. PrusaSlicer 2.7.2 estimates 4 h 21 min and 48.8 g for the hub, and 47 min and 9.5 g for the ring, which doesn't change. Asked for by the owner, who found the inserts hard to set. Not printed yet.
- **rB** (2026-12-14): `hole_offset` is measured at 0.00 mm, down from the 0.20 mm placeholder. The D-shaft bore is 4.0 mm, not 4.2 mm, and the set-screw and side-ring screw holes are 3.0 mm, not 3.2 mm. The rA hub and side ring printed on 2026-12-11 still fit the tire. Their screw holes and D-bore are just 0.2 mm looser than we'd draw them now.
- **rA** (2026-12-06): first version.
