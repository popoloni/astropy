# AstroScope 1.5.0 beta 1 · RC5

**[Download the RC5 beta for iOS](https://github.com/popoloni/astropy/raw/refs/heads/feature/1.5.0-beta.1/downloads/AstroScope-Balcony-1.5.0-beta.1-RC5-iOS-docs2.zip)** · [SHA-256](downloads/AstroScope-Balcony-1.5.0-beta.1-RC5-iOS-docs2.zip.sha256) · [Beta website & shortcut](https://popoloni.github.io/astropy/#beta) · [Stable 1.4.2](https://popoloni.github.io/astropy/#download)

| Telescope | English · PDF | Italiano · PDF |
|---|---|---|
| DWARFLAB · DWARF Mini | [Mini field guide](documentation/guide/DWARF_Mini_EN.pdf) | [Manuale Mini](documentation/guide/DWARF_Mini_IT.pdf) |
| Vaonis · Vespera Passengers | [Passengers field guide](documentation/guide/Vespera_Passengers_EN.pdf) | [Manuale Passengers](documentation/guide/Vespera_Passengers_IT.pdf) |

Plan offline in Pythonista 3.4 or Juno 5. Under **Plan → Tonight** the two telescopes have different transfer paths.

- **Mini Sync RC4** reads the DWARF Mini queue and schedules up to six Alt/Az fields over local Wi-Fi. Review times, site and hardware before confirming. The Mini can move automatically. Keep DWARFLAB available.
- **Passenger V2.6** creates Singularity drafts: generic, linked to one Vespera Passengers, or linked with new multi-night captures. The owner confirmed all three imports on iPhone. Only the optional profile transfer needs an internet connection and a Singularity login. It uses a non-public Vaonis service that may change. The planner does not store passwords or account tokens on disk. A draft **does not start the telescope**. Use Singularity to verify and activate it outdoors. Cloud cleanup is optional, not part of installation.
- Both profiles apply minimum continuous integration and a nightly target limit before scheduling. Auto uses at least 90 minutes at Bortle 8–9 or 60 minutes under darker skies. A measured moonless SQM takes precedence.

[Transfer and recovery](documentation/night-plans/README.md) · [Passenger field tests (IT)](documentation/night-plans/vaonis-passengers.md) · [General beta guides](https://popoloni.github.io/astropy/#beta) · [Stable setup reference](documentation/guide/AstroScope_Guide.pdf)

Plan a night of deep-sky photography from your balcony. AstroScope checks when the **whole camera frame** clears your walls, railing and ceiling, estimates how much exposure you need and proposes a sequence of targets. The telescope's own controller handles pointing and capture.

[iPhone and iPad setup](mobile_app/README.md) · [Desktop quick start](documentation/user-guides/QUICK_START.md) · [All guides](documentation/README.md)

## Start on iPhone or iPad

1. Use the [RC5 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.5.0-beta.1-RC5-iOS-docs2.zip) for the beta (or the [1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) for stable) and extract it into a writable folder. Keep the entire folder together. If you use iCloud, wait for the files to download.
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
