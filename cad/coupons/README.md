# Tolerance coupons

A printed hole comes out smaller than drawn, and a printed tab comes out wider, by an amount that depends on the printer, the material and the slicer settings. We measure that once per printer and material with these coupons, record it in the robot profile under `materials.tolerances`, and the part CAD reads it from there (cad/README.md: "Dimensions come from the profile").

Print them in iteration 0, before any real part. For now only the PLA coupon is needed, since every part prints in PLA ([ADR 0009](../../docs/adr/0009-pla-for-every-part-for-now.md)). Print the TPU one when the TPU tires come. Reprint them when you change the printer, the nozzle, the filament brand or the slicer profile.

## Print

`tolerance_coupon.scad` makes both coupons. You need [OpenSCAD](https://openscad.org) 2021.01 or newer.

```bash
cd cad/coupons
openscad --hardwarnings -D 'material="PLA"' -o coupon_PLA.stl tolerance_coupon.scad
openscad --hardwarnings -D 'material="TPU"' -o coupon_TPU.stl tolerance_coupon.scad
```

`--hardwarnings` stops the render on a warning. Without it, a mistyped variable only prints a warning and you get an STL with default sizes.

| Coupon | Size | Filament | Slicer |
| --- | --- | --- | --- |
| PLA (or ASA in iteration 7) | 78 × 76 × 7.5 mm, three pieces | about 12 g | The settings you'll print parts with: 0.2 mm layers, 3 walls, 25 % infill. Flat on the bed, no supports |
| TPU | 78 × 14 × 4 mm | about 4 g | The settings for the tires (P06): 0.2 mm layers, slow, 100 % infill |

Slice with PrusaSlicer's "Original Prusa i3 MK3S & MK3S+" printer profile, as for parts.

Don't commit the STL files. They're made from the `.scad` file in seconds.

Each feature has its drawn offset from nominal engraved beside it, in hundredths of a millimeter, so `+20` means 0.20 mm over.

## Measure

Let the coupons cool for an hour first. You don't need a ruler or calipers. Each test is a fit, and the engraved label tells you the size. You need:

- A 3.0 mm drill bit (smooth end first), or an M3 screw from the [BOM](../../docs/bom.md) hardware. Household items such as nails or skewers vary too much to use.
- Six M3 heat-set inserts from the BOM set, 4.0 mm OD × 5.7 mm, and a soldering iron. If your inserts differ, change `insert_d` and `insert_depth` in the `.scad` file.
- The two loose pieces that print beside the PLA coupon. The long flat one (20 × 5 × 3 mm) is the tab for the slots. The short, thick one (12 × 4 × 4 mm) is the hub lug for the TPU strip, so keep it until you print that.

You can do the rows in any order, and skip one until you have what it needs. Its fit then stays at the placeholder in `cad/lib/fits.scad`.

| Row | Test | Record |
| --- | --- | --- |
| Holes (bottom row) | Find the smallest hole the drill bit or M3 screw slides through by hand, without turning it | `hole_offset`: that hole's label, in mm. `+20` is 0.20 |
| Insert bores (middle row) | Set an insert into each bore with the iron, at the temperature you'll use for parts (about 200 °C for PLA). After 10 min, drive an M3 screw in and out three times | `insert_bore`: the diameter, `insert_d` (4.0 mm) plus the label, of the bore where the insert went in straight, sits flush, didn't spin and didn't push plastic out around the top. If two qualify, take the smaller |
| Slots (top row) | Push the loose tab end first into each slot | `latch_clearance`: the label of the narrowest slot the tab enters by hand |
| TPU key slots | Press the loose PLA lug down into each slot of the TPU strip. Each slot is the gap between two tire keys that a hub lug fills (joint D) | `key_clearance`: the label of the slot that grips the lug firmly but lets you press it in with your thumb. If two qualify, take the smaller. It may be negative, which means the TPU is stretched over the lug |

These animations show each PLA row, using the example values below. Green means it fits and red means it's too tight.

| Holes | Slots | Insert bores |
| --- | --- | --- |
| ![An M3 screw stops on the -10, 0 and +10 holes and slides through the +20 hole](media/coupon_holes.gif) | ![The loose tab won't enter the 0, +10 and +20 slots and slides into the +30 slot](media/coupon_slots.gif) | ![Inserts set with a soldering iron: plastic pushes up at -20, the insert sits crooked at +30, and it sits flush at +10](media/coupon_inserts.gif) |

`media/render.py` makes them from the coupon model, so they stay in step with it. Run it after you change the coupon (it needs OpenSCAD, ImageMagick and ffmpeg).

Write the numbers in mm into `ros2_ws/src/twinrover_description/profiles/base.yaml`, regenerate the Unity profiles (see `unity/README.md`) and the CAD params (see `cad/README.md`), and note the printer, nozzle, filament and slicer profile in the commit message. If no feature fits, for example every hole is too tight, or the first step already fits loosely, the right value lies past the end of the row. Shift that row's steps in the `.scad` file and print again. A first step that fits snugly is the right value, and you don't need to reprint.

For example, a PLA coupon where the `+20` hole, the `+10` bore, the `+30` slot and the `-10` key slot fit gives:

```yaml
  tolerances:
    PLA: {hole_offset: 0.20, insert_bore: 4.10, latch_clearance: 0.30}
    TPU95A: {key_clearance: -0.10}
```

These are made-up numbers to show the format. Only measured ones go in the profile.
