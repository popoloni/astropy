# Find or add a catalogue object

The planner reads local data. Start with **Targets** and search a catalogue number such as `M33` or `NGC 598`. On desktop you can check an alias for a specific site and date from the project root.

```sh
python3 astromultinightplanner.py --report-only --location milano --scope vespera_passenger --date 2026-12-17 --object "NGC 598"
```

Look for **M33 / NGC 598 (Triangulum Galaxy)**. If an object has no clear time that night, check whether it reached the planner catalogue before changing your [visibility settings](../ADVANCED_FILTERING_GUIDE.md).

```sh
python3 -c "from catalogs import get_objects_from_catalog, get_object_by_name; print(get_object_by_name('NGC 598', get_objects_from_catalog()))"
```

A final `None` means the lookup found no match.

## Where the entries come from

The default [configuration](../../config.json) selects the JSON files in [catalogs](../../catalogs). The loader combines object and SIMBAD records, matches identifiers and uses nebula boundaries when available. The number of rows read from disk can be much larger than the final target count.

- `visibility.min_total_area` sets the size threshold in **square arcminutes**. The supplied 225 corresponds to a 15′ × 15′ field.
- With `catalog.merge` enabled, built-in favourites can pass this threshold even when small. The selected source takes precedence over a duplicate built-in entry. Disabling merge removes the supplement and its size exception.
- When the source is unavailable the planner can fall back to built-in objects. If you see familiar targets but your own entries are missing, check the startup messages.

## Use your own CSV

1. Back up `config.json` and copy [objects.csv](../../catalogs/objects.csv) to `catalogs/my_objects.csv` in the full repository.
2. Keep the header and save as UTF-8 with semicolons between fields. The example below shows one existing entry with a shortened comment.
3. Inside the existing `catalog` section set `"use_csv_catalog": true` and `"catalog_name": "catalogs/my_objects.csv"`. Set `"merge": false` for just your valid CSV rows.
4. Run `python3 -m json.tool config.json` to check the syntax. Restart the planner and check for skipped rows. To restore the supplied settings, restore the backup.

```csv
Object;Type;Ideal Date;RA;Dec;FOV;Magnitude;Comments
M44 / NGC 2632;O Clus;30-Jul;08h 40m;+19° 58';1.6°x1.6°;4.0;Beehive Cluster
```

Use hours and minutes for RA, signed degrees and arcminutes for Dec, and explicit angular units on **both** dimensions. The FOV here is the object's apparent size. Blank, `-` and `99.9` denote unknown magnitude. The planner needs brightness data to estimate exposure. Keep identifiers stable to preserve [logbook history](../SESSION_PLANNING_GUIDE.md).
