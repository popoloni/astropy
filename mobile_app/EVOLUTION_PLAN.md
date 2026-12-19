# Upgrading AstroScope on iOS

The current launcher is [mobile_app/main.py](main.py). If an older shortcut still opens a Kivy dashboard, change its target to this file in the new project. Start with the [quick start](README.md) or the [illustrated manual (PDF)](../documentation/guide/AstroScope_Guide.pdf).

## What changed for returning observers

| Release | What to try |
| --- | --- |
| 1.2 | Tap the active tab to find **Night** and **Colour**. Scroll through a long target list and check the fixed tabs and time scale. **View updated night** can retry an interrupted calculation. |
| 1.3 | In **Setup** enter Bortle or moonless SQM for each site and filter and gain for each camera. Open **Exposure and panels** for Moon effects, coverage and integration estimates. Older log entries without a filter count toward Astro or broadband. |
| 1.4 | A fresh start opens the Milano sky with Vespera Passenger and no selected target. **First visible** is the initial target order. Try **Full screen**, **Exit** and **Wikipedia**. The app remembers your last working setup and display choices. |
| 1.4.1 | The launcher reloads the project when a host reuses Python. Opening a row or a mosaic member selects it for Sky and Charts. **Use Milano · Vespera Passenger** returns from another saved setup. |
| 1.4.2 | **Setup → Observatories** lets you add locations, balconies and positions. Choose **Use this position**, select the equipment and check **Balcony → Opening**. Export one location to keep all its positions and their observing history. |

## Keep your measurements

1. Stop the old script. Keep the entire old folder as a backup and extract the new build separately.
2. Copy `observatory.json` beside the new `config.json` to keep locations, positions, openings, observations, camera choices and logbook entries. The original 1.4.1 setup is under **Main balcony → Main position**. Restore any locations added by hand to `config.json` using their original IDs.
3. To resume your previous tab, site, position, telescope and colour, also copy `astroscope-display.json`. Leave it behind for a fresh view at Milano.
4. Run [main.py](main.py) in the new folder. Check **Setup** for a fixed evening date. Use **Auto** if you want the current observing night.

If your only settings file is `astroscope_settings.json`, see [moving from the prototype](KIVY_README.md). The [setup guide](../documentation/mobile-app/SETUP_GUIDE.md) covers both iOS hosts.

## Check the upgrade

Select an object, switch between Sky and Charts and return to Targets. Select a member inside a mosaic and repeat. Reopen the planner and verify the last setup. Before relying on an old opening, compare the predicted edge times with short exposures from the current tripod position.

For a new release, follow the [desktop and device checks](../documentation/guide/README.md). These include a rehearsal of an upgrade in a reused interpreter. Keep on-device checks for location access, the photo picker, host title bar, screen rotation and browser handoff.
