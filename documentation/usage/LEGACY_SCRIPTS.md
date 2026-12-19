# Replace an old command

If a bookmark or older guide sends you to [the archive](../../legacy/README.md), use a current command below. Run these from the project root, alongside `config.json`. Follow the [desktop quick start](../user-guides/QUICK_START.md) for chart dependencies. On iPhone or iPad, use the [app launcher](../../mobile_app/README.md).

## Night and season reports

Use the local evening date, including for a session that ends after midnight. The first command checks what can be finished in one night. The second includes projects you can continue later. The third compares weeks within December.

```sh
python3 astronightplanner.py --report-only --location milano --scope vespera_passenger --date 2026-12-17
python3 astromultinightplanner.py --report-only --location milano --scope vespera_passenger --date 2026-12-17
python3 astroseasonplanner.py --month 12 --no-plots
```

## Mosaic trajectories

To replace `plot_mosaic_trajectories.py`, use the current planner's mosaic options. This example allows partial integrations and selects groups alone. The DWARF Mini requires EQ for mosaic mode.

```sh
python3 astromultinightplanner.py --location milano --scope dwarf_mini --mount eq --mosaic-only --schedule mosaic_groups --date 2026-12-17
```

To list each group’s members, angular separations and shared visibility intervals in text, run

```sh
python3 utilities/analyze_mosaic_groups.py --location milano --scope dwarf_mini --mount eq --date 2026-12-17
```

If no chart opens, check the text report for eligible groups. Omit `--mosaic-only` to include single targets. See [panel counts and groups](../user-guides/MOSAIC_FEATURES_SUMMARY.md) and [planner shortcuts](../../wrappers/README.md).

## Constellation charts

The first command opens Orion in Matplotlib. The second lists available constellation IDs. The last saves an SVG file without opening a browser.

```sh
python3 utilities/constellation_visualizer.py Ori
python3 utilities/show_all_constellations.py --all
python3 utilities/show_all_constellations.py Ori --no-live --output images/orion.svg
```

## Errors from older copies

A missing `imaging` key, an import error for `pytz` from the planner or an error mentioning `ZoneInfo.localize` can indicate a historical launcher. Check the script path first. Keep a backup of your saved files and follow the [upgrade instructions](../../mobile_app/README.md) before moving them to a new copy.
