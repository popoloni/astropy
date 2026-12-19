# From a catalogue position to a visible target

A point on the map answers one question. A photographic plan also needs enough unobstructed time and space for the frame. Check each step in order.

1. **Identify the object.** Compare catalogue identifiers and [right ascension units](DSO_COORDINATE_SYSTEM_FIX_SUMMARY.md). A mosaic centre can differ from any member’s position.
2. **Match the instant.** Use the site’s local evening date. A time after midnight belongs to the next calendar date. Compare the zone label as well as the hour.
3. **Check the direction.** Read altitude above the horizon and [azimuth clockwise from true north](AZIMUTH_CALCULATION_FIX_SUMMARY.md). The path can cross 0° without leaving the opening.
4. **Check the frame.** Match the selected telescope, mount, roll, [balcony profile](../BALCONY.md) and clearance setting. The centre can pass under a ceiling while a sensor corner clips it.
5. **Check the interval.** An obstruction may divide a long visible span into several shorter blocks. Compare total visibility, the longest continuous block and the remaining integration separately.

The early fixes addressed coordinate conventions and date handling. The current [visibility calculation](../../astronomy/visibility.py) and [night planner](../../analysis/night_plan.py) also account for the field and scheduling rules. See [why target lists can differ](../project/DSO_SELECTION_UNIFICATION_PLAN.md).

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/COORDINATE_SYSTEM_FIXES_SUMMARY.md)
