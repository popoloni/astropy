# Calibrating a balcony

A single geographic location can have several usable sky openings. A lens 5 cm to one side of its previous position can shift a nearby edge by about 2.9° at a 1 m distance. Record the setup at the **imaging lens**, including its height and position when the telescope is tracking.

## Choose where to measure

Open **Setup → Observatories**. Use **Location → Add** for a new address. At that address, use **Use current location** or enter decimal coordinates. Check elevation, time zone and Bortle class before saving. For another opening at the same address, use **Balcony → Add**. For a different lens position on that balcony, use **Tripod position → Add**. Give each a name you will recognise in the dark.

To keep the existing setup while trying a different tripod height, **Duplicate** the position. The copy starts with its openings and imaging settings. Edge checks and accepted exposures stay with the original. Choose **Use this position** to return to Setup. See [the illustrated steps on pages 56–61](guide/AstroScope_Guide.pdf).

## First evening checklist

1. Mark the tripod feet and leg extensions. Record the lens height and any wedge angle. Check that the telescope has room to slew and track. The optical model does not check mechanical clearance.
2. In **Setup**, select the location, balcony, tripod position, telescope and mount. Tap **View updated night**. Check the [imaging field](INSTRUMENTS.md) and the date. Vespera Passenger Alt/Az, DWARF mini Alt/Az and DWARF mini EQ each store a separate opening at each tripod position.
3. Go to **Balcony → Opening**. Choose one method from the table below. Until a profile is saved, the starting angles come from the site's configuration. A new location starts with a full sky. Measure it before relying on visibility times.
4. Draw obstructions such as a post or drainpipe. Check camera rotation and add an inward buffer. Tap **Apply & replan**. A draft affects the preview only.
5. In **Sky**, inspect the telescope outline at several times near the proposed start and end. In **Charts**, compare **Altitude / time** with **Sky paths**. In **Targets**, compare longest continuous blocks. Check **Plan** for scheduled integrations.
6. Verify several boundaries with short individual images. Record the times and the edge in **Balcony → Edge checks**. Repeat after changing tripod position, mounting angle or hardware.

| Opening method | When to use it | What to enter |
| --- | --- | --- |
| **Angles** | Quick initial survey or a distant horizon with uniform limits | Drag the altitude and azimuth handles, or type the limits. A bearing from 315° clockwise to 90° includes north. Use 0° to 360° for all directions. |
| **Dimensions** | Nearby straight walls, railing and ceiling | Measure the four edges from the optical centre. This is the preferred starting point for a regular balcony. |
| **Measured** | Sloping rooflines, trees, neighbouring buildings or irregular openings | Enter the lower and upper altitude at each bearing. Add extra bearings at each bend. Use exclusions for openings interrupted by posts. |
| **Photo fit** | A wide camera can see the outline and a few known sky directions | Register overlapping photographs, inspect the detected sky, then save an angular profile. |

## Measure the four edges

Face straight out, perpendicular to the front of the balcony. The heading is this direction's **true** bearing, clockwise from geographic north. East is 90°. Metal rails can distort a compass reading. Check the bearing against a known star at the recorded location and time. If the star is 12° clockwise from the direction straight out and its true azimuth is 34°, the heading is 22°.

- **Setback** is the perpendicular horizontal distance from the lens to the opening. Use centimetres.
- **Left reach** and **Right reach** are horizontal distances from the line straight ahead to each side. Do not use the diagonal distance from the lens to the corner.
- **Ceiling above** is the vertical distance from the lens to the underside of the ceiling edge.
- **Rail vs lens** is the height of the top of the rail minus lens height. A railing 12 cm below the lens gives −12.
- **Different setbacks for each edge** lets you use the actual forward distance to each obstructing edge. For example, a projecting roof can extend beyond the railing.
- **Lens travel ±** allows for the largest displacement of the lens centre from the measured position during tracking and repeated setup. Check several pointings. Include the difference between the finder viewpoint and the imaging lens if applicable. Physical mode adds the radius of the objective separately.

For a ceiling at height *H* above the lens and setback *D*, the upper altitude at a bearing offset *a* is `atan(H × cos(a) / D)`. At *H* = *D* = 100 cm it is 45° straight ahead and 35.26° at an offset of 45°, provided the side wall allows that direction. This curvature is why a single altitude maximum often overestimates the available time.

## Measuring an irregular opening

Trace **geometric sight lines** to the edges. Follow increasing azimuth clockwise. The planner interpolates between adjacent bearings, leaves directions outside the sampled arc closed and handles a crossing of true north. Include both sides of any steep step. A 360° profile must end at the starting direction with matching heights. To leave a sector closed, give it equal lower and upper values or draw an exclusion. For a post, choose **Draw obstruction**, mark its corners around the outside in order and choose **Close shape**. Keep polygons simple and avoid crossing their own edges.

**Trace as points** converts a geometric preview into discrete angular samples. A measured profile no longer applies the automatic objective radius or physical lens movement. For nearby obstructions, increase the angular buffer appropriately and verify with actual exposures. Keep a copy of the original profile before converting it.

### Photo calibration

See [Calibrating an opening from photographs](PHOTO.md) for automatic star matching, exposure time conventions and optional desktop plate solving.

1. From as close as possible to the imaging lens, capture upright, unmirrored, overlapping twilight images. Keep the viewpoint fixed. A phone placed at the lens position can be used with the Passengers. On the DWARF mini, the finder and the telephoto lens have different centres.
2. Open **Balcony → Photo fit** and select an image. Register at least three widely separated measured directions or named stars forming a triangle. Four or more help reveal mistakes. For stars, use the photograph's capture time in **UTC**. Keep known points across the whole field, including near the edges.
3. **Match local stars** needs several identifiable bright catalog stars in an uncropped frame. Verify its matches. If using a solved photo, select the matching WCS header, keep the same framing and check the vertical orientation. A featureless bright sky can still be registered with previously measured directions.
4. Review the sky overlay. Correct bright buildings, reflections or dark clouds with **Paint wall** and **Paint sky**. Add overlapping views and review the combined outline. Photo fitting keeps one connected sky band per direction. Draw any intervening obstructions separately after saving.
5. Confirm the replacement only when the preview matches the opening. Check nearby boundaries on the **telephoto** images. Photo masks have finite angular resolution and do not compensate automatically for parallax, lens distortion or movement of the optical centre.

### Camera rotation and inward buffer

Positive camera rotation tilts the right side of the projected field upward when viewed on an increasing-azimuth chart. In Alt/Az mode the angle is relative to the local horizon. In EQ mode the planner adds the changing parallactic angle. Enter only the residual camera rotation relative to celestial alignment. A sensor rotated by 180° has the same rectangular footprint. Check a single raw exposure to determine orientation, as a stacked image may be corrected or cropped.

The **inward buffer** covers pointing and registration uncertainty. The starting 0.5° is an assumption. Use repeated checks to estimate the largest residual and add a reserve. In measured mode a nearby edge at distance *d* can require approximately `asin((objective radius + movement) / d)` extra allowance, using the same units for all three quantities. The physical model includes this term for the four measured edges. Angular exclusions such as posts still need an appropriate angular allowance.

## Refine against observations

Observe the same boundary at a few bearings. Record whether the target centre crossed the edge, a corner of the image clipped, or the field was clear or blocked. Use the observing site's time for local observation entries and switch to UTC if a clock hour repeats. A partly shaded frame may precede the centre crossing by several minutes.

Only **centre crossings** at the upper and lower boundaries feed the automatic angular fit. The fit uses median offsets from nearby observations and tapers the adjustment over 6° in azimuth. Review the proposed changes before applying them. First clipping is a useful check of the camera envelope but using it as a centre measurement would count the frame twice. Adjust physical distances directly in **Dimensions**. Use **Measured** and exclusion polygons for side obstructions. If the setup moves, separate or remove old observations before fitting its new opening.

## Interpretation and limits

- **Clear** means the model places the complete camera field inside the opening after the buffer. **Partial** means the centre clears but some of the image or its buffer may touch an edge. **Blocked** means the centre is outside. Only clear intervals are available to the scheduler.
- A camera rectangle is projected onto the sky using tangent-plane coordinates. Physical obstructions are half-spaces. The model tests the complete image against each plane. Irregular outlines and polygons use angular bounds and subdivision, so a narrow obstacle entirely inside the frame can interrupt a window. Ambiguous spatial cells are treated conservatively.
- For EQ mosaics the planner checks the oriented envelope of the tile grid. For Alt/Az mosaics it uses an all-rotation circle enclosing the possible camera frames around the extreme pointings. This can shorten the predicted window. Actual firmware motion, dithering and how a mosaic is framed may differ from the planning model.
- The planner samples at one-minute intervals, checks ambiguous clear passes at 7.5-second spacing and refines detected crossings to a 125 ms bracket. Very brief openings or interruptions between samples may be missed. Numerical precision does not establish real-world timing accuracy. Inspect the first and last planned exposures.
- A target can have several clear intervals. A list threshold based on total time can admit a target with too little **continuous** time for a complete session. Review the longest block, setup overhead, mosaic cycle and remaining integration in the plan.
- The physical model assumes a level instrument, a fixed central viewpoint with a bounded displacement and an opening ahead of the lens. It does not predict mount collisions, cable interference, firmware travel limits, weather, focus failures or the effects of stray light.

## Profile format and Python API

Each position, instrument and mount has its own opening in `observatory.json`. For the entire location including history, use **Setup → Observatories → Export**. To transfer just the opening, use **Import or copy this profile** to keep a backup or load a draft for another setup. Recheck the dimensions for its lens. All values below are illustrative.

```json
{
  "mode": "physical",
  "heading": 22.5,
  "depth": 70,
  "left": 165,
  "right": 165,
  "top": 140,
  "topDepth": 75,
  "bottom": 38,
  "movement": 2,
  "margin": 0.5,
  "roll": 0,
  "blocks": [[[359, 30], [1, 30], [1, 60], [359, 60]]]
}
```

| Key | Meaning |
| --- | --- |
| `mode` | `rect`, `physical` or `mask`. Only the active mode defines the outer boundary. |
| `limits` | For `rect`, four degrees in the order lower altitude, upper altitude, start azimuth, end azimuth. Missing limits default to the selected site. |
| `heading`, `depth`, `left`, `right`, `top`, `bottom` | Required for `physical`. Heading is in degrees. Distances are in centimetres. |
| `leftDepth`, `rightDepth`, `topDepth`, `bottomDepth` | Optional individual physical setbacks. Each falls back to `depth`. |
| `movement` | Physical displacement allowance in centimetres. Each setback must exceed movement plus the objective radius. |
| `mask` | For `mask`, 2–1,000 clockwise `[azimuth, lowerAltitude, upperAltitude]` points. Each value is in degrees. |
| `blocks` | Up to 64 exclusion polygons in all modes. Supply 3–512 `[azimuth, altitude]` vertices per polygon. Each edge follows the shorter arc in azimuth, strictly less than 180°. |
| `margin`, `roll` | Angular allowance 0–20° inward and camera position angle −360° to 360°. |

The following example works from the project root without third-party packages.

```python
from astronomy.balcony import Balcony
from config.session import SCOPES, site_directory

profile = {
    "mode": "mask",
    "mask": [[315, 35, 48], [345, 30, 68], [0, 29, 73], [90, 40, 43]],
    "margin": 0.5,
    "roll": 0,
}
opening = Balcony(profile, site_directory()["cavriglia"], SCOPES["dwarf_mini"], "eq")
print(opening.bounds(350))             # Lower and upper altitude before exclusions
print(opening.angle(48, 350))          # Local camera angle in degrees
print(opening.corners(48, 350))        # Clockwise or counterclockwise [az, alt] pairs
print(opening.classify(48, 350))       # State and reason
```

The position arguments to `classify`, `angle` and `corners` are **altitude first**, then azimuth. `classify` and `corners` accept an optional `fov=(width, height)` in degrees. Use `classify` when testing a mosaic, because the four nominal corners alone omit the rotating sweep and any obstruction enclosed by the field. `opening.profile` contains the validated data for storage.

Run `python3 -S -m unittest tests.test_balcony` from the full desktop checkout to exercise the geometry and timing tests with installed packages disabled.
