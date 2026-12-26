# P26 wheel press

Revision **rA**. A workshop tool, not part of the rover: one stand and one pusher. It pushes a P05 hub out of its P06 tire, using joint D's sizes ([cad/joints/joint_D.scad](../../joints/joint_D.scad)). The owner asked for it on 2026-12-26, to take the tires off the rB hubs so the hubs can be swapped for rC.

The hub's face flange sits in the tire's outboard counterbore, and at 89.9 mm across it's wider than the tire's 84 mm bore. So the hub can only leave the tire toward its outboard face, the flange side, and the side ring must come off first.

| | |
| --- | --- |
| Stand | Tube, 92 mm inside, 96.8 mm outside, 40 mm tall. It holds the tire's outboard face outside the counterbore, and the hub's flange and lugs drop through it |
| Pusher | Cup, 82 mm across, 45 mm tall, with a 3 mm cap. It goes into the tire's bore and presses on the rim's open end. It stops 18 mm short of the center boss |
| Print | Stand on its foot, pusher on its cap. No supports. 0.2 mm layers, PLA |
| Slicer estimate | Stand 2 h 55 min and 34.8 g, pusher 3 h 31 min and 45.3 g, in PrusaSlicer 2.7.2 with the MK3S profile at 205 °C after a 215 °C first layer |

## Export

```bash
cd cad/parts/P26_wheel_press/src
openscad --hardwarnings -D 'piece="stand"' -o P26_stand_rA_PLA.stl P26_wheel_press.scad
openscad --hardwarnings -D 'piece="pusher"' -o P26_pusher_rA_PLA.stl P26_wheel_press.scad
```

## Use

1. Take the wheel off the motor, and take off the side ring if it's fitted.
2. Stand the stand on a bench, or between a vise's open jaws.
3. Set the wheel on it, flange side down, so the flange sits inside the stand and the tire rests on its rim.
4. Put the pusher on the hub's open end, cap up. Its wall sits on the rim's end.
5. Press the pusher down. A vise or a bar clamp is best: close it slowly, and the hub slides out of the tire into the stand. The stack is about 120 mm tall at the start, and the hub moves 33 mm.
6. If you use a mallet instead, tap the middle of the cap lightly and evenly, with a block of wood on top. PLA is brittle, and a hard blow can crack the tire's 5 mm ring or a lug. Several light taps work better than one hard one.

`tools/test_parts.py` checks that the stand holds the tire's face, the hub drops through the stand, the pusher passes through the tire, and the pusher reaches the hub's rim.

## Not measured yet

- Nobody has pressed a tire off yet. The rA tire went onto its hub as a tight fit on 2026-12-11, so the force needed isn't known.
- The stand bears only on the tire's last 1 mm of base and its tread lugs. If the tire's face dents, print the stand with a wider top.

## Revisions

- **rA** (2026-12-26): first version.
