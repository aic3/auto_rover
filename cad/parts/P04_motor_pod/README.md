# P04 motor pod

Revision **rC**, in PLA ([ADR 0009](../../../docs/adr/0009-pla-for-every-part-for-now.md)). Four per rover, all the same. Joint C ([docs/parts.md](../../../docs/parts.md)), drawn in [cad/joints/joint_C.scad](../../joints/joint_C.scad). It also sits against joint D's hub, from [cad/joints/joint_D.scad](../../joints/joint_D.scad).

The pod holds one JGA25-370 gearmotor on the wheel's axle. It's a sleeve around the 25 mm gearbox, with a U-shaped cross-section, 34 mm wide, round on top and flat on the bottom. Its nose nests inside the P05 hub, 1 mm short of the hub's shaft boss. Two countersunk M3 × 6 screws go through the 2.5 mm front plate into the gearbox face, and the gearbox's locating boss fills the plate's center hole. The neck passes through a slot in the tub's side wall that is open at the bottom, and the slot's sides carry the motor's torque. Inside the tub, a 41.8 × 43 × 8 mm flange covers the slot. Four countersunk M3 × 8 screws go through the wall from outside into M3 nuts in hex pockets in the flange's inner face. The ground pushes the wheel up, so the neck bears on the slot's round top, and the screws only clamp. The motor can and encoder stick out of the flange into the tub, about 30 mm.

| | |
| --- | --- |
| Size | 41.8 × 51 × 34 mm as printed |
| Print | Flange down, nose up. No supports. The front plate bridges the 25 mm bore, and its first 0.3 mm is a membrane with no holes. 0.2 mm layers, 3 perimeters, 25 % infill, PLA |
| Slicer estimate | rB: 2 h 1 min and 20.6 g in PrusaSlicer 2.7.2, with the MK3S profile at 205 °C after a 215 °C first layer |
| Hardware per pod | 2 × M3 × 6 countersunk into the gearbox, 4 × M3 × 8 countersunk and 4 M3 nuts for joint C. An rB pod takes 4 heat-set inserts instead of the nuts |

## Where it sits

Along the axle, from the hub's outboard face: the hub's shaft boss ends at 15 mm, the pod's front at 16 mm and the gearbox face at 18.5 mm. The tire's inboard face is at 36 mm, the tub wall's outer face at 39 mm, and the flange runs from 42 to 50 mm. The pod clears the turning hub by at least 9.8 mm, to the side ring's screw bosses. An OpenSCAD intersection of the pod with the rB hub, turned to 0°, 15°, 30° and 45°, comes out empty.

The axle is only 10 mm above the tub's underside, and the gearmotor is 25 mm across. So the pod's bottom is 15 mm below the axle, 5 mm below the tub and 35 mm above the ground. That's only at the four pods, beside the wheels. The body keeps its 40 mm `ground_clearance`, as the owner chose on 2026-12-14.

What P01 cuts for the pods, all from `joint_C.scad`, as drawn in P01 rA:

- A U-slot in each side wall for the neck, `tub_slot_profile()`, open at the bottom.
- A notch in the floor under each pod, `floor_notch_profile()`, 41.9 mm wide and out to 82 mm from the hub's face. The pod goes in through it from below, and the motor can hangs through it, 2.2 mm below the tub.
- Room for the flange: the floor notches under the front pods end 1 mm from the tub's front wall inside, and the file checks that.
- The side ring's screw heads turn in the 3 mm gap between the tire and the tub wall, so they're M3 button heads, 1.65 mm tall. The pod's file checks that they clear the wall by 1 mm.

## Export

```bash
cd cad/parts/P04_motor_pod/src
openscad --hardwarnings -o P04_motor_pod_rC_PLA.stl P04_motor_pod.scad
```

## Assembly

1. Open the membrane in the front plate's three holes. Push the center one through from the nose side, with a screwdriver's tip, and run the tip around the rim so no torn edge is left. Push out the two screw holes' skins with an M3 screw. Then look into the bore and check that the face the gearbox sits on is flat and clean.
2. Push out the thin skin above each of the four nut pockets in the flange with an M3 screw, before the nuts go in. An rB pod takes four heat-set inserts in its outboard face instead, set with a soldering iron.
3. Slide the gearbox into the bore from the flange end until its face meets the front plate, and turn it until its two holes line up with the plate's. Fasten it with the two M3 × 6 screws. If the gearbox won't go in, sand the bore lightly.
4. Lay the tub on its side, on the wall you're fitting, raised on two blocks at least 50 mm tall so you can reach under that wall. Put the blocks between the two pod slots, clear of the noses, which stand 23 mm out from the wall, and of their screws. Fit both pods on a wall before either wheel on that side, since a tire leaves no room for a block. Slide the pod and motor into the slot through the floor notch, so the flange lies flat against the wall's inside and the nut pockets face up. Drop an M3 nut into each pocket, where it stays without help. Fasten the pod with the four M3 × 8 screws from below, outside the tub. The tire covers these screws later, so do this first.
5. Put the tire on the hub and screw on the side ring with three M3 × 8 button head screws. The ring's screws face the tub wall, so you can't reach them once the wheel is on.
6. Slide the wheel onto the shaft. The side ring's 66 mm bore passes over the pod. Turn the wheel until the tire's access hole shows the set screw, and tighten it on the shaft's flat with a hex key.

## Not measured yet

- The gearmotor's sizes come from the seller's drawing for the 12 V, 128 RPM version, not from our motors (`cad/lib/jga25.scad`). The motors arrived on 2026-12-23. The owner has measured the shaft, but not yet the face screws' spacing.
- The owner measured 9.37 mm of shaft past the pod's front with a caliper, about 0.2 mm less than the seller's 12.1 mm shaft gives. So about 8.4 mm goes into the hub's boss, not the 12 mm that `SHAFT_ENGAGE` in `joint_D.scad` assumes, and the tip reaches 0.9 mm past the hub's set screw. The P05 README has the details. That should be enough, so no new hub revision is planned unless the set screw misses the flat.
- The bore is the gearbox's 25 mm plus `hole_offset` and `latch_clearance`, 0.10 mm in all for PLA. All four gearboxes went into their rC pods on 2026-12-31. We didn't hear how tight they were or whether any bore needed sanding.
- The floor notches leave the tub open below the pods. That's fine indoors, but iteration 7's sealing needs a cover or a gasket there.
- The pod is 34 mm wide and 15 mm below the axle, fixed numbers. The file checks that at least 2 mm of wall stays around the gearbox, so a larger measured gearbox fails the render rather than thinning the wall.
- Joint K, the fender's snap slot, isn't drawn yet. The P08 fender comes in iteration 4.
- PLA can soften near a warm motor. Iteration 1 logs pod temperature, and we reprint in PETG if it creeps ([docs/design.md](../../../docs/design.md)).
- Not weighed yet.
- The first rB pod printed clean, with no strands in the bore. On 2026-12-31 the owner fitted all four rC pods, with their motors, into tub rB and put the four wheels on, and reported that the wheels turn and the fit is right. Each shaft reaches its hub, so the membranes' center holes must be open. We didn't hear how the membranes opened, or whether the flange nuts and screws are in. The pod's neck carries the load in its slot, so a pod can sit there without them.

## Revisions

- **rA** (2026-12-14): first version.
- **rB** (2026-12-15): the front plate's first 0.3 mm is a solid membrane, and its holes start above it. The first rA print left loose strands in the bore and the screw holes, because the holes broke up the bridge over the 25 mm bore. In PrusaSlicer the membrane's layer is now one bridge with only the outer perimeter, and the holes start on the layer above. The print time and weight don't change.
- **rC** (2026-12-26): captive M3 nuts in the flange's inner face replace the four heat-set inserts. The screws and the outside don't change. Four printed together on 2026-12-29 on the MK3S, in 8 h 16 min with a 4 mm brim. All four were fitted to the tub with their motors on 2026-12-31.
