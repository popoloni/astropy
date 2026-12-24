# AstroScope 1.5.0 beta 1 · RC5 for iPhone and iPad

**[RC5 beta ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.5.0-beta.1-RC5-iOS-docs2.zip)** · [Beta shortcut](https://popoloni.github.io/astropy/#beta) · [Night transfers](../documentation/night-plans/README.md) · [Stable setup reference](../documentation/guide/AstroScope_Guide.pdf)

| Telescope | English · PDF | Italiano · PDF |
|---|---|---|
| DWARFLAB · DWARF Mini | [Mini field guide](../documentation/guide/DWARF_Mini_EN.pdf) | [Manuale Mini](../documentation/guide/DWARF_Mini_IT.pdf) |
| Vaonis · Vespera Passengers | [Passengers field guide](../documentation/guide/Vespera_Passengers_EN.pdf) | [Manuale Passengers](../documentation/guide/Vespera_Passengers_IT.pdf) |

Plan offline in Pythonista 3.4 or Juno 5. Under **Plan → Tonight** the two telescopes have different transfer paths.

- **Mini Sync RC4** reads the DWARF Mini queue and schedules up to six Alt/Az fields over local Wi-Fi. Review times, site and hardware before confirming. The Mini can move automatically. Keep DWARFLAB available.
- **Passenger V2.6** creates Singularity drafts: generic, linked to one Vespera Passengers, or linked with new multi-night captures. The owner confirmed all three imports on iPhone. Only the optional profile transfer needs an internet connection and a Singularity login. It uses a non-public Vaonis service that may change. The planner does not store passwords or account tokens on disk. A draft **does not start the telescope**. Use Singularity to verify and activate it outdoors. Cloud cleanup is optional, not part of installation.
- Both profiles apply minimum continuous integration and a nightly target limit before scheduling. Auto uses at least 90 minutes at Bortle 8–9 or 60 minutes under darker skies. A measured moonless SQM takes precedence.

Close any running session before updating. For a manual install, extract the ZIP in a separate writable folder. Keep your previous folder and its local files until you have checked your saved settings and any pending transfer. If a Mini transfer is uncertain, verify it in the installation that created the receipt before changing folders.

Plan a night around the opening your camera can actually see. AstroScope runs locally in **Pythonista 3.4** or **Juno 5**. You can plan offline. Use the telescope's own controller for alignment, pointing and capture.

**[Previous stable iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip)** · [AstroScope website](https://popoloni.github.io/astropy/) · [Illustrated app manual (PDF)](https://popoloni.github.io/astropy/downloads/AstroScope_Guide_1_5_0_beta1.pdf) · [Measure your balcony](../documentation/BALCONY.md) · [Check your camera](../documentation/INSTRUMENTS.md) · [Plan exposures](../documentation/EXPOSURE.md)

## Start here

Extract the ZIP into a writable folder and let all cloud files finish downloading. Keep the **entire project**, including `config.json`, `scope_data.json`, the catalogues and the Python folders. You can use the full repository or the smaller iOS package. Neither requires installing packages on the device.

| Host | Open the planner | End the session |
| --- | --- | --- |
| Pythonista 3.4 | Copy the project into Pythonista's files. Run [mobile_app/main.py](main.py). The planner opens inside Pythonista. | Close the planner with the host's close button. |
| Juno 5 | Open the folder containing `config.json` as a project. Set `mobile_app/main.py` as the script target, run it and open the Browser tab in **Output**. | Stop the script in Juno. |

Leave the script running. If the page does not appear, use the **complete address** printed in the console in the host's browser. The address changes on every launch. Opening `planner.html` on its own skips the calculations.

## Set up your observing spot

Open **Setup → Observatories**. Select an existing location or use **Add** in the appropriate section. The [manual](https://popoloni.github.io/astropy/downloads/AstroScope_Guide_1_5_0_beta1.pdf) illustrates these steps on pages 56–61.

1. **Location** is the address. On site, tap **Use current location** and allow access, or enter latitude and longitude in decimal degrees. Use negative values for south or west. Check the elevation in metres, the Bortle class and the suggested time zone, then tap **Save location**. A new location starts with a full sky.
2. **Balcony** is the opening. Rename **Main balcony** with **Edit** or **Add** a second balcony at the same address. Both share the location's time zone and sky brightness. Use a new location for a different address.
3. **Tripod position** is a repeatable mark on that balcony. Keep **Main position** for your usual spot. To try a new spot, **Add** a position or **Duplicate** one to start with its openings and imaging settings. Log entries and edge checks stay with the original.
4. Choose **Use this position**, select the telescope and mount in **Setup**, then tap **View updated night**. Measure each camera's view in **Balcony → Opening**. Tap **Apply & replan** to save. You can switch between saved balconies and positions directly in **Setup**.

**Check the suggested time zone.** The offline map is approximate, especially near borders and coasts. Enter the local IANA name, such as `Europe/Rome`, for correct seasonal clock changes. The device's zone can differ from a remote site's. If permission is denied or GPS is unavailable, type the coordinates. The release checks simulate location readings. Check the actual accuracy on your device.

## Plan your first session

1. **Check the night.** A fresh install opens **Sky** at Milano with Vespera Passenger in Alt/Az and no object selected. Tap the active tab to return to the header. **Night** switches to red light and **Colour** switches back. System controls and external pages can still be bright.
2. **Choose the equipment.** Open **Setup**, select the site, balcony and tripod position where available, then choose the telescope and mount. **Auto** keeps the evening date through the following dawn. A fixed date refers to the evening when the session starts. Set twilight and minimum visible hours. Times follow the observing site's time zone.
3. **Set the observing conditions.** Choose Bortle class or enter a moonless zenith SQM measurement. Select the actual filter and leave gain empty for the device default. Tap **View updated night**. Expand the Moon summary to check the field and equipment.
4. **Calibrate the opening.** In **Balcony → Opening** start with **Dimensions** for straight walls or **Measured** for irregular edges. **Angles** gives a quick estimate. Measure from the imaging lens, check the camera orientation, draw obstructions and tap **Apply & replan**. Repeat for each position, telescope and mount. The initial limits and 0.5° inward buffer are estimates.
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
| `observatory.json` | Locations, balconies, tripod positions, openings, edge checks, exposure preferences, imaging settings and the logbook. Keep your site and telescope IDs unchanged. |
| `astroscope-display.json` | Last working setup and date choice, active tab, sort, filters, map layers, strategy and night colour. Search, target and hour resume for the same setup and evening. |

For a fresh view at Milano, copy only `observatory.json`. To switch back from a saved setup, tap **Setup → Use Milano · Vespera Passenger → View updated night**. The shortcut appears when the site or telescope differs from the defaults. Choose **Auto** separately if you had selected a fixed date.

**Upgrading from 1.4.1.** Existing openings and history belong to **Main balcony → Main position**. Renaming them keeps those records. If you added sites by hand in `config.json` or instruments in [scope_data.json](../scope_data.json), bring those entries across with the same IDs. Locations added in **Observatories** travel in `observatory.json`. Replacing that file replaces all local history.

**Transfer one location.** In **Setup → Observatories**, select the location and tap **Export → Save JSON**. If the host blocks downloads, use **Copy JSON** and save the complete text privately. This export includes precise coordinates, balconies, positions, openings and history. On the other installation choose **Import**, pick the file or paste the text and tap **Import as new**. A matching name gets a number. Existing locations stay unchanged. Check the filter and gain on the receiving device. Camera preferences and display choices stay local.

**Before deleting**, export the location. Confirming **Delete** removes the selected item, its contents and their records. **Milano, Lozio and Cavriglia** and configured defaults cannot be deleted, even after renaming. Each location must retain a balcony and each balcony a tripod position.

## When something looks wrong

- **No matches.** Clear search, choose **All targets** and **Whole night**, then check **Setup → Min. visible (h)**. Set it to zero to inspect short opportunities. The threshold sums clear intervals, while a booking needs one uninterrupted interval.
- **No mosaics.** Check the selected mount. The Dwarf Mini and Dwarf 3 require EQ for automatic mosaics. Even in EQ, the group must fit and share a clear interval.
- **Page failed to load.** Tap **Try again**. If the host stopped or was suspended, return to it and rerun `mobile_app/main.py`. Close any old browser tabs.
- **Save uncertain.** Check the logbook or saved profile before repeating the action. Make sure the project folder is writable. If you have the planner open twice, reload the older view before editing.

Time-zone suggestions use the bundled [tz-lookup 11.8.0](https://github.com/photostructure/tz-lookup) under [CC0](tz-LICENSE.txt), with map data based on [timezone-boundary-builder](https://github.com/evansiroky/timezone-boundary-builder) and [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

For more detail see [photo calibration](../documentation/PHOTO.md), [scheduling and the logbook](../documentation/IMAGING.md), [filter and gain assumptions](../documentation/GAIN_FILTER_SOURCES.md) and [moonlight](../documentation/MOON_SKY.md).
