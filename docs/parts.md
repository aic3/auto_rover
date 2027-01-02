# Printed parts and joints

The registry of printed part IDs and the joints between them. CAD lives in `cad/parts/<ID>_<name>/`.

## Rules

- **IDs are permanent.** A new part takes the next free number (P28 is next). A retired part stays in the table, marked retired. Never reuse an ID.
- **Revisions are letters** (rA, rB). Bump the revision when fit or a joint changes, and note it in the CHANGELOG.
- **Joints are interfaces.** Change both sides of a joint together; a new joint takes the next free letter (L is next).
- **Material** listed is the target material. Until we switch, every part prints in PLA on the Prusa i3 MK3S, TPU parts included ([ADR 0009](adr/0009-pla-for-every-part-for-now.md)). The print note says what a PLA print of a TPU part does differently.
- **Every part fits the MK3S's build volume,** 250 × 210 × 210 mm. Put the long side along X.

## Parts

| ID | Part | Material | Qty | Joints | Rev | Since | Print note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | Electronics tub, 190 × 160 × 50 mm | ASA | 1 | A B C H | rB | It 1 | Open side up; no supports. rB has the pod slots and captive nuts for the lid and the floor screws. rB is printed, accepted on 2026-12-30. Gland bosses, P12 pockets and bumper slots come with those parts |
| P02 | Lid deck with M3 grid | ASA | 1 | A E F J | rB | It 1 | Top face down; no supports. rB has joint A's holes, the grid and the service window for P24. rB is printed, accepted on 2026-12-30, so the window needs no cutting. Mast socket, latch bosses and gasket groove come with those parts |
| P03 | Lid gasket | TPU 95A | 1 | A | rA | It 7 | Flat, 100% infill |
| P04 | Motor pod, nests in hub | ASA | 4 | C K | rC | It 1 | Flange down, nose up; no supports. A membrane over the bore's holes, pushed out after printing. Captive M3 nuts in the flange. Four rC printed on 2026-12-29 and fitted to the tub on 2026-12-31. Fender slot not drawn yet |
| P05 | Dished wheel hub + side ring | ASA | 4 | D | rC | It 1 | Dish up; no supports. Captured M3 nuts for the set screw and the ring's screws, no heat-set inserts. Four rC hubs printed on 2026-12-26 and 27, one per plate, and fitted on 2026-12-31 |
| P06 | Tire, Ø 100 × 36 lug tread | TPU 95A | 4 | D | rA | It 1 | No supports; drive keys inside. In PLA: a rigid ring, keys at `latch_clearance`, two grooves for O-rings if it slips |
| P07 | Shell, 205 × 176 × 32 mm | ASA | 1 | E F | rA | It 4 | Top face on a textured plate |
| P08 | Fender | ASA, charcoal | 4 | K | rA | It 4 | Arc flat; snap arm in plane |
| P09 | Lidar mast | ASA | 1 | F G | rA | It 2 | Key tab down |
| P10 | Rain hood + 3 pillars | ASA | 1 | G | rA | It 7 | Dome up; pillars printed flat |
| P11 | Front bumper | TPU 95A | 1 | H | rA | It 3 | Flexure tabs in plane. In PLA: thinner, longer flexures for the switch travel (2 mm proposed) |
| P12 | ToF bezel | ASA | 2 | tub pocket | rA | It 3 | Holds sensor and cover window; lower one tilted |
| P13 | Cable gland body + cap | ASA + TPU ring | 4 | B | rA | It 7 | Threads printed vertical |
| P14 | Speaker box | ASA | 1 | J | rA | It 4 | Sealed box, fires at flank grille |
| P15 | Mic pod | ASA + TPU | 1 + 4 | J | rA | It 4 | Under top mic holes; TPU isolators. In PLA: foam pads in place of the isolators |
| P16 | GNSS antenna mount | ASA | 1 | J | rA | Add-on | Optional: print it only with the GNSS add-on. The antenna sees the sky through the 2 mm shell |
| P17 | E-stop body + collar | ASA, red cap | 1 | J | rA | It 4 | Takes over the e-stop button from P24 once the shell is on. Collar seals at the shell |
| P18 | Battery tray | PETG | 1 | tub floor | rA | It 1 | Plate down, wall up; no supports. Takes the Tenergy 31084-07 in either listed size, 111 × 73 or 116 × 67 mm. Screws to the floor's four nuts at x = 0 with M3 × 10, or to rA's inserts with M3 × 8, `cad/joints/tub_floor.scad`, and covers the rest of the grid ([issue 164](https://github.com/aic3/auto_rover/issues/164)). Printed on 2026-12-17 |
| P19 | Electronics plate | PETG | 1 | J | rB | It 1 | Top face down, board side up; no supports. Hangs under the lid, screwed down from the lid's top at four grid points. M3 holes at the lid's grid points with cable-tie grooves up to 40 mm long, broken along each row so the first layers print as one piece, and the IMU's posts at the center, which block grid points (±10, ±10) |
| P20 | Vent cover | ASA | 1 | tub rear | rA | It 7 | Shields the membrane vent |
| P21 | Shell latch, quarter-turn | ASA | 4 | E | rA | It 4 | Print upright |
| P22 | Shell edge seal | TPU 95A | 1 | E | rA | It 7 | Flat strip pressed into the shell rim |
| P23 | Light pipe | Translucent PETG | 1 | shell channel | rA | It 4 | Snap-in; replace if it yellows |
| P24 | Service panel | ASA | 1 | J | rB | It 1 | Underside on the bed; no supports. Over the lid's service window: e-stop, kill switch, charging socket and cable slot. Print its `gauge` piece first and try the switches |
| P25 | Raspberry Pi 5 mount | PETG | 1 | J | rA | It 2 | Underside on the bed; no supports. On top of the lid, ahead of the mast |
| P26 | Wheel press, stand and pusher (workshop tool) | PLA | 1 | D | rA | It 1 | Stand on its foot, pusher on its cap; no supports. Pushes a P05 hub out of its P06 tire, toward the flange side, with the side ring off |
| P27 | Pod nut holder (workshop tool) | PLA | 1 | C | rA | It 1 | Plate down, pins up; no supports. Holds the four M3 nuts in a P04 pod's flange while you drive joint C's screws. Two printed on 2026-12-30 |

## Joints

Screws only clamp: ribs, keys and slots carry the load, so plastic threads never do.

| Joint | Between | How | Hardware |
| --- | --- | --- | --- |
| A | P02 lid ↔ P01 tub | Screws through the lid into captive nuts in ten bosses inside the tub wall. The TPU gasket, in a groove in the lid, sits on the wall's 3 mm top, outside the screw line. Drawn in `cad/joints/joint_A.scad` | 10 × M3 × 12 and 10 M3 nuts. Indoors 4 of each are enough |
| B | P13 gland ↔ P01 tub | Printed coarse thread into a boss; cap squeezes TPU ring on the cable | none |
| C | P04 pod ↔ P01 tub | The pod's neck fills a U-slot in the tub wall, open at the bottom, and the slot carries the load. A flange inside the tub takes countersunk screws from outside. The pod goes in from below, through a notch in the tub floor. The pod nests inside the dished hub. Drawn in `cad/joints/joint_C.scad` | 16 × M3 × 8 countersunk, 16 M3 nuts. Plus 8 × M3 × 6 countersunk into the gearbox faces |
| D | P05 hub ↔ shaft, P06 tire ↔ hub | D-bore + set screw, reached through a hole in the tire; six hub lugs engage keys in the tire, one wider; a screwed side ring, 2 mm larger across than the flange so a flipped tire won't take it, retains it. A PLA tire slides on with `latch_clearance`. Drawn in `cad/joints/joint_D.scad` | 4 × M3 × 8 set screws, 12 × M3 × 8 button head, 16 inserts |
| E | P07 shell ↔ P02 lid | Quarter-turn latches, two locating pins, TPU edge seal on the tub wall below the lid seam | none |
| F | P09 mast ↔ P02 lid, through P07 collar | Key tab fixes lidar zero to the URDF; collar never touches the mast | 3 × M3 × 12; 4 × M2.5 for the lidar |
| G | P10 hood ↔ P09 mast | Three slim pillars snap in; their scan angles are masked | none |
| H | P11 bumper ↔ P01 tub | Flexure tabs in slots press sealed microswitches. TPU or PLA tabs fit the same slots | 2 microswitches |
| J | P14–P17, P19, P24, P25 ↔ P02 lid grid | Common base pattern on the 10 mm M3 grid, with captive nut pockets under the lid. The add-ons screw down into the nuts from above. P19 hangs under the lid on four M3 × 12 screws from above into its own nuts, has a hole at every other grid point it covers, and covers the lid's nut pockets, so fit an add-on's nuts before P19. Drawn in `cad/joints/joint_J.scad` | M3 + captive nuts |
| K | P08 fender ↔ P04 pod | Snap arm into pod slot; keeps tire clearance constant | none |
