# P01 electronics tub

Revision **rA**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). One per rover. Joints A and C ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_A.scad](../../joints/joint_A.scad) and [cad/joints/joint_C.scad](../../joints/joint_C.scad), and the floor pattern for P18 and P19 in [cad/joints/tub_floor.scad](../../joints/tub_floor.scad).

An open box, 190 × 160 × 50 mm from the profile's `tub`, with 3 mm walls and a 3 mm floor. The underside is 40 mm above the ground, the profile's `ground_clearance`, and 10 mm below the axles.

- **Pods (joint C).** Each side wall has two U-slots, 34.1 mm wide and open at the bottom, at the axles 70 mm ahead of and behind center. Each pod's neck sits in one. Four countersunk M3 holes around each slot take the screws into the pod's flange, with the heads flush on the outside, because the tire is only 3 mm away. Under each pod the floor has a notch, 41.9 mm wide and 40 mm deep, that the pod and motor go up through. The motor can hangs through it.
- **Lid (joint A).** Ten bosses, Ø 9 mm and full height, stand against the walls' inner faces: three on each end wall, at y = 0 and ±30 mm, and two on each side wall, between the pods. Every boss stands on the floor, clear of the notches, so nothing needs supports. Each takes a heat-set insert at the top for the lid's M3 × 12 screws. The wall's 3 mm top is left clear for iteration 7's gasket.
- **Floor (P18 and P19).** Twelve bosses, Ø 8 mm and 5 mm tall, on a 40 × 30 mm grid between the notches. Each takes a heat-set insert, so the battery tray and electronics plate screw down with M3 × 8 screws.

| | |
| --- | --- |
| Size | 190 × 160 × 50 mm, as printed |
| Print | Open side up, floor on the bed. No supports. The top of each pod slot is a 17 mm radius arch, which prints as a short bridge. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | 15 h 11 min and 181 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware | 22 heat-set inserts: 10 for the lid and 12 in the floor. The pods' 16 countersunk M3 × 8 screws are counted with P04 |

## Export

```bash
cd cad/parts/P01_tub/src
openscad --hardwarnings -o P01_tub_rA_PLA.stl P01_tub.scad
```

The render takes about a minute.

## Checked

- `cad/assemblies/clash_check.scad` intersects the tub with the four P04 pods, placed at the axles, and each pod with its P05 hub at 0°, 20° and 40°. It renders empty. The flanges touch the walls' inner faces and nothing else. `tools/test_parts.py` renders it in CI, and also renders it with the pods moved 0.5 mm outboard, so it knows the check can fail.
- The files check that the lid bosses miss the pods' flanges and stand clear of the floor notches, that the floor bosses miss the notches, and that the notches end 1.05 mm short of the end walls.

## Not in rA

These come in later revisions, with the parts that use them:

- The ToF bezel pockets for P12, in iteration 3.
- The bumper's flexure slots and microswitch mounts, joint H, in iteration 3.
- The cable gland bosses, joint B, and the vent for P20, in iteration 7.

Until then, the lidar and e-stop cables go out through the lid, P02. The charge lead has no port yet. We'll decide where it goes when P02 is drawn.

## Not measured yet

- The floor notches leave the tub open below the pods. That's fine indoors, but iteration 7's sealing needs a cover or a gasket there.
- `insert_bore` is still a placeholder, 4.10 mm, until the coupon's bores are measured ([issue 7](https://github.com/aic3/auto_rover/issues/7)).
- The 3 mm walls and floor aren't tested for stiffness. If the tub flexes when you lift the rover by it, the next revision adds ribs.
- Not weighed yet.

## Revisions

- **rA** (2026-12-14): first version, for iteration 1.
