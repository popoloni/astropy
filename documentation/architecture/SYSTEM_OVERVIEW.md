# How an observing night is calculated

Start with the [app manual](../guide/AstroScope_Guide.pdf) for a tour or the [desktop quick start](../user-guides/QUICK_START.md) for commands. This page explains which parts of the project produce the results.

## Choose an entry point

| Entry point | What it does |
| --- | --- |
| [mobile_app/main.py](../../mobile_app/main.py) | Starts the planner. Pythonista presents a web view. Juno can display the local page in its Browser tab. |
| [astronightplanner.py](../../astronightplanner.py) | Plans one evening. Use `--report-only` for text or enable desktop charts. |
| [astromultinightplanner.py](../../astromultinightplanner.py) | Uses the same command with partial integrations, mosaics and duplicate suppression for one evening. Repeat for subsequent evenings as accepted exposure accumulates. |
| [astroseasonplanner.py](../../astroseasonplanner.py) | Samples Thursday evenings in the selected calendar period and compares them. Check the actual date with a night planner before observing. |
| [wrappers](../../wrappers/README.md) | Supply commonly used command options and forward the user's arguments. |

## Follow a calculation

1. **Select the setup.** [Session selection](../../config/session.py) uses [the observatory directory](../../config/observatories.py) to combine the locations in [config.json](../../config.json) with local changes, balconies and positions. The chosen tripod position identifies the opening and history for the telescope in [scope_data.json](../../scope_data.json) and the selected mount. A lock keeps simultaneous requests from mixing observer or instrument settings. Leaving the selection restores the previous context.
2. **Resolve the evening.** [Time conversion](../../astronomy/time_utils.py) reads the site's IANA time zone. [Sun and Moon calculations](../../astronomy/celestial.py) set the evening and morning boundaries. The [night planner](../../analysis/night_plan.py) uses UTC for elapsed times and site time for displayed clocks. A skipped or repeated local hour can change the length of the night.
3. **Check the field.** The [catalogues](../../catalogs/) supply positions, dimensions and brightness. [Visibility](../../astronomy/visibility.py) and [balcony geometry](../../astronomy/balcony.py) check the usable intervals for the selected field. [Mosaic grouping](../../analysis/mosaic_analysis.py) tests combined framing. A target can need several panels even if it is the only object in the field.
4. **Estimate exposure.** [Camera and filter settings](../../config/exposure.py), [scattered moonlight](../../astronomy/moon_sky.py) and the [exposure calculation](../../astronomy/exposure.py) inform the [imaging plan](../../analysis/imaging.py). Read [the assumptions](../EXPOSURE.md) before relying on an estimate.
5. **Schedule and display.** The [scheduler](../../analysis/scheduling.py) places integrations in available time. The [report](../../analysis/reporting.py), desktop [plots](../../plots/README.md) and mobile views present different aspects of the result. A target's best individual interval can overlap another one. The schedule resolves those conflicts.

## How the app refreshes

[The local server](../../mobile_app/ios_app.py) binds to the device's loopback interface. [The interface](../../mobile_app/planner.js) requests the calculation and can poll again if it takes longer than one request. A change of inputs gets a new request identifier. The server keeps a small number of completed results so a retry can retrieve its own plan. Keep the script running while using the browser.

[Display preferences](../../mobile_app/preferences.py) go in `astroscope-display.json`. Saved observing data go in `observatory.json`. Both files belong to that installation. See [backup and migration](../CLEANUP_README.md) before replacing the project.

## When two results differ

Check the **evening, site, balcony, tripod position, telescope, mount, twilight and minimum visible time** first. A clean desktop checkout and a fresh mobile setup start with different equipment. Then match the balcony profile, multi-night and duplicate options, gain, filter, frame length, Bortle or SQM and logged time. Use [the comparison tests](../../tests/README.md) in a clean checkout before changing the calculations.

The [iOS builder](../../utilities/build_ios.py) packages the shared Python code, web interface, catalogues and reading material. Desktop plotting and the independent Astropy checks stay in the full development environment.
