# One evening in Milano

Use this walk-through to try AstroScope with a **Vespera Passenger** and compare the result with a **Dwarf Mini**. The fixed date lets you reproduce the example in daylight. Before observing, switch back to **Auto** and use measurements from your own balcony.

[Install the app](mobile-app/SETUP_GUIDE.md) · [Illustrated manual (PDF)](guide/AstroScope_Guide.pdf) · [All controls](../mobile_app/README.md)

## 1. Recreate the night

Run `mobile_app/main.py`. Tap the active tab to return to the header and open **Setup**. On a fresh copy, use these settings.

| Setting | Value |
| --- | --- |
| Observing site | Milano |
| Balcony and tripod position | Main balcony · Main position. Check in **Setup → Observatories**. |
| Telescope and mount | Vespera Passenger · Alt/Az |
| Evening date | 17 December 2026 |
| Twilight and minimum visibility | Civil · 1 hour |
| Multi-night integration and hide duplicate mosaic members | Both on |
| Site and camera | Bortle 9, no SQM override, Broadband, default gain |

Tap **View updated night**. The supplied site shows **17:14 CET to 07:24 CET** the next morning, with about **55%** of the Moon illuminated. The endpoints under the map are twilight times. Read the selected time on the map itself. Drag the slider to explore that night. **Live** returns to the actual clock.

The example uses the supplied angular limits and a 0.5° margin. Your own profile, camera settings or catalogue can change the results. Keep your measurements if you already have a calibrated setup.

## 2. Compare a single target with a mosaic

1. Open **Targets**. Set **All targets**, **First visible** and **Whole night**. With the example settings the Passenger gives 57 rows. Some rows group several objects into one mosaic.
2. Search for **M33**. Open the row and inspect its visibility intervals. The duration on the right is the longest clear stretch. Tap **Sky** and then **Fit FOV** to inspect the actual image rectangle. **Restore** returns to the previous view.
3. Return to **Targets** and search for **NGC 1435**. Open its group with **M45**. **Wikipedia** on the group uses its first member, the Pleiades. Expand the individual member for its own link and times.
4. Open **Exposure and panels**. Check the planned coverage and shared interval. The whole mosaic needs room to clear the walls and the ceiling. Compare the proposed sweep with the framing in the telescope controller.

In **Charts → Both**, compare the object's altitude through the night with its path across the opening. The target can be above the horizon for hours after the camera field runs into a wall.

## 3. Turn visibility into a plan

- In **Plan → Imaging** enter the duration of a single frame and the time needed to set up or switch targets. Choose **Save and recalculate**.
- In **Plan → Tonight** compare strategies. The best time for M33 alone can conflict with another object. Use **Sky** on a booking to inspect its midpoint, then **Report → Copy report** to keep a copy.
- After observing, choose **Log time** or **Plan → Logbook**. Record accepted exposure for the actual target and filter. Omit setup time and rejected frames. Skip this step during a rehearsal.

## 4. Try the other telescope

Keep the site and date. Choose **Dwarf Mini → Alt/Az** in **Setup**, leave the Astro filter and default gain selected and tap **View updated night**. Check the **2.135° × 1.201°** telephoto field in **Sky**. With the supplied opening and the search cleared, the example gives **83 rows**. Automatic mosaics are disabled in this mode.

Switch the Mini to **EQ** and repeat. Recheck **Balcony** because the mount can move the lens. Compare M45 and NGC 1435 again. A group can now use a mosaic if the coverage and timing fit. [Compare the camera profiles](SMART_SCOPE_SOLUTION.md).

Finish with **Setup → Auto → View updated night**. The app remembers the last working setup and active tab. To return to the Passenger, choose **Use Milano · Vespera Passenger** before applying the change.
