# P26 wheel press

Revision **rA**. A workshop tool, not part of the rover: one stand and one pusher. It pushes a P05 hub out of its P06 tire, using joint D's sizes ([cad/joints/joint_D.scad](../../joints/joint_D.scad)). The owner asked for it on 2026-12-26, to take the tires off the rB hubs so the hubs can be swapped for rC.

The hub's face flange sits in the tire's outboard counterbore, and at 89.9 mm across it's wider than the tire's 84 mm bore. So the hub can only leave the tire toward its outboard face, the flange side, and the side ring must come off first.

| | |
| --- | --- |
| Stand | Tube, 92 mm inside and 96.8 mm outside, 40 mm to the face the tire sits on. That face is a flange out to 105 mm across, the tire's whole face outside the counterbore, with a 4 mm collar around the tread that centers the tire. The hub's flange and lugs drop through the tube |
| Pusher | Cup, 82 mm across, 45 mm tall, with a 6 mm cap. It goes into the tire's bore and presses on the rim's open end. It stops 18 mm short of the center boss |
| Print | Stand on its foot, pusher on its cap. No supports. 0.2 mm layers, PLA |
| Slicer estimate | Stand 3 h 37 min and 42.9 g, pusher 3 h 52 min and 48.8 g, in PrusaSlicer 2.7.2 with the MK3S profile at 205 °C after a 215 °C first layer |

## Export

```bash
cd cad/parts/P26_wheel_press/src
openscad --hardwarnings -D 'piece="stand"' -o P26_stand_rA_PLA.stl P26_wheel_press.scad
openscad --hardwarnings -D 'piece="pusher"' -o P26_pusher_rA_PLA.stl P26_wheel_press.scad
```

## Use

1. Take the wheel off the motor, and take off the side ring if it's fitted.
2. Stand the stand on its foot, collar up, on a flat board wider than 97 mm. The foot is an open tube, so a clamp's pad pressed straight on it would push up into the bore and onto the hub.
3. Set the wheel in the collar, flange side down. The tread drops inside the collar, which centers it, and the tire's face sits on the stand's top flange. The hub's flange is then inside the stand's bore, touching nothing.
4. Put the pusher on the hub's open end, cap up. Its wall sits on the rim's end.
5. Press the pusher down slowly, and the hub slides out of the tire into the stand. A bar clamp or an F-clamp works best, from the cap to the board under the stand. The stack is about 118 mm tall at the start, plus the board, so a bench vise needs jaws that open that far. The hub moves 33 mm.
6. If you use a mallet instead, lay a block of wood over the whole cap and tap the middle of the block lightly and evenly. PLA is brittle, and a hard blow can crack the tire's 5 mm ring or a lug. Several light taps work better than one hard one.

`tools/test_parts.py` checks that the stand holds the tire's face, the collar centers the tire, the hub drops through the stand, the pusher passes through the tire, and the pusher reaches the hub's rim.

## Not measured yet

- Nobody has pressed a tire off yet. The rA tire went onto its hub as a tight fit on 2026-12-11, so the force needed isn't known.

## Revisions

- **rA** (2026-12-26): first version.
