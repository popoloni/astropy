# AstroScope on iPhone and iPad

Use the [illustrated manual](../guide/AstroScope_Guide.pdf) for screenshots and the [mobile instructions](../../mobile_app/README.md) for the launch options in this checkout.

## Start in Pythonista

1. Extract the [AstroScope 1.4.2 iOS ZIP](https://popoloni.github.io/astropy/downloads/AstroScope-Balcony-1.4.2-iOS.zip) into a writable folder in Pythonista. Wait for downloaded files and folders to be available locally.
2. Open [mobile_app/main.py](../../mobile_app/main.py) and tap **Run**. Leave the script running while you plan. The app uses Pythonista’s built-in browser view and serves the sky map from your device.
3. On a fresh launch, look for **Sky** with Milano, Vespera Passenger and no selected target. Tap the active tab to return to the header. Open **Setup → Observatories** to add a location, balcony or tripod position. Choose **Use this position**, check the equipment and tap **View updated night**.
4. Choose **Targets**, search for an object, expand its row and select **Sky** or **Charts**. For overlapping markers use the picker above the map. **Full screen** expands the map within the available window. Tap **Exit** to restore the previous view.

For Juno 5, open the extracted root folder as a project and use the same entry point. The interactive planner runs with the host's built-in Python. The [desktop shortcuts](WRAPPERS_GUIDE.md) are separate.

## Keep your observations

Stop the old script before upgrading. Keep the old folder until the new copy works.

| File in the project root | What to keep |
| --- | --- |
| `observatory.json` | Locations added in the app, balconies, tripod positions, measurements, exposure preferences, priorities and integration history |
| `astroscope-display.json` | Last successful site, position, scope, tab, display choices and night mode |
| `config.json`, `scope_data.json` | Bring over your custom entries using their original IDs. Check for new settings in the updated files. |

See [backup and migration](../CLEANUP_README.md) to move just one location with **Export** and **Import as new**. To keep the logbook but start with the initial display settings, copy only `observatory.json` into a fresh unmodified project, along with any custom entries it needs.

## If something goes wrong

- **Missing modules or blank page.** Verify that the project root contains `analysis`, `astronomy`, `catalogs`, `config`, `models`, `utilities` and `mobile_app`. Run the launcher from the new folder. An address printed during an earlier run expires when that script stops.
- **Unexpected date.** In **Setup** choose **Auto** to follow the current observing night at the selected site.
- **Wikipedia will not open.** Hold the link to copy it and paste it into Safari. Only external pages need an internet connection.
- **No targets shown.** Clear the search and restore **All targets** and **Whole night**. Check [the visibility filters](../ADVANCED_FILTERING_GUIDE.md) before changing any measured limits.
