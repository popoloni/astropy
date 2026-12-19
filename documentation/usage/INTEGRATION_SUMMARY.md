# Planning a mosaic

Use a mosaic when a target extends beyond one image or when you want to frame neighbouring objects together. A large object may span multiple panels even if it is the only object in the composition.

## Compare the candidates

Run from the repository root with the supplied Milano profile.

```sh
python3 -S astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17 --mosaic-only
```

Look for M45 and NGC 1435 in the same group. To see the individual objects as well, replace `--mosaic-only` with `--show-members`. To favour groups when assigning time, use `--schedule mosaic_groups`. A strategy changes priorities and can affect how duplicate members appear.

## Why nearby objects may stay separate

- **Field size.** The instrument and mount must support the requested mosaic. For example, Dwarf Mini automatic groups require EQ. An object without enough size information can remain an individual candidate.
- **Common time.** All members must be visible together for long enough. A target that rises after its neighbour has left the opening cannot share that exposure.
- **Camera clearance.** The planner checks the group centre and field envelope against the balcony. The corners can clip an obstruction even when each centre appears clear.
- **Work in progress.** Logged integration for a single pointing stays with that pointing. A new group with a different centre cannot claim it.

## Budget the session

Inspect **Exposure and panels** for the estimated grid, total frames and required time. Include the remaining integration and setup time when comparing the goal with a continuous clear interval. The panel estimate approximates the acquisition pattern. Confirm the composition and overlap on the telescope before observing.

See the [instrument table](../INSTRUMENTS.md), [exposure guide](../EXPOSURE.md), [balcony geometry](../BALCONY.md) and [grouping code](../../analysis/mosaic_analysis.py).

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/INTEGRATION_SUMMARY.md)
