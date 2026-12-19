# Find your way around AstroScope

Run [main.py](main.py) with the full project available. Tap the active tab to return to the header. **Setup → Observatories** manages locations, balconies and tripod positions. **Setup** also selects the equipment. **Night** turns the planner red and the date arrows move one evening at a time.

[Installation](../documentation/mobile-app/SETUP_GUIDE.md) · [One evening in Milano](../documentation/MOBILE_APP_SOLUTION.md) · [App manual (PDF)](../documentation/guide/AstroScope_Guide.pdf)

## Where to go

| I want to… | Open | What to look for |
| --- | --- | --- |
| Find an object I can start soon | **Targets** | Choose **First visible** and filter by hour. Open a row to see each clear interval. The longest interval is shown beside the name. |
| Check the frame or identify a star field | **Sky** | Choose a target or tap a name or ring. **Fit FOV** shows the sensor. **Restore** returns to the previous view. Clear the selector for a sky overview. |
| Understand why the view closes | **Charts** | Choose **Both**. Compare the time plot with the altitude and azimuth path. A ceiling or side wall can end a clear interval. |
| Decide what to photograph and when | **Plan** | Compare bookings in **Tonight**, set frame and setup times in **Imaging**, and record progress in **Logbook**. |
| Measure the available sky | **Balcony** | Set the opening from dimensions or measured angles, trace a photo, then compare predictions with actual edge crossings. |
| Take a list into the field | **Report** | Use **Copy report** and paste the text into your notes before leaving the planner. |

## What carries over

A target opened in **Targets** becomes the selection in **Sky** and **Charts**. For a mosaic, open a member to inspect its individual visibility and Wikipedia link. The grouped view uses the shared opportunity and links to the first member.

After changing position, site or equipment, use **View updated night**. Check the header and the opening for that combination. Saved profiles, logs and frame settings depend on the selected tripod position at that site, telescope and mount. Filter and gain follow the telescope. Site brightness follows the observatory. A camera's planned integration can change with the filter, Moon and time of night.

The last working setup and tab return on relaunch. A selected object, hour and search resume for the same setup and evening. Full screen, unsaved edits, exact zoom and playback are temporary. See [upgrade and recovery](EVOLUTION_PLAN.md) to move your measurements or reset the display.

## Where the app stops

**Live** shows the calculated sky for the observing site. AstroScope has no live camera feed and sends no commands to the telescope. Confirm alignment, mechanical clearance, final framing and exposure in the controller. **Full screen** fills the available planner view. The host app controls its own bars and panels.

For older versions, see [the Kivy prototype](KIVY_README.md). For desktop reports use the [command-line shortcuts](../wrappers/README.md). Developers can [trace a request through the local planner](../documentation/MOBILE_APP_TECHNICAL_DOCS.md).
