# Understand the seasonal report

Start with the [monthly example](../trajectory_analysis_quick_reference.md). Use one site, opening, camera and filter throughout a comparison. The script reuses the nightly planner and the saved measurements and integration history for that setup. Each Thursday is an independent opportunity. A suggested exposure in one week adds no time to the next week's logbook.

## Read one row

With the supplied Milano and Vespera Passenger settings for **17 December 2026**, the Thursday sample has these values.

| Column | Example | Meaning |
| --- | ---: | --- |
| Observable | 83 | Objects that meet the total clear-time threshold |
| Config | 46 | Objects with a signal estimate whose remaining integration fits a continuous opportunity, including completed projects |
| Exp-Lim | 25 | Objects still needing exposure that fail the one-night check |
| Moon% | 54.6 | Illuminated fraction of the Moon at the start of the selected twilight window, as a percentage |
| M-Free | 25 | Objects counted under Config with no Moon proximity warning during their clear intervals |
| Mosaics | 5 | Feasible groups that pass the single-night checks |

These columns overlap. Some visible objects lack a brightness estimate. Some can share a composition even though their individual exposures differ. **Moon-free** refers to proximity. Scattered moonlight can still lengthen an exposure. See [the exposure model](../../EXPOSURE.md).

## Compare weeks

The weekly score rewards a choice of targets and longer nights. It adds 2 points per observable object, 5 per object meeting the one-night check, 10 per Moon-free object, 15 per group, 25 per Moon-free group and 5 per elapsed night hour. It deducts up to 50 points in proportion to lunar illumination and stops at zero. Use it as a relative ranking. Weather, seeing and your own availability can change the best date.

An individual recommendation uses a different score. It favours low lunar illumination, a large angular separation from the Moon halfway between dusk and dawn and clear intervals without proximity warnings. The object tables focus on targets with at least one Moon-free sample. **Best Weeks** lists selected weeks in calendar order. **Best Month** uses the month occurring most often among up to five top samples.

In **Mosaic Groups Analysis**, **Individual** means the object itself spans several panels. **Group** means it can share a field with other objects. Both can apply in the same week. See [panel planning](../MOSAIC_FEATURES_SUMMARY.md).

## Refine the result

- Match `--twilight`, `--threshold` in hours, `--frame` in seconds and `--overhead` in seconds to your nightly settings.
- Compare a DWARF Mini in `--mount altaz` and `--mount eq` separately. The Mini needs EQ for automatic grouping.
- Use `python3 astroseasonplanner.py --precision-info` to inspect available calculation modes. The `--high-precision` option requests high mode for that run.
- Book the actual night using the [session guide](../../SESSION_PLANNING_GUIDE.md). The weekly figure compares counts and scores. The nightly report checks which exposures fit together.
