# Shared course cases

Both course readers run every file here: `course.load` in `test_course.py`, and Unity's `Course.FromUtf8` on the raw bytes in `Tests/CoreTests~/WorldTests.cs`. So if one reader changes a limit or starts accepting a case, CI fails.

- `good_*.json` must load in both. `good_on_the_limits.json` sits on the 1000 m and 100 m limits, with poses on the bounds' edges and a box centered on the (1000, -1000) corner, and `good_nested_64_deep.json` on the nesting limit. `good_yard_with_hills_and_sun.json` has a hill just under the 10° limit and the brightest sun allowed, 150 klux.
- `bad_*.json` is valid JSON that both readers refuse for its values.
- `syntax_*.json` isn't UTF-8 JSON as `course.load` reads it, with at most one BOM. Both readers refuse it before looking at the values. Unity's test reads each file as bytes, as `WorldBuilder` does.

To add a case, add a file with the right prefix. Neither test lists the files, so nothing else changes.
