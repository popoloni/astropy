# Choose a telescope for your balcony

Start in **Setup** with the correct location, balcony, tripod position, camera and mount. A change of mount can affect both the camera's position between the walls and the orientation of its field as it tracks. Tap **View updated night**, expand the Moon summary and check the sensor, mount and field before comparing targets.

[All nine instruments](INSTRUMENTS.md) · [Setup and controls](../mobile_app/README.md) · [App manual (PDF)](guide/AstroScope_Guide.pdf)

## Passenger or Mini?

These are the planning values used by AstroScope. Each field is listed as width × height in degrees. The last column is the upper limit used for **one** frame. Check the available choices in the controller for your firmware and alignment.

| Setup | Imaging field | Automatic mosaic preset | Frame cap |
| --- | --- | --- | --- |
| Vespera Passenger · Alt/Az | IMX585 · 2.40° × 1.80° | 4.16° × 4.16° example | 15 s |
| Dwarf Mini · Alt/Az | IMX662 · 2.135° × 1.201° | Disabled | 15 s |
| Dwarf Mini · EQ | IMX662 · 2.135° × 1.201° | Up to 3.844° × 2.162° in four panels | 180 s |

**Example.** A 3° × 2° target extends beyond the Mini's native frame. In Alt/Az the plan can show a centred crop. In EQ, two columns by two rows can cover that field. The larger sweep must still clear all obstructions at the proposed times. The Passenger's square preset is a planning example for CovalENS. Verify the actual composition and duration in Singularity.

### Measure from the right lens

- **Passenger.** Place a phone as close as possible to the imaging lens for [photo calibration](PHOTO.md). Alternatively use **Balcony → Opening → Dimensions** for straight walls or **Measured** for an irregular skyline.
- **Mini.** The wide finder has a 50.59° diagonal and can help trace the opening. Imaging uses the telephoto lens. A nearby rail can appear in different positions from the two lenses. Check the limits with short telephoto exposures.
- **Each mount.** Save the [opening](BALCONY.md) with **Apply & replan**. Repeat for Alt/Az and EQ and for every observing position. Keep a margin for measurement uncertainty and verify physical clearance throughout the session.

## Match the camera settings

In **Setup** enter Bortle class or a measured moonless zenith brightness for the site. Select the filter you will actually use. The Passenger offers Broadband, CLS and Dual band in the planner. The Mini offers Astro and Duo-Band HO.

Leave gain blank for the instrument default. AstroScope uses a 20 dB reference for the Passenger and 60 for the Mini when modelling the default. These are estimates. Set manual gain only when you have chosen a matching setting in the controller. A new gain clears a previous read-noise calibration. See [filter and gain assumptions](GAIN_FILTER_SOURCES.md).

## Check the proposed photograph

1. In **Plan → Imaging** enter the duration of a light frame and setup allowance. Save the changes.
2. Open **Targets → Exposure and panels**. Check any crop warning, number of frames per panel and the [Moon's contribution](MOON_SKY.md). [Exposure estimates](EXPOSURE.md) explain how the required time changes.
3. In **Sky** use **Fit FOV** to see the image rectangle. **Sweep** shows a planned mosaic when available. Tap **Restore**, then use **Charts** to compare entry and exit times.
4. Check **Plan → Tonight** for the actual booking. When logging an evenly exposed mosaic, enter the accepted total across all panels. See [scheduling and the logbook](IMAGING.md) for how that credit is applied.

AstroScope plans the observation. Use the telescope's app to align the mount, choose the final framing and start the exposure. If you also use scripts, see the [instrument IDs and comparison example](COMPLETE_SMART_SCOPE_SOLUTION.md).
