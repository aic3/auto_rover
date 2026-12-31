# P01 electronics tub

Revision **rB**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. Joints A and C ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_A.scad](../../joints/joint_A.scad) and [cad/joints/joint_C.scad](../../joints/joint_C.scad), and the floor pattern for P18 and P19 in [cad/joints/tub_floor.scad](../../joints/tub_floor.scad).

An open box, 190 × 160 × 50 mm from the profile's `tub`, with 3 mm walls and a 3 mm floor. The underside is 40 mm above the ground, the profile's `ground_clearance`, and 10 mm below the axles.

- **Pods (joint C).** Each side wall has two U-slots, 34.1 mm wide and open at the bottom, at the axles 70 mm ahead of and behind center. Each pod's neck sits in one. Four countersunk M3 holes around each slot take the screws into the pod's flange, with the heads flush on the outside, because the tire is only 3 mm away. Under each pod the floor has a notch, 41.9 mm wide and 40 mm deep, that the pod and motor go up through. The motor can hangs through it.
- **Lid (joint A).** Ten bosses, Ø 9 mm and full height, stand against the walls' inner faces: three on each end wall, at y = 0 and ±30 mm, and two on each side wall, between the pods. Every boss stands on the floor, clear of the notches, so nothing needs supports. Each has a slot near its top, open to the inside, for an M3 nut. The lid's M3 × 12 screw pulls the nut up against 4 mm of plastic, and the slot keeps it from turning. Keep the tub level while you fit the lid, so the nuts stay in their slots until the screws catch them. If one slides out, lift the lid off and put the nut back. The wall's 3 mm top is left clear for iteration 7's gasket.
- **Floor (P18).** Twelve bosses, Ø 8 mm and 5 mm tall, on a 40 × 30 mm grid between the notches. Each has a hex pocket in the tub's underside for an M3 nut, and the battery tray screws down with M3 × 10 countersunk screws. P18 uses the four at x = 0.

| | |
| --- | --- |
| Size | 190 × 160 × 50 mm, as printed |
| Print | Open side up, floor on the bed. No supports. The top of each pod slot is a 17 mm radius arch, which prints as a short bridge. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | rA: 15 h 11 min and 181 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | M3 nuts: 4 to 10 for the lid and 4 for the battery tray. No heat-set inserts and no glue. The floor's pockets have a 0.3 mm skin over them, so they print cleanly. Push it out from above with an M3 screw or a small screwdriver before you put the nuts in. The printed rA takes heat-set inserts in the same places, and M3 × 8 screws for the tray. It needs only 8 of them: 4 for the lid and 4 for the tray. The pods' 16 countersunk M3 × 8 screws are counted with P04 |

## Export

```bash
cd cad/parts/P01_tub/src
openscad --hardwarnings -o P01_tub_rB_PLA.stl P01_tub.scad
```

The render takes about a minute.

## Checked

- `cad/assemblies/clash_check.scad` intersects the tub with the four P04 pods, placed at the axles, and each pod with its P05 hub at 0°, 20° and 40°. It renders empty. The flanges touch the walls' inner faces and nothing else. `tools/test_parts.py` renders it in CI, and also renders it with the pods moved 0.5 mm outboard, so it knows the check can fail.
- The files check that the lid bosses miss the pods' flanges and stand clear of the floor notches, that the floor bosses miss the notches, and that the notches end 1.05 mm short of the end walls.

## Not in rB

These come in later revisions, with the parts that use them:

- The ToF bezel pockets for P12, in iteration 3.
- The bumper's flexure slots and microswitch mounts, joint H, in iteration 3.
- The cable gland bosses, joint B, and the vent for P20, in iteration 7.

The e-stop, the kill switch, the charging socket and the cables go through the lid, in the [P24 service panel](../P24_service_panel/README.md).

## Not measured yet

- The rB tub is printed, but nobody has fitted a nut in its pockets yet.
- The floor notches leave the tub open below the pods. That's fine indoors, but iteration 7's sealing needs a cover or a gasket there.
- The 3 mm walls and floor aren't tested for stiffness. If the tub flexes when you lift the rover by it, the next revision adds ribs.
- Not weighed yet.

## Revisions

- **rB** (2026-12-26): captive M3 nuts replace the 22 heat-set inserts. The outside doesn't change, so it takes the same lid, pods and tray. Printed on 2026-12-29 and 30 on the MK3S, in 15 h 30 min. Its bottom edge curled up slightly between the wheel arches. The owner checked it on a flat table with lid rB on it and accepted it on 2026-12-30. The curl isn't measured.
- **rA** (2026-12-14): first version, for iteration 1.
