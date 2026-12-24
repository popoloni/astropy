# AstroScope 1.5.0 beta 1 · Mini Sync RC4

**[Download the beta for iOS](https://github.com/popoloni/astropy/raw/refs/heads/feature/1.5.0-beta.1/downloads/AstroScope-Balcony-1.5.0-beta.1-RC4-iOS.zip)** · [SHA-256](downloads/AstroScope-Balcony-1.5.0-beta.1-RC4-iOS.zip.sha256) · [Website and Beta shortcut](https://popoloni.github.io/astropy/#beta) · [Stable 1.4.2](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip)

**[Mini Sync RC4 illustrated guide](documentation/guide/AstroScope_Mini_Sync_RC4_EN.pdf)** · [Manuale italiano RC4](documentation/guide/AstroScope_Mini_Sync_RC4_IT.pdf) · [Full beta guides](https://popoloni.github.io/astropy/#beta) · [Night files and telescope transfer](documentation/night-plans/README.md)

Mini Sync RC4 is built into the mobile beta. Run the usual Beta shortcut online or use the ZIP. If you tested the standalone RC4 script, retire it and launch the beta directly. Open **Plan → Tonight → Mini Sync · RC4** with DWARF Mini selected.

- In **Setup** choose DWARF Mini in Alt/Az. **Auto** reserves at least 90 minutes of continuous imaging per object under Bortle 8–9 skies and 60 minutes elsewhere. A measured SQM takes precedence. Choose a cap of 1–6 objects across the night.
- Read existing plans with **Piani sul Mini**. If necessary, recalculate after the last scheduled field. Check the selection again and review the local dates on both sides of midnight.
- **Review plan** and **Check device** do not write to the telescope. A supervised send requires manual gain, single fields, a compatible synced reference and explicit confirmation. Verify any uncertain result before considering another send. Vespera Passenger supports status checks only.

Plan a night of deep-sky photography from your balcony. AstroScope checks when the **whole camera frame** clears your walls, railing and ceiling, estimates how much exposure you need and proposes a sequence of targets. The telescope's own controller handles pointing and capture.

[iPhone and iPad setup](mobile_app/README.md) · [Desktop quick start](documentation/user-guides/QUICK_START.md) · [All guides](documentation/README.md)

## Start on iPhone or iPad

1. Use the [RC4 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.5.0-beta.1-RC4-iOS.zip) for the beta (or the [1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) for stable) and extract it into a writable folder. Keep the entire folder together. If you use iCloud, wait for the files to download.
2. In **Pythonista 3.4**, run [mobile_app/main.py](mobile_app/main.py). In **Juno 5**, open the project folder, set the same file as the script target, run it and open **Output → Browser**. No package installation is needed on iOS.
3. On first launch, **Sky** shows the current observing night for **Milano · Vespera Passenger · Alt/Az** with no target selected. Tap the active tab to get back to **Setup**. The app remembers your last working choices.
4. In **Setup → Observatories**, choose or add your location, balcony and tripod position. Tap **Use this position**, choose your telescope and mount, then tap **View updated night**. In **Balcony**, [measure the opening](documentation/BALCONY.md) from the camera lens. The supplied limits are examples. Check the first and last exposures at each obstruction.
5. In **Targets**, tap a row to select it in **Sky** and **Charts**. Compare the longest clear interval with the exposure estimate. Use **Plan → Tonight** to check for conflicts before programming your telescope.

Leave the script running. **Full screen** expands the map within the host window. If Pythonista cannot open Wikipedia, hold the link, copy it and paste it into Safari. See [upgrading, data transfer and troubleshooting](mobile_app/README.md).

## One address, several views

Add a **Location** for a new address. At the site use **Use current location** or enter decimal coordinates. Verify the elevation, suggested time zone and Bortle class. For a second opening at the same address, add a **Balcony**. If you move the tripod between two marks on one balcony, add a **Tripod position**. Each position keeps separate openings and observing records for each telescope and mount.

**Duplicate** copies openings and imaging settings. Accepted exposures and edge checks stay with the original. **Milano, Lozio and Cavriglia** are protected against deletion. See [the illustrated steps on pages 56–61](https://popoloni.github.io/astropy/downloads/AstroScope_Guide_1_5_0_beta1.pdf).

## Start on a computer

Download the [full source](https://github.com/popoloni/astropy/archive/refs/heads/feature/1.5.0-beta.1.zip) for the scripts. Use Python 3.10 or later and run commands from the folder containing `config.json`. To reproduce the manual's example, use the local **evening** of 17 December 2026. A report runs with the standard library when the system has time-zone data for the site.

```sh
python3 astromultinightplanner.py --list-observatories
python3 astromultinightplanner.py --report-only --date 2026-12-17 --location milano --position main --scope vespera_passenger --mount altaz
```

With the supplied settings, the civil twilight window is **17:14 CET to 07:24 CET** the following morning. Omit `--date` for the current or next observing night. The source checkout defaults to **Cavriglia · DWARF Mini · Alt/Az** on the command line. For the same setup as the app, use the same `observatory.json` and copy the `--location` and `--position` pair from the listing. Omit `--position` to use the first position on the first balcony. All three planners accept these options. Match the scope and mount as well.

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

Back up **observatory.json** in the project root. It holds the locations you added, balconies, positions, exposure settings and accepted integration time. Copy it beside `config.json` in a new installation. Your 1.4.1 measurements and logs remain under **Main balcony → Main position**. Preserve manually configured locations and instruments under their original IDs. Copy **astroscope-display.json** only if you want to restore the previous app view and setup. Separate installations maintain separate files.

To transfer one location, use **Setup → Observatories → Export**. On the other device choose **Import → Import as new**. Existing locations stay unchanged. Keep exports private because they contain precise coordinates and observation history.

## Go further

- [Match your camera and mount](documentation/INSTRUMENTS.md) and [calculate exposures, filters and mosaic panels](documentation/EXPOSURE.md).
- [Register a wide-angle photo](documentation/PHOTO.md) or [measure a balcony with a tape](documentation/BALCONY.md).
- [Choose a scheduling strategy](documentation/IMAGING.md), [read desktop charts](plots/README.md) or [run a preset](wrappers/README.md).
- [Check the installation](tests/README.md), [reproduce the manual](documentation/guide/README.md) or [review changes](documentation/CHANGELOG.md).
