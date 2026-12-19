# Choosing when the observing night starts

In AstroScope, open **Setup**, select **Twilight**, then tap **View updated night**. Check the evening and morning times beside the chosen site. The setting changes the planning window and may change which objects qualify.

| Setting | Geometric altitude of the Sun’s centre | What to expect |
| --- | --- | --- |
| Civil | −6° | Longest of these windows. The sky can still be bright near the ends. |
| Nautical | −12° | Later dusk and earlier dawn. |
| Astronomical | −18° | Shortest window. Some summer nights never reach it. |

The shipped [configuration](../../config.json) sets `visibility.twilight_type` to `civil`. Sunset and sunrise are separate events. Local light pollution, clouds and moonlight can affect the background throughout the night.

## Choose a night on the command line

Both `astronightplanner.py` and `astromultinightplanner.py` accept `--twilight civil`, `--twilight nautical` or `--twilight astronomical`. Run from the repository root.

```sh
python3 -S astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-10-24 --twilight nautical --object M33
```

For the supplied Milano site, nautical dusk is about 19:27 CEST on 24 October and dawn is about 05:47 CET on 25 October. The clock moves back overnight. The elapsed time is about 11 hours 20 minutes, including the repeated hour. In spring the missing hour shortens the night.

## How the planner selects dates

- `--date` picks the local **evening**. During an ongoing night, automatic selection after midnight still uses the previous evening. After dawn it selects the next night. [Simulation](../development/phases/SIMULATION_FIX_SUMMARY.md) has its own date convention.
- [The twilight routines](../../astronomy/celestial.py) search for the crossings in UTC between two local noons, then return the results in the site’s time zone. The legacy name `find_astronomical_twilight` follows the configured setting.
- If the required crossings do not occur, the planner can report `NoSolarEventError`. Try a shallower twilight angle when the Sun stays too high, or select a different night.

See [the reference dates](../coordinate-system-fixes/COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md) for examples around daylight saving transitions.

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/CONFIGURABLE_TWILIGHT_SYSTEM.md)
