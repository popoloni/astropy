# Pick a week for imaging

Use `astroseasonplanner.py` to compare **Thursday evenings** at one site with one instrument. Each point samples a single night. Recheck the date you intend to use, especially if you observe at the weekend.

## Start with one month

From the full project root, run

```sh
python3 astroseasonplanner.py --month 12 --no-plots --location milano --scope vespera_passenger --mount altaz
```

Use `python3 astroseasonplanner.py --list-observatories` and copy the `--location` and `--position` pair to compare a particular balcony and tripod position. Without `--position`, the planner uses the first position of the first balcony at that location.

The planner uses the current year at the selected site. Check the year, time zone and instrument in the first few lines. Look for **Week Comparison** and the starred row, then check **Top 5 Recommendations**. The report also lists the best weeks for individual objects.

| Period | Replace `--month 12` with |
| --- | --- |
| Any month | `--month 1` through `--month 12` |
| Calendar quarter | `--quarter Q1`, `Q2`, `Q3` or `Q4` |
| Half year | `--half H1` or `--half H2` |
| Full year | `--year` or omit the period option |

Choose one period. The `--year` flag takes no number. A full year runs a separate calculation for each of 52 or 53 weeks. To keep the text report, append `> season.txt` to the command using a new filename.

## Check the night

For example, Thursday of ISO week 51 in 2026 falls on 17 December. Use the actual evening date from the report to see the clear intervals, Moon warnings, frame counts and booking alternatives.

```sh
python3 astronightplanner.py --report-only --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz --mosaic
```

For partial integrations, run `astromultinightplanner.py` with the same site, position, date and instrument. On iOS, enter these settings in **Setup** and use **Plan → Tonight**.

## Show the weekly chart

After [desktop setup](QUICK_START.md), omit `--no-plots`.

```sh
python3 astroseasonplanner.py --month 12 --location milano --scope vespera_passenger --mount altaz
```

See [how the weekly ranking works](advanced/trajectory_analysis_documentation.md) for the meaning of the counts, scores and Moon labels. For a curve showing the path of a target during one evening, use the [night charts](../../plots/README.md).
