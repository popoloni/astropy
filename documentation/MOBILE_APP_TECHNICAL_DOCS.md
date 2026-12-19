# How the mobile planner works

AstroScope uses the Python engine in this repository to calculate the night. A local web page draws the map and charts and sends edits back to the same Python process. The planner works offline. Opening Wikipedia needs a network connection.

For installation see [iOS setup](mobile-app/SETUP_GUIDE.md). For the controls see the [illustrated manual (PDF)](guide/AstroScope_Guide.pdf).

## From Run to the first map

1. [main.py](../mobile_app/main.py) temporarily removes previously imported AstroScope packages from the interpreter and places the current project first on the import path. This allows repeated runs after an upgrade in a host that reuses Python. It restores the prior modules and path when the planner exits.
2. [ios_app.py](../mobile_app/ios_app.py) starts an HTTP server on `127.0.0.1` with an available port and a random path. Only the complete address printed for **this run** opens the planner.
3. Pythonista presents a full-screen `ui.WebView` while a worker thread serves requests. Closing the view shuts down the worker. Juno opens the page in its Output browser. On desktop Python, the launcher requests a new browser window. In the latter two cases the script keeps serving until stopped.
4. [planner.html](../mobile_app/planner.html) and [planner.js](../mobile_app/planner.js) load the available settings and last display preferences. The selected setup determines which calculation to request.

## Trace a request

Paths below are relative to the session address. The server serves a fixed set of assets. If you add a JavaScript file, check both `SCRIPTS` in the server and the [iOS packaging list](../utilities/build_ios.py).

| Request | Purpose |
| --- | --- |
| GET `options` | Read the location directory with balconies and positions, camera choices, saved preferences and exposure settings. |
| GET `plan` | Calculate the selected evening and return tracks, clear intervals, schedules, the observing profile and text report. |
| GET `simbad`, `constellations` | Read the local sky catalogues. |
| GET `position` | Convert a sky position at a specified instant for the selected site. |
| POST `observatories` | Create, edit, duplicate or delete a location, balcony or position. Export a location or import an export under a fresh ID. |
| POST `geolocation` | Ask Pythonista for a current location reading when requested by the user. Other hosts use browser geolocation. |
| POST `edit` | Validate and save an opening, exposure settings, imaging settings, target progress or an edge observation. Also handles restore and undo operations. |
| POST `fit` | Preview a refined opening from the recorded edge checks. The user can review it before saving. |
| POST `preferences`, `display` | Save interface choices and red mode. |
| POST `photo` | Ask Pythonista's image picker for a photograph and return the selected image as JPEG. Other hosts use the file chooser. |
| POST `wikipedia` | Request a host browser handoff for an English Wikipedia article or search. If the handoff fails, hold the link to copy it. |

### Why a slow calculation can return 202

The browser assigns an `X-Night-Request` identifier to a calculation. HTTP 202 means the browser should poll again with the same identifier and parameters. The server runs one of these jobs at a time and retains up to three jobs so a dropped connection can retrieve its result. Changing an input requires a new identifier. Avoid replaying an edit blindly after a lost response. Check whether it was saved first.

[config/session.py](../config/session.py) serializes setup changes while the shared modules use the selected settings. It restores the previous settings on leaving the calculation. [analysis/night_plan.py](../analysis/night_plan.py) builds the night used by the app and command-line planners. To compare their results, first match the evening, location, tripod position, equipment, opening, twilight, visibility threshold, duplicate handling and integration settings.

The server sends both **elapsed minutes from the UTC start** and **local clock labels**. Preserve this distinction in chart and slider code. Elapsed time keeps increasing during a daylight-saving change even if the local clock repeats an hour.

## How location entry works

[Observatories](../mobile_app/observatories.js) accepts typed coordinates or **Use current location**. [Geolocation](../mobile_app/geolocation.js) requests a reading only on demand. On Pythonista, [the native adapter](../mobile_app/geolocation.py) uses the host's built-in location service. Browser readings provide coordinates and accuracy. Check elevation separately. A failed request leaves manual entry available.

The bundled [tz-lookup 11.8.0](https://github.com/photostructure/tz-lookup) map runs locally in JavaScript under [CC0](../mobile_app/tz-LICENSE.txt). Its boundaries are based on [timezone-boundary-builder](https://github.com/evansiroky/timezone-boundary-builder) and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Treat the suggestion as approximate near borders and coastlines. Always review the site's IANA zone before saving. Python uses the chosen zone for the date's actual offset and daylight-saving transitions.

## Where changes go

The following files are in the project root. [Setup and migration](mobile-app/SETUP_GUIDE.md) explains how to preserve personal data.

| File | Responsibility |
| --- | --- |
| [config.json](../config.json) and [scope_data.json](../scope_data.json) | Site definitions, mobile defaults and instrument profiles. Keep IDs stable across updates. |
| `observatory.json` | Location overrides, named balconies and positions, profiles and history by location, position, telescope and mount. Also contains site brightness, per-camera settings and general exposure options. |
| `astroscope-display.json` | Interface choices managed by [preferences.py](../mobile_app/preferences.py). Separate from observation history. |

[Observatory storage](../config/observatories.py) keeps the original `location/scope/mount` keys for the initial position (`main`). Additional positions append their ID to that key. The ID is unique within its location, so renaming a balcony or position keeps its data attached. If the position is omitted, the first position on the first balcony is used. An explicit unknown position is rejected. Run `python3 astronightplanner.py --list-observatories` to find ID pairs.

A location export contains coordinates, sky brightness, all balconies and positions, and their saved setups and history. Import creates a separate location. Global preferences, camera settings and display choices stay in the receiving installation. Duplicating a setup omits logs, previous versions and edge observations.

The editor supplies a complete setup and the revision returned with the plan. A save increments the store revision. A second page with an older revision must load the latest state before editing or previewing a fit. The revision check protects against stale pages within a session. Use one running copy per working folder.

## Check a change

Run `python3 -S mobile_app/main.py` from the repository root for a local desktop check. Stop the server with Ctrl+C. For a release, [build the mobile ZIP](MOBILE_APP_DEPLOYMENT_GUIDE.md) and follow the [browser and hardware checks](guide/README.md). Recheck the affected operation in the actual host, especially location permission, GPS accuracy, photo access, external links, rotation and closing the app. Browser tests simulate device location.
