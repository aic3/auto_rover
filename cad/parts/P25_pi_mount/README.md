# P25 Pi mount

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)), not printed yet. One per rover, from iteration 2. Joint J ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_J.scad](../../joints/joint_J.scad).

Holds the Raspberry Pi 5 with its Active Cooler on top of the lid, ahead of the lidar mast's place. The tub has no room for it: only 14 mm are left between P19 and the pack ([issue 164](https://github.com/aic3/auto_rover/issues/164)). On the lid the Pi gets fresh air, and you can reach its SD card, USB ports and power button without opening the rover.

- **Pi.** Its long side goes across the rover, centered 48 mm ahead of the lid's center. It stands on four 6 mm posts. M2.5 × 10 screws go down through the board and the posts into M2.5 nuts in pockets in the plate's underside.
- **Lid.** Four M3 × 8 screws at (30, ±50) and (50, ±50) mm go into nuts in the lid's grid pockets. They're outside the Pi's outline, so the mount comes off with the Pi on it.
- **Power.** The 5 V buck hangs under the lid. Its USB-C cable comes up through P24's slot at the back and runs forward beside the mast to the Pi, about 30 cm. Use a cable rated for 5 A, 0.3 to 0.5 m long, with a USB-C plug on the Pi's end. We haven't tried the route.

Fasten the mount to the lid before P19, since P19 covers the nuts' pockets. With the lid off the tub, hold each of its four M3 nuts under the lid with a fingertip while you start the screw from the top. Push out the thin skin above each M2.5 pocket with an M2.5 screw, push the nuts in, and screw the Pi on before you put the mount on the lid.

With its 3 mm plate and 6 mm posts, the Pi's board sits 9 mm above the lid. The USB and Ethernet ports are the tallest part, about 17 mm above the board, so the top is about 28 mm above the lid. The P07 shell has 28 mm there (iteration 4), so check the real height before you print the shell.

| | |
| --- | --- |
| Print | Underside on the bed. No supports. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Hardware | 4 × M2.5 × 10 screws and 4 M2.5 nuts for the Pi, 4 × M3 × 8 and 4 M3 nuts for the lid |

## Export

```bash
cd cad/parts/P25_pi_mount/src
openscad --hardwarnings -o P25_pi_mount_rA_PLA.stl P25_pi_mount.scad
```

## Not measured yet

- The Pi's size and holes are the standard ones, 85 × 56 mm and 58 × 49 mm. We don't have a Pi 5 yet.
- The lidar mast, P09, isn't drawn yet. Its base has to leave the Pi's place free.
- Not sliced or weighed yet.

## Revisions

- **rA** (2026-12-26): first version.
