# Read the night charts

## On iPhone or iPad

Open **Charts**. Tap a track or use the picker to select an object. Choose **Both** to compare the two views.

- **Altitude / time** shows when to start and stop. A single target's bright segments clear the opening. The dotted lines trace its upper and lower limits. Long dashes show the Moon. Check the strip at the base for predicted interference.
- **Sky paths** shows where to look. Follow the track from its entry dot across the opening. Azimuth runs clockwise from true north and altitude measures height above the horizon.
- Choose **Mosaic groups** to compare shared fields or **Mosaic grid** to see a card for each group. Tap **Group details** for [panel counts and timing](../documentation/user-guides/MOSAIC_FEATURES_SUMMARY.md).

See the [app manual](../documentation/guide/AstroScope_Guide.pdf) for screenshots.

## On a computer

After [desktop setup](../documentation/user-guides/QUICK_START.md), run this command from the project root to see a night with a repeated local hour.

```sh
python3 astromultinightplanner.py --date 2026-10-24 --location cavriglia --scope dwarf_mini --mount eq --schedule best_imaging_window --quarters
```

One figure shows up to eight targets. **Next** and **Previous** appear when there are more. Scheduled targets come first in booking order, followed by the other candidates ranked by imaging score. Match each target’s label colour to its curves.

| Panel | How to read it |
| --- | --- |
| Sky at left | True azimuth increases clockwise from north. The vertical scale gives altitude. Teal shows the opening before clearance, with dark cutouts for obstructions. A coloured outline illustrates the camera field or planned grid at a representative clear time. |
| Altitude at upper right | Follow the target’s height through the night. Bright segments satisfy the full-field visibility checks. Faint portions show the rest of the track. The dashed curve follows the Moon. |
| Schedule at bottom | Faint bars show all clear intervals, solid bars mark booked exposures and gold lines mark Moon proximity. A gap between clear intervals can prevent a single uninterrupted exposure. |

The curves sample every three minutes and include visibility boundaries. For exact start and end times use the text report. The two time axes measure elapsed hours and label them in local time. At the autumn clock change, look for two 02 labels with different zone abbreviations. In spring, the missing hour is skipped.

### Change the desktop view

- Omit `--quarters` to see a single sky panel. Quarter panels split **one night** into four equal elapsed durations.
- Add `--mosaic-only` for groups or `--object M44` for a single target. A `(crop)` label means the plan uses one native field covering only part of the target.
- Use `--schedule max_objects` to display a different booking strategy. The text report lists the alternatives.
- Add `--report-only` for a terminal session without a graphical backend. A chart also needs at least one eligible target. When no figure opens, read the report for time-limited objects and check the [filters](../documentation/ADVANCED_FILTERING_GUIDE.md).

For the weekly comparison figure see [seasonal planning](../documentation/user-guides/trajectory_analysis_quick_reference.md).
