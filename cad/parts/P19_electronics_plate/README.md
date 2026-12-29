# P19 electronics plate

Revision **rB**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. Joint J ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_J.scad](../../joints/joint_J.scad).

P18 covers the tub's floor grid and leaves only 19 mm above the pack, too little for the ESP32 board on its pin headers. So the owner chose on 2026-12-20 to hang the electronics under the lid ([issue 164](https://github.com/aic3/auto_rover/issues/164)). The plate and its boards lift off with the lid, so leave the wires to the tub some slack.

- **Plate.** 126.5 × 132 × 3 mm, from x = -44 to 82.5 mm, so it stops short of the lid's service window behind center and the end walls' lid bosses ahead. Its top face sits flat against the lid's underside.
- **Mounting.** Four M3 × 12 screws go down from the lid's top through its grid holes at (-30, ±50) and (70, ±50), through the plate, and into M3 nuts in hex pockets at the ends of 10 mm bosses under the plate. The screws clamp the plate to the lid. Put a 9 mm M3 washer (DIN 9021) under each head, because the lid's empty nut pocket leaves only 1.4 mm of lid under it.
- **Board holes.** 3.2 mm holes at every lid grid point the plate covers take M3 screws, standoffs or 2.5 mm cable ties, and leave room for an add-on's screw from above (joint J). The four points under the IMU's corner posts, (±10, ±10), have no hole, so no add-on can screw there while P19 is fitted. The holes at x = 80 mm open into notches at the plate's front edge. 3 × 1.2 mm grooves on the top face run along each row for up to 40 mm, five holes, with a 10 mm break between them that moves two holes along from one row to the next. A tie goes down one hole of a groove, around a board up to 33 mm wide, and up another, under the lid. A hole with a tie through it or over it can't take an add-on's screw.
- **IMU.** The Adafruit 4754 BNO085 board, 25.6 × 22.7 mm, hangs at the plate's center on four 6 mm posts, components up. L-shaped lips at its corners keep it from sliding, and one cable tie through the two slots beside it, 5 mm off center between the grid rows, holds it against the posts. The chip's center ends up 31.5 mm above the axle, which is the profile's IMU pose. The SCAD asserts that the two agree.

Room below the plate, down to what's under it:

| Where | Room |
| --- | --- |
| Over the pack, x from -39 to 39 mm | 14 mm, down to the straps. 11 mm under the screw tips at (-30, ±50) |
| Over the front motors, x from 49 to 82 mm | 24 mm, down to the motors' tops |

The ESP32 board on its headers with jumper wires is about 22 mm tall, so put it over the front motors, along y. Lower boards, such as the TB6612 drivers and the INA219, fit over the pack. The R9DS receiver, 43 × 24 × 15 mm, is 1 mm too tall for that, so it shares the space over the front motors with the ESP32. Both lie along y:

- The R9DS goes at the left end, y > 0. Hold it with two cable ties, each through the holes at x = 40 and 70 mm, in the rows at y = 30 and 60 mm. No other pair of rows has grooves that fit around it there. It lies beside the mount boss at (70, 50) and may touch it.
- The ESP32 board goes to the right of it, between the two front mount bosses. A DevKitC-1 is about 63 mm long, not measured on ours.

We haven't tried this layout. Measure both boards and lay them on the plate before you tie them. Check the room under the R9DS from x = 39 to 49 mm too, which the table doesn't cover.

Fit it in this order:

1. Fasten any add-on to the lid first, since the plate covers the nuts' pockets. Do it with the lid off the tub, holding each nut under its grid hole with a fingertip while you start the screw from the top.
2. Tie or screw the boards to the plate, and tie the IMU onto its posts.
3. Push M3 nuts into the four bosses' pockets. Hold each one with a fingertip while you start its screw.
4. Hold the plate under the lid and screw it on from the top with four M3 × 12 screws, each with a 9 mm washer under its head.

| | |
| --- | --- |
| Size | 126.5 × 132 × 10.6 mm |
| Print | Top face on the bed, board side up. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | 5 h 5 min and 46.8 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | 4 × M3 × 12, 4 M3 nuts and 4 M3 × 9 mm washers (DIN 9021). Cable ties, 2.5 mm wide, for the IMU and the boards |

## Export

```bash
cd cad/parts/P19_electronics_plate/src
openscad --hardwarnings -o P19_electronics_plate_rB_PLA.stl P19_electronics_plate.scad
```

## Not measured yet

- The IMU board's size is from Adafruit's listing. Its mounting holes aren't used, because Adafruit doesn't state their spacing.
- The boards' heights in the table above are estimates. Measure them before you pick their places.
- The chip's height above the board, 0.55 mm, is half the BNO085 package's 1.1 mm.
- Not weighed yet.

## Revisions

- **rB** (2026-12-21): the grooves on the top face run up to 40 mm and break every 50 mm along each row, instead of running each row's full length. rA's first print failed: those grooves are on the bed side, so the first 1.2 mm printed as 14 separate strips about 7 mm wide, which peeled up and were knocked loose. `tools/test_parts.py` now cuts the plate 0.6 mm above the bed and checks it's one piece. rB printed in one piece on 2026-12-21, and the owner reported it looked good.
- **rA** (2026-12-20): first version, for iteration 1.
