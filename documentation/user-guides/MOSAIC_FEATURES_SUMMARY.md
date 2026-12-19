# Decide how many panels to capture

A **group** tells you which objects can share a composition. A **panel** covers one camera field within it. One large nebula may need several panels, while two close objects can fit in one.

## Check a composition

1. In **Setup** choose the location, balcony, tripod position, telescope and mount. Tap **View updated night**.
2. In **Targets**, choose **Mosaics** and expand a group. Read the shared interval first, then compare the individual member times. For one large object, choose **Individual**.
3. Open **Exposure and panels**. Check the grid, frame count per panel, total exposure and any crop or missing-magnitude warning. Use **Sky → Fit FOV** to see a single frame and **Sweep** when available to inspect the mosaic against the balcony edges. **Restore** returns to the previous view. Confirm the composition in the telescope controller.

| Instrument and mode | Single frame | Planning limit |
| --- | --- | --- |
| Vespera Passenger Alt/Az | 2.40° × 1.80° | 4.16° × 4.16° preset. The grid estimates equivalent time for continuous CovalENS scanning. |
| DWARF Mini Alt/Az | 2.135° × 1.201° | One field. A crop covers only part of an oversized object. |
| DWARF Mini EQ | 2.135° × 1.201° | Up to 2 × 2 panels with at least 20% overlap, about 3.844° × 2.162° in total. |

The wide finder and the imaging camera have different fields. Check [instrument presets](../INSTRUMENTS.md) and [exposure assumptions](../EXPOSURE.md) when changing cameras.

## Try a desktop example

From the full project root, run

```sh
python3 astromultinightplanner.py --report-only --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz --mosaic-only
```

With the supplied settings, look for **M45, NGC1435** under **Mosaic groups**. The shared window runs from about 17:14 to 21:49 CET. The 1 × 2 grid needs an estimated 7 frames per panel. At 10 seconds each the total is **140 seconds**. Only M45 supplies a magnitude here. The time needed to reveal the fainter nebulosity remains uncertain.

## If a group is missing

The planner starts with nearby pairs and can add members up to four. It checks the combined dimensions, the overlap of their clear intervals and clearance of the whole field. A target with its own logged integration stays separate. Groups depend on the night, instrument and [minimum visibility setting](../ADVANCED_FILTERING_GUIDE.md).

- Omit `--mosaic-only` for groups and ungrouped targets. The summary counts eligible objects before grouping.
- Add `--show-members` to the multi-night planner to retain individual alternatives.
- For complete integrations only, try `astronightplanner.py --mosaic`. Add `--no-duplicates` to hide group members as separate targets.

Record accepted time against the exact group in the [logbook](../SESSION_PLANNING_GUIDE.md).
