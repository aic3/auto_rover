# P05 dished wheel hub

Revision **rC**, with four printed on 2026-12-26 and 27. They replace the rB hubs, which took heat-set inserts. All four were fitted on 2026-12-31, and the owner reported that the wheels turn and the fit is right. Four per rover, plus four side rings. Joint D ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_D.scad](../../joints/joint_D.scad).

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

Keep the hub dish up, open end on top, until screws hold the nuts.

1. Slide a nut into each of the three pockets inside the rim, near its open end. They open toward the hub's center, and each nut stops on a corner, centered on its screw hole.
2. Drop the fourth nut into the slot in the top of the center boss, beside the shaft hole.
3. Start the set screw by hand from inside the cup: hold it against the boss's outer face, in line with the hole, and turn it into the nut. Then turn it two more turns with a 1.5 mm hex key through the 6 mm hole in the rim. That holds the nut, and the screw's tip stays clear of the shaft hole.
4. Put the tire on, then the side ring. Start each button head screw while a fingertip holds its nut in the pocket from inside, then tighten all three.
5. Slide the wheel onto the shaft, flat toward the set screw, and tighten the set screw onto the flat through the tire's hole. Snug it, about a quarter turn after it touches. Don't crank it.
6. Check the set screws after the first few drives, and again after a long run. PLA relaxes a little under steady pressure, so a set screw can lose some of its grip.

## Reliability

Checked in the CAD for rC, with the shaft and motor numbers that are still from the seller's drawing.

- **The set screw's nut can't pull out.** Tightening pushes the nut outward, against the plastic between the slot and the boss's surface. An insert holds only by its grip in the plastic. The nut also can't turn, because its flats sit against the slot's sides. `joint_D.scad` asserts each of these walls, and `tools/test_parts.py` checks that the nut fits and has plastic behind it.
- **The boss grows from 16 to 18 mm across** to give that wall, 2.4 mm at the slot's edges and 2.9 mm on the screw's axis. The pod's front stays 1 mm from the boss's end, so nothing else moves.
- **Layer direction.** The hub prints face down, so the set screw's push runs along the layers, which is the strong direction. The wall behind the nut is the exception: it's held at its base, so a screw tightened too hard bends that base across the layers, and that's where it would crack. Hence "don't crank it" in step 5.
- **The ring screws' nuts** pull toward the ring when you tighten them, so the 1.2 mm of plastic above each nut is squeezed between the nut and the ring, not pulled off.
- **Drive torque.** The set screw carries most of the motor's torque. Its tip presses the shaft's flat, which jams the shaft against the far side of the bore, and the screw's tip and that friction stop the shaft turning. The bore's own flat helps only above and below the screw's 3 mm hole, which is wider than the 2.65 mm flat. The 130 RPM motor is rated at 1 kg·cm, and we haven't measured its stall torque. Motors of this kind often stall at around 4 to 5 kg·cm. If a wheel is held stalled, the pressure where the screw tip and the bore's flat edges meet the shaft can pass what PLA takes, and the bore wears. The firmware's stall check cuts a wheel's power after 0.5 s near full duty without the wheel following, and holds it off for 2 s (`WHEEL_STALL_S` and `WHEEL_FAULT_HOLD_S` in `firmware/boards/board_config.h`, both proposed). That keeps stalls short.
- **The weak point is a loose set screw.** If it backs off, the shaft can rock and round out the flat. That's why step 6 says to check them. We don't use threadlocker, because many threadlockers crack PLA.

## Test fit

On 2026-12-11 the owner printed one rA hub, one rA side ring and one P06 tire on the Prusa i3 MK3S at the measured slot fit, `latch_clearance` 0.10 mm. The tire went onto the rim, a tight fit. We keep it, since a tight tire doesn't rattle on the rim. The six lugs carry the torque, and the flange and side ring hold the tire on. The side ring's fit in the tire's inboard counterbore isn't confirmed yet, since it needs the M3 screws to fasten.

PrusaSlicer estimated 4 h 16 min and 48.6 g for the hub and 47 min and 9.5 g for the ring. If a tire is too hard to push on, sand the rim's outer face lightly.

That print used PrusaSlicer's Generic PLA temperatures, 215 °C for the first layer and 210 °C after, and left a few strings. For the other three wheels we propose 205 °C after the first layer, which stays at 215 °C. It's not yet confirmed that this cuts the strings.

## Not measured yet

- The shaft is a placeholder: a 4 mm D-shaft, 3.5 mm across the flat, 12 mm into the boss (`SHAFT_*` in `joint_D.scad`). It's common on JGA25-370 gearmotors. The motors arrived on 2026-12-23, and a test fit on 2026-12-24 put one shaft about 9 mm past the pod's front, judged from a photo. The owner then measured 9.37 mm past the pod's front with a caliper. The pod's front is 1 mm short of the boss's end, so about 8.4 mm of shaft goes into the boss, and its tip ends near z = 6.6 mm from the hub's face, 0.9 mm past the set screw's edge at 7.5 mm. The four rC hubs went onto their shafts on 2026-12-31, and the wheels turn by hand. We haven't heard whether the set screws hold on the flats, and they won't carry the motors' torque until the boards are in. If a set screw misses the flat, moving the set screw up would also move the tire's access hole, so the tires would need reprinting too.
- Since rB, the D-bore is drawn at the shaft's nominal size, 4.0 mm with a 3.5 mm flat, because `hole_offset` is 0.00 mm. The coupon only shows that an M3 screw passes, and a ground 4.0 mm shaft may not. If the shaft won't go in, trim the bore with a hobby knife or a small file, keeping the flat. A 4.0 mm drill would cut the flat away. Don't force the shaft, or the boss can split.
- rC's nut slots are the nut's size plus 0.3 mm, as in the lid's nut pockets (joint J). The photos of 2026-12-31 show the side rings on, so their screws and nuts are likely in, but a ring can sit in the tire's counterbore without them. We haven't heard how any of the nuts went. The slot fit, `latch_clearance`, is measured: 0.10 mm, from the snug fit in the `+10` slot of the 2026-12-06 coupon. The hole fit, `hole_offset`, is measured too: 0.00 mm, since an M3 screw fit the `0` hole of the same coupon.
- Not weighed yet.

## Revisions

- **rC** (2026-12-26): captured M3 nuts replace the four heat-set inserts, so the hub needs no soldering iron. The set screw's nut drops into a slot in the boss, and the boss grows from 16 to 18 mm across to keep 2.5 mm of plastic behind it. Each ring screw's nut slides into a pocket in its boss. PrusaSlicer 2.7.2 estimates 4 h 21 min and 48.8 g for the hub, and 47 min and 9.5 g for the ring, which doesn't change. Asked for by the owner, who found the inserts hard to set. Four printed on the MK3S on 2026-12-26 and 27, one hub per plate. A plate of three came loose at about 60 % and was stopped, so print hubs one at a time.
- **rB** (2026-12-14): `hole_offset` is measured at 0.00 mm, down from the 0.20 mm placeholder. The D-shaft bore is 4.0 mm, not 4.2 mm, and the set-screw and side-ring screw holes are 3.0 mm, not 3.2 mm. The rA hub and side ring printed on 2026-12-11 still fit the tire. Their screw holes and D-bore are just 0.2 mm looser than we'd draw them now.
- **rA** (2026-12-06): first version.
