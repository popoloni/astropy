# Plan your first night

On iPhone or iPad, follow the [mobile setup guide](../../mobile_app/README.md) and open the [illustrated app manual](../guide/AstroScope_Guide.pdf). The steps below are for a desktop computer with a copy of the full repository.

## Get a text report

Open a terminal in the folder containing `config.json`. Use Python 3.10 or later. If your system supplies time-zone data, you can get a report without installing anything.

```sh
python3 astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz
```

For a standard-library check, use `python3 -S` in place of `python3`.

The report covers one dusk-to-dawn session, including projects you can continue on another night. In the early hours it can still be the previous evening’s session. To plan a particular night, add `--date YYYY-MM-DD` with the date of **local dusk**.

The repository’s desktop defaults are Cavriglia and DWARF Mini in Alt/Az. The app starts at Milano with Vespera Passenger. Use the same location, balcony, tripod position, telescope and mount when comparing results. To reproduce a saved balcony profile and exposure settings, copy the app’s `observatory.json` beside `config.json` after backing up any existing file. The copies are independent.

## Find a saved tripod position

Run the following command from the installation containing your observing data.

```sh
python3 astromultinightplanner.py --list-observatories
```

Each line under a location gives the balcony name, position name and a pair of arguments. Copy the pair into any night, multi-night or seasonal command. For example, `--location milano --position main` uses Milano's original position. A position ID identifies its balcony within a location. Omitting `--position` uses the first position of the first balcony there. If a position was deleted, list the choices again.

To add a location or position from a desktop browser, run `python3 mobile_app/main.py`, open **Setup → Observatories** and follow the [app instructions](../../mobile_app/README.md). Stop the app before copying data files. An individual location export belongs in **Observatories → Import**, separate from the complete `observatory.json` store.

## Try a known night

```sh
python3 astronightplanner.py --report-only --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz --object M44
```

With the supplied settings, the report shows Milano, civil dusk near 17:14 CET, dawn near 07:24 CET and M44 visible from about 21:32 to 02:42. The time after midnight is on 18 December. A measured opening or a different twilight setting can change these times.

- Read **Visibility** for the clear intervals and **Best individual block** for a time that suits this target alone.
- Check **Recommended exposure**, the grid and any crop or Moon warning. The estimate depends on brightness, filter, frame length and the sky during each interval.
- Choose one **Recommended schedule**. Each strategy offers an alternative for the same night. The telescope controller handles the actual exposures.

## Add charts

Create a virtual environment in the repository. On macOS or Linux, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python astronightplanner.py --date 2026-12-17 --location milano --scope vespera_passenger --object M44
```

On Windows PowerShell, create the environment with `py -3 -m venv .venv` and use `.\.venv\Scripts\python.exe` in place of `python` for the final two commands. A desktop window requires a graphical Matplotlib backend and at least one eligible target.

## Choose a planner

| Your question | Command or guide |
| --- | --- |
| What can I finish in a single session? | `python astronightplanner.py --report-only` |
| Which projects can I start or continue? | `python astromultinightplanner.py --report-only` |
| Can I photograph nearby objects together? | [Mosaics and panel counts](MOSAIC_FEATURES_SUMMARY.md) |
| Which weeks deserve a closer look? | [Seasonal planning](trajectory_analysis_quick_reference.md) |
| Why is a target missing? | [Filters and visibility](../ADVANCED_FILTERING_GUIDE.md) |
| How do I read the graphs? | [Night charts](../../plots/README.md) |

Use `--help` with any planner to list its options. For mount limits and camera fields, see [instruments](../INSTRUMENTS.md).
