# P02 lid deck

Revision **rB**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. Joints A and J ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_A.scad](../../joints/joint_A.scad) and [cad/joints/joint_J.scad](../../joints/joint_J.scad).

A flat plate the size of the tub's top, 190 × 160 mm with 4 mm corner radii, and 4 mm thick from the profile's `lid_thickness`. It sits on the P01 tub's walls, 90 to 94 mm above the ground.

- **Lid screws (joint A).** Ten M3 clearance holes line up with the tub's ten bosses. Fasten the lid with M3 × 12 screws. Indoors four are enough, at (±88, ±30) mm, so the lid comes off faster. Use all ten once the gasket is in.
- **M3 grid (joint J).** 211 M3 holes on a 10 mm grid, each with a hex pocket for a captive M3 nut underneath. Add-ons such as the P24 service panel screw down into the nuts. The grid leaves out points within 8 mm of the lid's edge or a lid screw, and around the service window.
- **Service window.** A 34 × 86 mm opening, 64 mm behind center, for the switches in the [P24 service panel](../P24_service_panel/README.md), which covers it. The first printed lid was rA, with a 30 × 10 mm cable slot there. The rB lid, printed on 2026-12-30, has the window, so nothing needs cutting.

Fasten add-ons with the lid off the tub, so you can reach its underside. Put a nut in each pocket you'll use and hold it with a fingertip while you start the screw. Once the screw catches, it holds the nut, so you don't need glue. An add-on's screw may stand at most 3 mm below the lid's underside. The pods' flanges stop 4 mm under the lid, below the 16 grid points at |x| = 50 to 80 mm and y = ±70 mm. `joint_J.scad` checks that 3 mm still clears them.

| | |
| --- | --- |
| Size | 190 × 160 × 4 mm |
| Print | Top face down, so the nut pockets open upward. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | rA: 11 h 21 min and 98.5 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer. Most of the time goes to the perimeters of the grid holes. rB: 10 h 11 min and 90.2 g, the same way |
| Hardware | 10 × M3 × 12 for joint A. M3 nuts for the grid points you use |

## Export

```bash
cd cad/parts/P02_lid_deck/src
openscad --hardwarnings -o P02_lid_deck_rB_PLA.stl P02_lid_deck.scad
```

The render takes about a minute.

## Not in rB

These come in later revisions, with the parts that use them:

- The lidar mast's socket and key tab, joint F, with P09 in iteration 2.
- The shell's latch bosses and two locating pins, joint E, with P07 and P21 in iteration 4.
- The gasket groove, joint A's P03, in iteration 7.

## Not measured yet

- The nut pockets are 5.8 mm across the flats for a 5.5 mm nut. Nobody has tried a nut in one yet.
- A 4 mm PLA plate this size may flex under the mast. If it does, the mast's revision adds ribs underneath.
- Not weighed yet.

## Revisions

- **rB** (2026-12-26): the service window for P24 replaces the cable slot. Printed on 2026-12-30 on the MK3S, finishing at 7:33 PM Eastern. The camera showed one corner possibly lifted slightly. Asked to set it on the rB tub and check that it sits flat and that the window is clean, the owner answered "its good" on 2026-12-30. Nothing is measured.
- **rA** (2026-12-14): first version, for iteration 1.
