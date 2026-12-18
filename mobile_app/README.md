# AstroScope 1.4.1 for iPhone and iPad

Extract the entire ZIP into a new writable folder. Keep the catalogs, configuration, scripts and web interface together. Wait for any cloud files to finish downloading. Use **one** of these launch methods.

- **Pythonista 3.4** — copy the entire folder into Pythonista's files. Open and run [mobile_app/main.py](main.py). The interface opens inside Pythonista.
- **Juno 5** — open the extracted root folder as a project, choose `mobile_app/main.py` as the script target, press Run and open the Browser tab in Output.

The app serves its own interface on a random loopback port. If the view does not appear automatically, open the printed address in the host's built-in browser while the script runs. Stop the previous run before launching again. If iOS suspends the host, return to it and restart if necessary. The current build was tested with local browsers and simulated launchers. Physical iOS testing is pending.

No package install or internet connection is needed for planning. Python uses the system time-zone database or the host's existing pytz package. The optional Pythonista photo picker uses its built-in photos module. The local browser also offers a file chooser. Reference astronomy packages and desktop plotting tools stay outside the mobile ZIP.

## First launch and returning to the app

- The first launch opens **Sky** at Milano with Vespera Passenger in Alt/Az. **No target · night sky** shows the dome and opening. The initial time follows **Live** during the observing night or previews the **Midpoint** outside it. Tap the active **Sky** tab to reveal Setup, Night and the date arrows. The mobile defaults are in the ios section of config.json. The command-line defaults are independent.
- In **Targets**, **First visible** sorts by the start of each target’s first clear interval. The duration on the right is still its longest continuous interval. Choose **Best imaging** to rank by score.
- Tap **Full screen** in Sky for the entire app viewport. Tap **Exit** or press Escape to return. Your target, zoom, simulation and Fit FOV return point remain intact. The close button and system bars belong to the host. Clear the selection in the picker to see the untargeted sky again.
- **Wikipedia** is available below the standard sky map and in expanded target and chart details. It opens English Wikipedia for the selected object, or the first listed member of a mosaic. For obscure entries the app can open a Wikipedia search. Only opening a link requires internet access. External pages may be bright in red mode.
- The active tab, subviews, order, target type, layers, strategy and successful setup are saved with Night in astroscope-display.json. The search, hour and selected object return for the same setup and evening. Auto advances to the next observing night. A manually selected date remains in use until **Setup → Auto**. Full screen, unsaved edits, live playback and the exact zoom are temporary.
- **Upgrade from 1.3 or 1.4** in a new folder. Stop the previous script. Copy observatory.json next to config.json to keep measurements, exposure settings and the logbook. Leave astroscope-display.json in the old folder to start at Milano. Copy that second file only to restore the previous display choices, including the last site. Keep any custom site entries with the same IDs. To reset just the last view and colour, stop the app and move astroscope-display.json to a backup. Keep observatory.json, which contains the observing profiles and logbook.

## Fixes in 1.4.1

- The launcher loads the server, catalogs and settings from the folder containing the script, even when Pythonista has already run an older release. Check for **AstroScope 1.4.1** in the Pythonista title.
- To return from another saved setup, tap the active tab, open **Setup**, tap **Use Milano · Vespera Passenger**, then **View updated night**. This switches the site and telescope without erasing any opening or log. Choose **Auto** separately if you had set a date.
- Open a row in **Targets** to select it for the **Sky** and **Charts** tabs. Selecting a nested member of a mosaic works the same way. The row still opens if the optional Wikipedia script is unavailable.
- In **Sky** tap the printed target name or the ring. If two objects share a position, use the selector above the map to choose the exact catalogue entry.

## Changes in 1.3

- **Setup** saves Bortle and optional moonless SQM per observatory, filter and gain per telescope, and the SNR goal and source spectrum across setups. Leave gain blank for the device default. Change the frame length in **Plan → Imaging**. Tap **View updated night** after editing Setup.
- **Targets → Exposure and panels** explains the scheduled grid, required full coverage, time per panel and Moon influence. The schedule accounts for changing brightness during the actual block. For a feature within an extended target, set its optional surface brightness in **Plan → Logbook**.
- See the [exposure guide](../documentation/EXPOSURE.md) and [instrument references](../documentation/GAIN_FILTER_SOURCES.md) for the assumptions behind the estimates. Read noise versus gain and filter throughput are approximate.
- **Upgrading** from 1.2 uses a fresh folder. Stop the old script and copy observatory.json and astroscope-display.json if present to the new root. Old log entries are credited to Astro or broadband. Keep your old folder as a backup.

## Changes in 1.2

- **Night** next to Setup switches to red light. Tap **Colour** to switch back. The choice is saved in `astroscope-display.json` beside `observatory.json`. iOS controls and other apps may still be bright. Tap the active tab to get back to the header.
- **View updated night** uses the latest setup and retries a failed preview. The planner can resume a long calculation after a brief interruption. If both automatic and manual retries fail, stop the old script and launch `mobile_app/main.py` again.
- The six tabs and the Targets time scale stay above the scrolling page. A logbook save keeps the target you just selected in view.

## First use

1. **Setup** selects the site, telescope, mount and local evening. Auto uses the current observing night through dawn and then advances to the next night. The arrows move one evening at a time. Site time applies even when the phone is in another time zone. Open the Moon summary to check the selected optics.
2. **Balcony → Opening → Dimensions** is the recommended start for nearby straight walls and a ceiling. Mark the tripod feet and measure distances in centimetres from the imaging lens. Expand **Where to place the tape** for two diagrams. Enter true bearing clockwise from north. If the top of the rail is 12 cm below the lens, enter −12. Check lens movement separately for each mount.
3. For an irregular outline use **Measured**, adding upper and lower angles at each bearing. **Angles** provides quick draggable limits. Draw exclusions for posts or pipes, check rotation and choose **Apply & replan**. Only the preview changes before you apply. You can restore the previous opening. The initial limits are the original site estimates with a 0.5° inward buffer. Replace them with your own measurements.
4. Save the **Vespera Passenger Alt/Az**, **DWARF Mini Alt/Az** and **DWARF Mini EQ** openings separately. The camera height and viewpoint can differ. The EQ field turns relative to the balcony. The mini's automatic mosaic mode is enabled in EQ. Its wide finder is a calibration aid. Framing uses the telephoto sensor.
5. **Balcony → Photo fit** can combine overlapping wide images. For the Passenger, put a phone as close as possible to the imaging lens. Register at least three measured points, use stars with a UTC capture time, or import a matching plate solution. Check and correct the sky outline before saving. Automatic star matching is experimental. The screenshots are design references and supply no measurements.
6. Verify several start and end times with short telephoto exposures. **Balcony → Edge checks** records observed positions. For a clock reading in a repeated local hour, select UTC and enter the actual UTC time. Refine a measured mask with upper and lower centre crossings, preview the result, and apply only after review. Correct physical dimensions directly.

## Planning a session

| Screen | What to check |
| --- | --- |
| **Targets** | Search, filter by time, sort by first visibility, score, name or longest block, and expand a target. The minimum visible time uses the sum of all clear intervals. A single exposure block must fit in one interval. Set the minimum to zero to see short opportunities. |
| **Sky** | Tap an object or choose it from the list. Pinch or use **Fit FOV** to see the sensor rectangle and enclosing circle. **Sweep** shows the planned mosaic envelope when available. Tap **Restore** to return to the previous view at the current time. **Default** follows the selected object at 97°. **All sky** centres on the zenith. Drag, play the night, or select **Live** for the current time. **Best block** centres the recommended individual exposure. **Longest** uses the longest clear interval when no exposure is proposed. This is a local sky simulation without telescope telemetry. |
| **Charts** | Choose altitude over time, altitude by azimuth or both. Compare targets or select a single one. Bright segments indicate usable field windows. Violet dots trace the raw edges at the target azimuth. Amber marks the Moon. The mosaic grid uses shared intervals. |
| **Plan → Tonight** | Compare the scheduling strategies. Best imaging window uses continuous time, completion, altitude, Moon, framing and priority. A booking uses complete frames with a setup allowance. The Sky button on a booking opens at its midpoint. |
| **Plan → Imaging** | Adjust the frame duration, overhead and relative weights. Start with the settings you use on the instrument. Exposure estimates and mosaic dimensions depend on assumptions and firmware. |
| **Plan → Logbook** | Add only accepted minutes. History includes all dates. The selected evening receives credit through that evening, with no credit for later sessions. Enter zero minutes to update only the priority. |
| **Report** | Copy the current night into Notes. A matching desktop multi-night run uses the same planning engine. |

Verify a change by selecting Milano and the Passenger, then switching to the mini in EQ. Check the sensor, mount and field in the summary, the sky frame, the imaging settings and the report. On the evening of 28 March 2026 in Italy, hourly choices skip 02:00. On 24 October 2026 they show 02:00 CEST and 02:00 CET separately.

## Data and limits

- The first save creates `observatory.json` in the project root. Profile, frame duration, weights, log and checks are separate for each site ID, telescope ID and mount. Keep a backup. Stop the old run and copy this file into a fresh release to transfer measurements. Personal images are never saved in this file. For a desktop plan, copy the same file to the desktop project root. There is no automatic cloud sync.
- The initial site and telescope come from [config.json](../config.json) and [scope_data.json](../scope_data.json). To keep two balconies at one address, duplicate the site in the locations dictionary under a new ID with a distinct name and `default` set to false. Restart the script after editing a configuration file. Preserve existing IDs to retain their history.
- The planner samples each minute and checks sensitive clear intervals more frequently. Very short gaps can escape detection. Check the first and last exposures and allow extra clearance. The model cannot check physical collisions, tracking failures, weather or the exact firmware path of a mosaic.
- The default catalog has 280 entries before nightly cuts. The area threshold in [config.json](../config.json) is 225 square arcminutes. Lowering it can slow down planning. Confirm framing for IC 1318, NGC 2184 and NGC 7000 because catalog centres differ.

Read the [balcony measurement guide](../documentation/BALCONY.md), [photo instructions](../documentation/PHOTO.md), [optics table and sources](../documentation/INSTRUMENTS.md) and [imaging guide](../documentation/IMAGING.md) for details.
