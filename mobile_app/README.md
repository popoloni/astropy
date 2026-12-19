# AstroScope 1.4.1 for iPhone and iPad

Plan a night around the opening your camera can actually see. AstroScope runs locally in **Pythonista 3.4** or **Juno 5**. You can plan offline. Use the telescope's own controller for alignment, pointing and capture.

[Illustrated app manual (PDF)](../documentation/guide/AstroScope_Guide.pdf) · [Measure your balcony](../documentation/BALCONY.md) · [Check your camera](../documentation/INSTRUMENTS.md) · [Plan exposures](../documentation/EXPOSURE.md)

## Start here

Extract the ZIP into a writable folder and let all cloud files finish downloading. Keep the **entire project**, including `config.json`, `scope_data.json`, the catalogues and the Python folders. You can use the full repository or the smaller iOS package. Neither requires installing packages on the device.

| Host | Open the planner | End the session |
| --- | --- | --- |
| Pythonista 3.4 | Copy the project into Pythonista's files. Run [mobile_app/main.py](main.py). The planner opens inside Pythonista. | Close the planner with the host's close button. |
| Juno 5 | Open the folder containing `config.json` as a project. Set `mobile_app/main.py` as the script target, run it and open the Browser tab in **Output**. | Stop the script in Juno. |

Leave the script running. If the page does not appear, use the **complete address** printed in the console in the host's browser. The address changes on every launch. Opening `planner.html` on its own skips the calculations.

## Plan your first session

1. **Check the night.** A fresh install opens **Sky** at Milano with Vespera Passenger in Alt/Az and no object selected. Tap the active tab to return to the header. **Night** switches to red light and **Colour** switches back. System controls and external pages can still be bright.
2. **Choose the equipment.** Open **Setup**, select the observing site, telescope and mount. **Auto** keeps the evening date through the following dawn. A fixed date refers to the evening when the session starts. Set twilight and minimum visible hours. Times follow the observing site's time zone.
3. **Set the observing conditions.** Choose Bortle class or enter a moonless zenith SQM measurement. Select the actual filter and leave gain empty for the device default. Tap **View updated night**. Expand the Moon summary to check the field and equipment.
4. **Calibrate the opening.** In **Balcony → Opening** start with **Dimensions** for straight walls or **Measured** for irregular edges. **Angles** gives a quick estimate. Measure from the imaging lens, check the camera orientation, draw obstructions and tap **Apply & replan**. Repeat for each telescope and mount. The initial limits and 0.5° inward buffer are estimates.
5. **Choose a target.** In **Targets**, **First visible** orders objects by the start of their first clear interval. The duration on the right is the longest uninterrupted block. Open a row or a mosaic member to select it in **Sky** and **Charts**. Expand **Exposure and panels** to see whether a crop or several panels are needed.
6. **Book time.** In **Plan → Imaging** enter the duration of one light frame and allow time for each setup. Tap **Save and recalculate**. In **Plan → Tonight**, compare strategies and use **Sky** on a booking to inspect its midpoint. **Report → Copy report** gives you a text copy for the field.
7. **Record the result.** Use **Log time** or **Plan → Logbook**. Enter only the accepted minutes for the chosen setup and filter. For an evenly exposed mosaic enter the combined time across panels. History includes later nights, but only entries through the selected evening count towards its plan.

## Explore the sky

| To do this | Use |
| --- | --- |
| Identify a target | Tap a name or ring, or choose from the selector when markers overlap. Choose **No target · night sky** to clear the selection. |
| Check framing | **Fit FOV** shows the sensor rectangle and enclosing circle. **Sweep** shows the mosaic envelope when available. Tap **Restore** to recover the previous view. |
| Reorient the map | **Default** follows the selected object at 97°. **All sky** centres the view on the zenith. Drag to pan and pinch to zoom. |
| Enlarge the view | **Full screen** fills the available planner area. **Exit** returns to the controls. The Juno sidebar and host bars remain under the host's control. |
| Check the time | Read the clock **inside the map**. The labels beneath the slider mark the start and end of the night. **Live** follows the current time. Drag the slider or use **Play** to simulate the night. |
| Choose an interval | **Best block** centres the object's suggested exposure. **Longest** uses the longest clear interval when no exposure is proposed. Compare with **Plan** for the schedule across targets. |
| Understand an obstruction | In **Charts** choose **Both** to compare altitude over time and the sky path. Bright segments indicate usable intervals. In **Balcony → Edge checks**, compare a predicted crossing with an actual image. |
| Read about the object | Tap **Wikipedia** below the standard map or in target details. A mosaic uses its first member. Some entries open a search. If the browser fails to open, hold the link, copy it and paste it into Safari. This requires internet access. |

**Live** uses a calculated sky. It receives no telescope telemetry. Outside the selected night, the initial overview can show **Midpoint**. A clear field describes the view through the lens. Verify mechanical clearance, tracking and the actual mosaic sweep separately.

## Save, restore and upgrade

Stop the old script and keep its folder as a backup. Extract the new release separately. Copy the files you want to keep **beside** [config.json](../config.json) in the new project root.

| File | What travels with it |
| --- | --- |
| `observatory.json` | Balcony openings, edge checks, exposure preferences, imaging settings and the logbook. Keep your site and telescope IDs unchanged. |
| `astroscope-display.json` | Last working setup and date choice, active tab, sort, filters, map layers, strategy and night colour. Search, target and hour resume for the same setup and evening. |

For a fresh view at Milano, copy only `observatory.json`. To switch back from a saved setup, tap **Setup → Use Milano · Vespera Passenger → View updated night**. The shortcut appears when the site or telescope differs from the defaults. Choose **Auto** separately if you had selected a fixed date.

For two balconies at the same address, duplicate the site under a new ID and a distinct name in `config.json`, set the new entry's `default` to `false` and restart. Reapply custom site entries when upgrading. The app reads [scope_data.json](../scope_data.json) in the project root. Separate copies of the project have separate histories.

## When something looks wrong

- **No matches.** Clear search, choose **All targets** and **Whole night**, then check **Setup → Min. visible (h)**. Set it to zero to inspect short opportunities. The threshold sums clear intervals, while a booking needs one uninterrupted interval.
- **No mosaics.** Check the selected mount. The Dwarf Mini and Dwarf 3 require EQ for automatic mosaics. Even in EQ, the group must fit and share a clear interval.
- **Page failed to load.** Tap **Try again**. If the host stopped or was suspended, return to it and rerun `mobile_app/main.py`. Close any old browser tabs.
- **Save uncertain.** Check the logbook or saved profile before repeating the action. Make sure the project folder is writable. If you have the planner open twice, reload the older view before editing.

For more detail see [photo calibration](../documentation/PHOTO.md), [scheduling and the logbook](../documentation/IMAGING.md), [filter and gain assumptions](../documentation/GAIN_FILTER_SOURCES.md) and [moonlight](../documentation/MOON_SKY.md).
