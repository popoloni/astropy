# Check your AstroScope installation

Start in the folder containing `astronightplanner.py`. Use a clean copy of the source for repeatable results. A saved balcony opening, exposure setting or observing log can change which targets appear. Keep your observing files in your everyday installation.

If you want to plan tonight’s observations, open the [app manual](../documentation/guide/AstroScope_Guide.pdf) or the [quick start](../README.md).

## Check both planners with Python alone

Run this from a desktop terminal. The command uses the bundled catalogs and standard library.

```sh
python3 -S tests/run_tests.py
```

Look for **11/11 reports passed**. The checks use Milano, Vespera Passenger and the evening of 17 December 2026. They exercise single-night and multi-night reports, mosaic grouping and all seven scheduling choices. This fixed date makes the result independent of today’s sky.

If you copied the **full source** into Pythonista or Juno, open and run [comprehensive_test_pythonista.py](integration/comprehensive_test_pythonista.py). It runs the same cases inside one interpreter. The smaller iOS distribution contains the app and omits the desktop test suite.

## Run the desktop tests

Use a fresh Python 3.10+ environment with Europe/Rome and America/New_York time zones available. Install the desktop packages in that environment only. The tests use Astropy for independent reference values and Matplotlib for charts. Node.js enables the optional offline Wikipedia checks.

```sh
python3 -m pip install -r requirements.txt
python3 -m pytest -q -rs
```

The last lines show failures and reasons for any skipped tests. The default command searches `tests/`. This keeps historical Kivy demonstration launchers under `mobile_app/` from starting during collection. The [desktop launcher](test_runner.py) accepts the same pytest options and returns the same exit status.

### Choose a smaller check

| What you want to verify | Command |
| --- | --- |
| App and planner agreement across civil, nautical and astronomical twilight | `python3 -S tests/regression/test_frontend_consistency.py` |
| Local evenings, daylight saving and app schedules | `python3 -S -m unittest tests.test_local_twilight tests.test_ios_night_plan` |
| Locations, protected defaults, position histories, transfers, GPS and desktop selection | `python3 -S -m unittest tests.test_observatories tests.test_observatory_transport tests.test_geolocation tests.test_observatory_cli` |
| Weekly and seasonal calculations | `python3 -S -m unittest tests.test_desktop_season` |
| Command-line options and reporting, including unknown targets | `python3 tests/integration/test_astropy_params.py` |
| An example session at 01:30 local time | `python3 -S tests/integration/run_test_simulation.py` |
| Compare grouping and duplicate handling | `python3 -S tests/demo/run_demo.py` |
| Preview a four-part chart with scheduled exposures highlighted | `python3 tests/unit/test_yellow_labels.py` |

The chart preview needs a graphical desktop. Faint bars mean a clear opening. A solid bar marks a scheduled exposure, and gold indicates Moon proximity. The filename comes from an older chart design.

### Run the regression groups

```sh
python3 tests/regression/run_all_regression_tests.py --save-as regression-results.json
```

Omit `--save-as` for terminal output only. The JSON summary includes each test’s outcome and the pytest exit code. The optional `--phase` and `--baseline` flags label the result. They do not change the test cases. You can also run the [night](regression/run_astronightplanner_tests.py), [season](regression/run_astroseasonplanner_tests.py), [mosaic](regression/run_mosaic_plots_tests.py) and [mobile](regression/run_mobile_app_tests.py) groups separately.

These entry points replace the historical scenario runner. Each group includes comparisons of real app and planner results for a fixed evening. Test settings use temporary files or explicit arguments. You do not need a separate scenario file or edits to `config.json`.

## Verify the iOS build and manual

For the [RC5 beta](../documentation/guide/README.md), run the following from the source checkout. The first command uses simulated devices and a simulated Vaonis profile. The second runs the packaged app, including the browser suites, and prints the ZIP digest in the results. Install Playwright and its Chromium browser on the desktop, or point `BROWSER_PATH` to an installed Chrome executable.

```sh
python3 -S -m unittest tests.test_mini_sync tests.test_passenger_schedule tests.test_vaonis tests.test_orion_plan tests.test_orion tests.test_orion_cleanup
python3 tests/check_mobile_release.py --ios downloads/AstroScope-Balcony-1.5.0-beta.1-RC5-iOS-docs2.zip --jobs 3 --output /tmp/astroscope-rc5
```

The [release checks](../documentation/guide/README.md) explain how to build a temporary iOS ZIP, exercise the interface with Playwright, save screenshots and verify the guide. Follow those steps on a desktop. The [observatory walkthrough](browser_observatories.py) uses simulated location readings and permission failures. Check the real permission prompt, accuracy, time zone and file transfer on your device, along with opening external links and returning to the app.

## Understand the accuracy checks

See [Sun, Moon and clock changes](ASTRONOMY_ACCURACY_SUMMARY.md) and [stars and deep-sky objects](DSO_PRECISION_ACCURACY_SUMMARY.md) for the reference methods, sample results and limits of each comparison.
