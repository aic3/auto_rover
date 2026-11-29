# Design boards

Source files of the v1 rover design canvas. The live, editable canvas is [here](https://claude.ai/artifact/9YDuxrsUY6zF2vz2v8wCCS) (private until shared).

| Board | Shows |
| --- | --- |
| `Exterior.dc.html` | Shelled rover, side and front, with finish callouts |
| `Main.dc.html` | General arrangement: dimensioned side and top views, shell see-through |
| `Exploded.dc.html` | All 23 printed parts pulled apart, joints A–K tagged |
| `Joints.dc.html` | Section sketch and hardware for each joint |
| `Parts.dc.html` | Print plan, height stack, non-printed parts, print settings |
| `canvas.json` | Board layout on the canvas |

These are Design Component files: they render inside the canvas runtime (`support.js`), not as standalone pages. They are kept here so the drawings are versioned with the project.

The tables in [../parts.md](../parts.md) are the authoritative part and joint registry; if a board and that file disagree, the file wins and the board should be updated.
