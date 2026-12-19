# AstroScope

Plan a night of deep-sky photography from your balcony. AstroScope checks when the **whole camera frame** clears your walls, railing and ceiling, estimates how much exposure you need and proposes a sequence of targets. The telescope's own controller handles pointing and capture.

**[Open the illustrated app manual (PDF)](documentation/guide/AstroScope_Guide.pdf)** · [iPhone and iPad setup](mobile_app/README.md) · [Desktop quick start](documentation/user-guides/QUICK_START.md) · [All guides](documentation/README.md)

## Start on iPhone or iPad

1. Download the [project ZIP](https://github.com/popoloni/astropy/archive/refs/heads/main.zip) and extract it into a writable folder. Keep the entire folder together. If you use iCloud, wait for the files to download.
2. In **Pythonista 3.4**, run [mobile_app/main.py](mobile_app/main.py). In **Juno 5**, open the project folder, set the same file as the script target, run it and open **Output → Browser**. No package installation is needed on iOS.
3. On first launch, **Sky** shows the current observing night for **Milano · Vespera Passenger · Alt/Az** with no target selected. Tap the active tab to get back to **Setup**. The app remembers your last working choices.
4. Choose your actual equipment and tap **View updated night**. In **Balcony**, [measure the opening](documentation/BALCONY.md) from the camera lens. The supplied limits are examples. Check the first and last exposures at each obstruction.
5. In **Targets**, tap a row to select it in **Sky** and **Charts**. Compare the longest clear interval with the exposure estimate. Use **Plan → Tonight** to check for conflicts before programming your telescope.

Leave the script running. **Full screen** expands the map within the host window. If Pythonista cannot open Wikipedia, hold the link, copy it and paste it into Safari. See [upgrading, data transfer and troubleshooting](mobile_app/README.md).

## Start on a computer

Use Python 3.10 or later and run commands from the folder containing `config.json`. To reproduce the manual's example, use the local **evening** of 17 December 2026. A report runs with the standard library when the system has time-zone data for the site.

```sh
python3 astromultinightplanner.py --report-only --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz
```

With the supplied settings, the civil twilight window is **17:14 CET to 07:24 CET** the following morning. Omit `--date` for the current or next observing night. The source checkout defaults to **Cavriglia · DWARF Mini · Alt/Az** on the command line. Supply location, telescope and mount explicitly to match the app.

| What you want to do | Command |
| --- | --- |
| Find integrations you can finish in one night | `python3 astronightplanner.py --report-only` |
| Include partial integrations and mosaic groups for one evening | `python3 astromultinightplanner.py --report-only --location milano --scope dwarf_mini --mount eq` |
| Compare weekly opportunities within a month | `python3 astroseasonplanner.py --month 12 --no-plots` |
| Open the planner in a local browser | `python3 mobile_app/main.py` |
| Build a smaller iOS ZIP without personal history | `python3 utilities/build_ios.py` |

For plots and the desktop test suite, use a virtual environment. On macOS or Linux run the following commands. On Windows use `py -m venv .venv`, activate with `.venv\Scripts\Activate.ps1` in PowerShell, then use `python` in place of `python3`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 astronightplanner.py --date 2026-12-17 --location milano --scope vespera_passenger --object M44
```

Use `--help` on any planner to see its options. The desktop [Astropy library](https://www.astropy.org/) provides reference calculations for tests. The iOS planner runs independently of that package.

## Keep your observations

Back up **observatory.json** in the project root. It holds balcony profiles, exposure settings and accepted integration time. Copy it beside `config.json` in a new installation. Preserve any custom site definitions under their original IDs. Copy **astroscope-display.json** only if you want to restore the previous app view and setup. Separate installations maintain separate files.

## Go further

- [Match your camera and mount](documentation/INSTRUMENTS.md) and [calculate exposures, filters and mosaic panels](documentation/EXPOSURE.md).
- [Register a wide-angle photo](documentation/PHOTO.md) or [measure a balcony with a tape](documentation/BALCONY.md).
- [Choose a scheduling strategy](documentation/IMAGING.md), [read desktop charts](plots/README.md) or [run a preset](wrappers/README.md).
- [Check the installation](tests/README.md), [reproduce the manual](documentation/guide/README.md) or [review changes](documentation/CHANGELOG.md).
