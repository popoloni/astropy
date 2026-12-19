# Planner shortcuts

Each script starts a planner with common options already selected. Use the full repository and run the commands below from the folder containing `config.json`. For the interactive iPhone or iPad app, see [mobile setup](../mobile_app/README.md).

## Start with a report

```sh
python3 wrappers/run_report_only.py --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz --object M44
```

Check the evening, site and telescope at the top. With the supplied settings the window runs from **17:14 CET** to **07:24 CET** the next morning. Omit `--date` to use the current or next night. Without a site and scope the repository defaults to Cavriglia and DWARF Mini in Alt/Az. To match the app, use the same `observatory.json`. Run `python3 astronightplanner.py --list-observatories` and copy the `--location` and `--position` pair for the desired balcony and tripod position. Match the scope and mount as well.

## Choose a shortcut

The first nine scripts accept the [night planner options](../documentation/user-guides/QUICK_START.md). Add `--help` to list them or `--report-only` to skip charts. For charts, follow [desktop setup](../README.md#start-on-a-computer).

| File | What it does |
| --- | --- |
| [run_report_only.py](run_report_only.py) | Print the single-night report. |
| [run_with_plots.py](run_with_plots.py) | Add charts for the night. |
| [run_quarters.py](run_quarters.py) | Split the sky chart into four consecutive parts of the same night. |
| [run_quarters_report.py](run_quarters_report.py) | Print the same text as `run_report_only.py`. The quarters option affects charts only. |
| [run_longest_duration.py](run_longest_duration.py) | Chart the schedule that favours long visibility windows. |
| [run_max_objects.py](run_max_objects.py) | Chart the schedule that favours early finishes to fit more targets. |
| [run_optimal_snr.py](run_optimal_snr.py) | Chart the schedule that favours signal accumulation. |
| [run_mosaic_analysis.py](run_mosaic_analysis.py) | Include groups and prioritise them in the single-night schedule. |
| [run_mosaic_plots.py](run_mosaic_plots.py) | Include partial integrations and eligible groups for this evening. Hide duplicate group members by default. |
| [run_telescope_analysis.py](run_telescope_analysis.py) | Look up instrument data or estimate performance for a target type. |

The report compares multiple scheduling strategies. Choose **one** schedule for your session. For mosaics on the DWARF Mini, select **EQ**. Add `--mosaic-only` for groups alone or `--show-members` to keep individual members in the multi-night list.

```sh
python3 wrappers/run_mosaic_plots.py --location milano --scope dwarf_mini --mount eq --quarters
```

In Pythonista, open a shortcut in the full project and tap Run for its defaults. In a script saved next to `config.json`, you can pass options directly.

```python
from wrappers import run_report_only

plan = run_report_only.main(["--location", "milano", "--scope", "vespera_passenger"])
```

## Check a telescope

Use `list` for IDs and supported mounts. The `analyze` and `exposure` commands accept `--mount`. Session duration is in minutes, Moon illumination is a fraction from 0 to 1, target size is in arcminutes and seeing is in arcseconds.

```sh
python3 wrappers/run_telescope_analysis.py list
python3 wrappers/run_telescope_analysis.py analyze dwarf_mini --mount eq
python3 wrappers/run_telescope_analysis.py exposure dwarf_mini emission_nebula --mount eq --duration 90 --moon 0.3
python3 wrappers/run_telescope_analysis.py quality vespera_passenger galaxy --size 30 --seeing 2
python3 wrappers/run_telescope_analysis.py compare galaxy --magnitude 9 --size 30
```

These estimates help compare equipment. For an observing date, filter, measured opening, local sky brightness, changing Moon and remaining exposure, use the [night planner](../documentation/SESSION_PLANNING_GUIDE.md). To write a copy of the instrument database, run `python3 wrappers/run_telescope_analysis.py export --filename my_scopes.json`. Choose a fresh filename because export replaces an existing file.
