# P24 service panel

Revision **rB**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)); the `gauge` piece is printed, the panel isn't yet. One per rover. Joint J ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_J.scad](../../joints/joint_J.scad).

Everything you touch from outside is in one place at the back of the lid, so you never open the rover to stop it, switch it off, charge it or flash it:

- **E-stop.** The 22 mm XB2-BS542 button stands in a 22.5 mm hole. Its body hangs through the lid's service window into the free bay behind the pack, which is 47 mm deep. So the button stands only about 30 mm above the lid, below the lidar's scan. Its base stands with the long side along the panel, because the window is only 34 mm wide the other way. You press it straight down. A button on the rover's back would push a braked rover away before it latches.
- **Kill switch.** The KCD4 rocker clips into a 28.5 × 22.2 mm cutout beside it. We allow 37 × 32 mm for its frame with the clear cover on.
- **Charging socket.** One of the 5.5 × 2.1 mm screw-terminal sockets lies in a cradle and faces backward. A cable tie holds it, and two stops take the push of the plug.
- **Cable slot.** 30 × 8.5 mm. The socket's wires go in, and the ESP32's USB cable comes out. Later the lidar's cable and the Pi's 5 V supply use it too. A USB-C plug fits through, but a USB-A plug's grip doesn't, so put the cable's USB-C end through.

## Before you print the panel

We don't have the switches' real sizes: no datasheet we could read gives them. So start with this small piece:

1. **`gauge`**, 42 × 65 × 3 mm, has the two switch holes. Try the e-stop and the rocker in it. If one doesn't fit, change `ESTOP_HOLE`, `ROCKER_CUT` or `ROCKER_PANEL`.
2. Measure how far each switch reaches below the gauge, and how wide it is there. The panel allows 46 mm and 32 × 44 mm for the e-stop, wires included, and 38 mm for the rocker. The file fails if your numbers don't fit the bay.
3. Measure the kill switch's frame with its cover on. If it's more than 37 × 32 mm, change `ROCKER_BEZEL`. The panel has almost no spare room along its length. If the frame's short side is over 32 mm, put the e-stop's measured size in `ESTOP_BODY` first, then move `ESTOP_AT` and `ROCKER_AT` away from the cable slot by the same amount. With a 43 mm e-stop body, for example, moving both 0.5 mm makes room for a 33 mm frame.

On 2026-12-26 the owner tried the XB2-BS542 and the kill switch in the printed gauge. Both go in, the kill switch's clips hold, and the e-stop's cap clears the cover when it's pressed all the way down. From the photos, the e-stop reaches about 40 mm below the gauge and the kill switch's frame is about 36 × 31 mm. Nothing is measured with a caliper yet. Try the e-stop you'll fit as well, because another make's body can differ.

## Fit it to the lid you have

Lid rB has the service window, so nothing needs cutting. Print it (10 h 11 min, 90 g) and go straight to fastening the panel below. We recommend that, since it keeps the build free of cuts.

The first printed lid is rA, which has a 30 × 10 mm cable slot there instead. If you'd rather not print a new lid, you can cut the window in rA:

1. Print **`template`**, a 1.2 mm frame. Take the lid off, with P19 off it.
2. Lay the template on the lid's top, with its four small holes over the grid holes at x = -80 and -50 mm and y = -70 and 50 mm. The template has an F cut into its long end. Turn the template until the F reads the right way round and its top points to the rover's front. The long end is then on the rover's right. Upside down the holes line up too, but the window is 2 mm off. The lid's cable slot shows inside the window. Mark the window.
3. Cut along the line with a coping saw or a fine hobby saw, starting from the cable slot. Go slowly, because PLA melts and grabs a fast blade. The panel covers a rough edge.

Then fasten the panel with four M3 × 8 screws into M3 nuts in the lid's pockets under those four grid holes. Do it with the lid off the tub, holding each nut from below with a fingertip while you start its screw.

| | |
| --- | --- |
| Size | 42 × 131 × 11 mm |
| Print | Underside on the bed. No supports. 0.2 mm layers, 4 perimeters, 40 % infill, PLA |
| Hardware | 4 × M3 × 8, 4 M3 nuts, one cable tie up to 4.8 mm wide |

## Wiring

[firmware/README.md](../../../firmware/README.md) has the wiring. The charging socket goes on the pack's side of the kill switch, after the fuse, so the rover charges while it's switched off. That means the socket always carries the pack's voltage, up to 12.6 V. Its inner contact is recessed, but put a cap on it. Cover its two screw terminals with heat shrink or tape once the wires are in, because a tool across them shorts the pack.

## Export

```bash
cd cad/parts/P24_service_panel/src
openscad --hardwarnings -o P24_service_panel_rB_PLA.stl P24_service_panel.scad
openscad --hardwarnings -D 'piece="gauge"' -o P24_gauge_rB_PLA.stl P24_service_panel.scad
openscad --hardwarnings -D 'piece="template"' -o P24_template_rB_PLA.stl P24_service_panel.scad
```

## Not measured yet

- The switches' and the socket's sizes, as above.
- Whether a 3 mm PLA panel feels stiff enough when you slap the button. It spans 34 mm between the window's edges.
- The P07 shell will cover the panel in iteration 4. P17 takes over the e-stop, and the shell needs an opening for the rocker and the socket.
- Not sliced or weighed yet.

## Revisions

- **rB** (2026-12-26): room for the kill switch's real frame, which would have covered the edge of rA's cable slot. The slot moves 1.35 mm and the socket 1.5 mm away from the kill switch, and both switches move 0.5 mm the other way. The `gauge` and `template` pieces have the same shape as rA's, so printed ones still work.
- **rA** (2026-12-26): first version.
