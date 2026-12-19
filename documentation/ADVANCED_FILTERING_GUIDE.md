# Find a target and explain a missing result

An object can be in the catalogue, clear the balcony for a while and still be absent from the schedule. Work through those checks in order.

## Narrow the list in the app

Open **Targets**. Clear the search, set **All targets** and **Whole night**, then try a name or catalogue number. The search also checks mosaic members. Changing these controls leaves the night's plan intact.

| Question | Control |
| --- | --- |
| What enters the opening first? | Sort by **First visible**. Choose a local clock time to keep only targets clear at that instant. |
| What can I track without a break? | Sort by **Longest block**. Expand a row to check its individual intervals. |
| What suits my imaging priorities? | Sort by **Best imaging**. Use **Name** for an alphabetical list. |
| Where did my target go after grouping? | Choose **Mosaics** and search its name. **Individual** shows separate targets. |
| Which projects may need another session? | Choose **Multi-night**. |
| Where could the Moon interfere? | Choose **Near Moon**. Expand a row to read the affected times. Proximity can apply to only part of the track. |

## Change what the planner calculates

In **Setup**, confirm the location, balcony, tripod position, scope, mount and evening. Tap **View updated night** after making changes.

1. For a shorter dark period, change **Twilight** from civil (Sun at −6°) to nautical (−12°) or astronomical (−18°).
2. Lower **Min. visible (h)** to include short visits. Two clear intervals of 40 minutes each pass a one-hour threshold. A continuous one-hour exposure still needs a longer interval.
3. Enable **Allow multi-night integration** for longer projects. Clear **Hide duplicate mosaic members** if you also want separate entries.
4. Check **Balcony** for the selected instrument. **Charts** shows the path and the portions where the whole planned field clears your [opening](BALCONY.md).

## Filter a desktop report

From the repository root, try half an hour of minimum visibility and astronomical twilight with the DWARF Mini in EQ.

```sh
python3 astromultinightplanner.py --report-only --date 2026-12-17 --location milano --scope dwarf_mini --mount eq --type nebula --threshold 0.5 --twilight astronomical --frame 30
```

`--type` matches part of a type such as `emission_nebula`. Replace it and its value with `--object M44` for one lookup. These restrictions apply **before** grouping. For a [mosaic search](user-guides/MOSAIC_FEATURES_SUMMARY.md), remove them and use `--mosaic-only`.

If a target is missing from every night, check [catalogue size and aliases](user-guides/CATALOG_USER_GUIDE.md). If it appears but has no booking, check [exposure, logged progress and scheduling](SESSION_PLANNING_GUIDE.md).
