# Build the portable AstroScope project

For a ready-made copy, download the [AstroScope 1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip). You can also [run the full repository on iOS](mobile-app/SETUP_GUIDE.md). Build the smaller archive when you want to send only the planner, its local data and supporting notes to an iPhone or iPad. The extracted project runs inside Pythonista 3.4 or Juno 5. There is no signing or App Store installation step.

[App manual (PDF)](guide/AstroScope_Guide.pdf) · [First session](MOBILE_APP_SOLUTION.md) · [Release checks](guide/README.md)

## Build on a desktop

Use Python 3.10 or later. From the repository root run the following command.

```sh
python3 -S utilities/build_ios.py
```

The [builder](../utilities/build_ios.py) writes **AstroScope_Balcony_iOS.zip** in the current directory and replaces any archive of that name. Move an older build first if you need to keep it. The builder checks Python syntax against 3.10 and scans for imports of known desktop dependencies.

The top-level folder inside the ZIP is `AstroScope_Balcony/`. It contains `mobile_app/main.py`, the local interface, Python calculation modules, catalogues, settings, the [quick start](../mobile_app/README.md) and seven reference pages. The offline time-zone lookup and its CC0 notice are included. The builder also copies the illustrated PDF into `documentation/guide/` for offline reading. If you are regenerating a missing manual, build it first and rerun the ZIP builder before distribution.

### Before sharing

- Check [config.json](../config.json) for **private site names and coordinates**. The builder includes the locations in that file and the instruments from the root [scope_data.json](../scope_data.json).
- The archive's default flags follow `ios.default_location` and `ios.default_scope` in the configuration. The supplied choices are Milano and Vespera Passenger. Building leaves your desktop files unchanged.
- The archive excludes `observatory.json`, `astroscope-display.json`, desktop scripts, wrapper shortcuts, tests and the Kivy prototype. Locations saved in **Observatories** stay in your working folder. [Transfer your personal files separately](CLEANUP_README.md) when upgrading.

## Verify the build

A quick integrity check reads every archive entry.

```sh
python3 -m zipfile -t AstroScope_Balcony_iOS.zip
```

For a release, install the **desktop** test tools in the [verification guide](guide/README.md), then exercise the exact ZIP you intend to distribute. Use a fresh output directory.

```sh
python3 tests/check_mobile_release.py --ios AstroScope_Balcony_iOS.zip --output mobile-evidence
```

Review `mobile-evidence/summary.json` for failures. The tests run against a temporary extraction and include browser interactions and simulated host launches.

## Transfer and confirm on the device

1. Extract the ZIP into a new writable folder and wait for every cloud file to download.
2. Follow the [installation and migration steps](mobile-app/SETUP_GUIDE.md) for your host. Keep your previous folder as a backup.
3. Launch `mobile_app/main.py`. Open **Setup → Observatories**. Check **Use current location**, the suggested zone and manual entry. Add a test balcony and position, tap **Use this position**, choose the telescope and tap **View updated night** and verify the new opening in **Balcony**. Select a target in **Targets**, then check **Sky → Fit FOV → Restore**.
4. Relaunch the app and confirm your preferences. Test **Export** and **Import as new** with a throwaway location. Check rotation, the photo picker and external article links on the physical device.
