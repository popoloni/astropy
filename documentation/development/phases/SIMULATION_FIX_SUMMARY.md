# Simulating an observation after midnight

An earlier planner version lost the import for `get_simulated_datetime` during refactoring. The current [simulation helper](../../../utilities/time_sim.py) interprets the requested clock time in the selected site’s time zone.

## Two ways to choose a night

Run these commands from the repository root.

```sh
python3 -S astronightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17
python3 -S astronightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-18 --simulate-time 00:15
```

In the first command, `--date` picks the evening of 17 December. With `--simulate-time`, the date is the calendar date of the simulated clock reading. At 00:15 in Milano on 18 December, the night that began on 17 December is still in progress.

Use a site-local time without an explicit UTC offset. A clock reading in a spring gap or repeated autumn hour can be invalid or ambiguous. Choose an unambiguous time, or use the evening date alone to plan the whole night.

See [twilight and clock changes](../../features/CONFIGURABLE_TWILIGHT_SYSTEM.md).

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/SIMULATION_FIX_SUMMARY.md)
