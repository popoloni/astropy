# Set up AstroScope on iOS

The working folder is the one containing [config.json](../../config.json), [scope_data.json](../../scope_data.json), `catalogs/` and `mobile_app/`. The launcher is one level down in `mobile_app/`. Keep the rest of the folder intact.

[Illustrated manual (PDF)](../guide/AstroScope_Guide.pdf) · [App controls](../../mobile_app/README.md)

## Get the files

1. Download the [AstroScope 1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) from the [AstroScope website](https://popoloni.github.io/astropy/). For the desktop scripts and tests, download the [full source](https://github.com/popoloni/astropy/archive/refs/heads/main.zip).
2. In Files, extract the archive to a new folder. If it is on a cloud drive, make sure all its contents are available on the device. The folder must allow the app to create files.
3. Use the steps below for your Python host. The packages in the repository's desktop requirements are unnecessary on iOS.

### Pythonista 3.4

Copy the whole extracted folder into Pythonista's files. Open **mobile_app → main.py** and tap Run. Look for **AstroScope 1.4.2** at the top. Closing that view ends the session. If a shortcut opens an older folder, point it to the new launcher.

### Juno 5

Open the extracted folder as a project. Set **mobile_app → main.py** as the script target, run it and select the Browser tab in **Output**. The planner uses the available browser area. **Sky → Full screen** expands the map within that area. Juno controls the rest of its workspace.

Keep the script running. If you open the planner in another browser on the same device, use the complete console address from the current run. Returning to the host may be necessary if iOS suspends it. An old bookmark will point to a stopped session.

## Confirm the first launch

On a fresh installation, expect **Sky**, **No target · night sky**, **Milano** and **Vespera Passenger** in Alt/Az. Tap the highlighted tab to show the header, then expand the Moon summary to check the IMX585 camera and 2.4° × 1.8° imaging field.

1. In **Setup** choose an evening or tap **Auto**. Select the twilight level, minimum visible hours and actual equipment. Save edits to the site's brightness, camera filter or gain with **View updated night**.
2. In **Targets** open an object and switch to **Sky**. Verify the same name appears in the selector. Try **Fit FOV → Restore**. In **Charts** choose **Both**.
3. Check **Balcony → Opening** before relying on any proposed times. The initial site limits are examples. [Measure the opening](../BALCONY.md) separately for each instrument position.
4. Stop the script and rerun it. The last working setup and tab should return. A new evening clears the old target search and time filter.

## Add your own location

Open **Setup → Observatories**. For a new address, choose **Location → Add**. Tap **Use current location** on site or enter latitude and longitude in decimal degrees. South and west are negative. Check the elevation in metres and the Bortle class. Review the suggested time zone, especially near a border or coast. A name such as `Europe/Rome` covers both standard and summer time. Tap **Save location**.

The first balcony and position are ready to rename with **Edit**. If the address already exists, use **Balcony → Add** for another opening or **Tripod position → Add** for another mark on the same balcony. Select **Use this position**, choose the telescope and mount, then tap **View updated night**. A new location starts with a full sky. [Measure the actual opening](../BALCONY.md) and tap **Apply & replan**.

## Move or reset an existing installation

Back up the old folder before changing anything. Stop the script in both installations. Copy only the data you need to the new folder beside `config.json`.

| Goal | Action |
| --- | --- |
| Keep all saved locations, positions, openings, exposure settings and history | Copy `observatory.json`. Records from 1.4.1 appear under **Main balcony → Main position**. |
| Transfer just one location | Select **Setup → Observatories → Export**. On the other installation select **Import → Import as new**. Keep the export private. See [backup details](../CLEANUP_README.md). |
| Resume the previous setup and display | Also copy `astroscope-display.json`. |
| Keep personal data and start with the default view | Leave `astroscope-display.json` in the old folder. To reset in place, move just that file to a backup. |
| Return to the standard equipment within the app | Open **Setup**, choose **Use Milano · Vespera Passenger** if shown, then **View updated night**. **Auto** resets a fixed evening date. |
| Keep a location previously added by hand to `config.json` | Merge its entry into the new `config.json` under the same ID. Preserve any custom equipment IDs in the root `scope_data.json` as well. Restart after editing. |
| Move from the Kivy prototype | Recreate the setup in the current app. The older `astroscope_settings.json` has a different format. |

The two data files can be absent until the first relevant save. The phone and desktop projects do not merge changes. Keep an authoritative copy if you edit on more than one device.

## Troubleshooting

- **Module or catalogue missing.** Re-extract the full project. Copying just `main.py` or the `mobile_app` folder leaves the shared engine behind.
- **Stale or empty browser tab.** Stop the previous run. Launch the script once and use the fresh address. Opening the HTML file directly cannot load the nightly plan.
- **Wikipedia will not open.** Hold the link, copy it and paste it into Safari. The planner itself works offline.
- **Wrong clock or date.** Read the clock on the map in the selected site's time zone. Tap **Live** for now. Midnight belongs to the session that began the preceding evening. The slider endpoints show twilight.
- **No GPS reading.** Use manual coordinates when a host blocks location access. Check the time zone and elevation before saving.
- **Wrong history.** Check the site, balcony, position, telescope, mount, selected filter and evening. Look in **Plan → Logbook** before entering the same minutes again.
