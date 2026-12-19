# Make a plan for tonight

Use **Plan** to decide what to photograph and when to change targets. The app builds a timetable for one session. Your telescope's controller manages tracking, focus and capture.

## Before dusk

1. Open **Setup**. Choose the location, balcony, tripod position, scope, mount and local evening. Use **Auto** for the current observing night. Check the site brightness, filter and gain, then tap **View updated night**.
2. Check the opening for this setup in **Balcony**. A different tripod height or EQ wedge can change which part of the sky the camera sees. Follow the [measurement guide](BALCONY.md) if the edges have moved.
3. In **Plan → Imaging** enter the duration of a single light frame and the **Setup (seconds)** you need for each change of target. The schedule also reserves this allowance at the start. Tap **Save and recalculate**.
4. In **Targets**, expand a candidate. Check the uninterrupted windows, expected exposure and [panel count](user-guides/MOSAIC_FEATURES_SUMMARY.md). Preview the frame in **Sky → Fit FOV** and check its path in **Charts**.
5. In **Plan → Tonight** compare strategies. Select **Best imaging window** to consider a partial session when **Allow multi-night integration** is enabled. Choose one schedule and check the local times. Use **Report → Copy report** to keep a text copy with the alternatives.

## A worked example

From the repository root, try the Beehive Cluster in Milano.

```sh
python3 astronightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17 --object M44 --frame 10 --overhead 120
```

With the supplied settings, M44 clears the opening around 21:32 CET and leaves around 02:42 the next day. The clear-window average gives **450 frames × 10 seconds = 75 minutes**. The best individual block near the end lasts about 54 minutes. The [exposure model](EXPOSURE.md) evaluates each booking using the sky conditions predicted for that interval. A full schedule with competing objects can assign a different block.

Remove `--object M44` to see the rest of the night. Use `astromultinightplanner.py` for longer projects. The text report shows all seven [strategies](IMAGING.md). On desktop, `--schedule` selects which one to [plot](../plots/README.md).

## After capture

- Tap **Log time** or open **Plan → Logbook**. Select the same target or exact mosaic, check **Local evening** and enter the accepted light-frame minutes. Exclude rejected frames and changes of target.
- For a mosaic, enter the combined time across equally exposed panels. For 10 minutes per panel on four panels, enter **40**.
- Set priority from 1 to 5. Leave **Feature brightness** blank for catalogue estimates. Tap **Save and replan**. To correct a mistake, tap **Remove entry**, confirm and add the corrected minutes.
- The next plan credits accepted time for the matching location, tripod position, telescope, mount and filter through the selected evening. Back up `observatory.json` before updating or moving the app. A local copy on another device holds its own history.

For screenshots see the [app manual](guide/AstroScope_Guide.pdf).
