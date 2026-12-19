# Calibrating an opening from photographs

In **Setup**, choose the location, balcony, tripod position, telescope and mount. Tap **View updated night**. Open **Balcony → Photo fit** and check the setup shown at the top. The saved opening applies to that combination. Keep a copy of the old profile using **Opening → Import or copy this profile** if you want to compare several alternatives.

## Capture the opening

1. Mark the tripod feet and measure the height of the centre of the imaging lens. Repeat for the DWARF mini on the EQ wedge and for the Vespera Passenger. A lateral shift of 5 cm at a wall 1 m away changes a sight line by up to about 2.9°.
2. Use the mini’s wide lens, or place a phone camera at the position of the imaging lens. Use an ordinary rectilinear photograph. Avoid mirrored previews, screenshots with annotations, panorama stitching, fisheye lenses and digital zoom.
3. Include the ceiling, both walls and the railing. For several photos keep the lens centre fixed and overlap the views. Twilight makes the sky easier to distinguish. For star matching, wait until stars are visible. Record the **UTC** capture time of each frame. At 22:00 CET use 21:00 UTC. At 22:00 CEST use 20:00 UTC. Remember the date change around midnight.
4. Choose a JPEG or PNG in **Photo on this device**. In Pythonista the **Pythonista Photos** button is an alternative if the embedded browser cannot select a file. The photo stays on the device. Only the reviewed mask and profile settings are written.

## Give the image an orientation

Choose one method under **Registration**.

- **Measured directions.** Enter the true azimuth and altitude of a point with known direction and tap it on the image. Repeat with at least three widely separated points forming a triangle. Four or more spanning the opening are better. Use astronomical true north, with east at 90°. This method can use a daylight photo without a timestamp.
- **Named stars.** Set capture time in UTC. Select a star, then tap it in the photo. The star list gives its expected azimuth and altitude. Repeat with other stars. You may mix these with measured directions.
- **Automatic star matching.** Under **Named stars**, expand **Find a star pattern automatically**. Enter the diagonal field in degrees and select **Match local stars**. The initial 50.59° value is the [DWARFLAB mini wide-angle specification](https://www.dwarflab.com/us/pages/product-compare). The local algorithm compares separations of compact light peaks to stars in the bundled constellation catalog. It needs at least six matching bright stars and a reasonably accurate field size. It replaces the current anchors only on success. Check the names and numbered positions. Reject any ambiguous result and use manual references or a solved image instead.
- **Solved image · WCS.** Use the exact photo and a matching desktop plate solution as explained below. Inspect several known directions on the image. If the vertical orientation is reversed, change **FITS row 1 is at the bottom** and check again.

Manual and automatic star fits use a pinhole camera with square pixels, a centred principal point and no radial distortion correction. Check the reported field against the lens specification. The RMS and worst residual measure the fit *at the references*. They do not measure error at untested edges. A wrong site, timestamp, lens or star identification can give a misleading fit. Try independent reference points near the boundary and verify the opening on the imaging telescope.

## Turn the photograph into an opening

1. The teal overlay indicates estimated sky. **Auto detect** chooses a brightness cutoff using the image histogram. Slide **Brightness cut** to refine it. Use **Paint wall** to remove lights or reflective surfaces. Use **Paint sky** for dark areas known to be clear. **Start dark** lets you paint the opening from scratch.
2. Choose **Add this view to the map**. Inspect the graph of altitude against true azimuth. To extend it, add each overlapping photo before saving. Use **Remove last view** to undo a bad addition. A new photo clears any unfinished work on the previous image.
3. Check how the sides, top and bottom meet. Overlapping clear regions are combined, so an incorrectly marked clear patch can enlarge the map. One-degree azimuth samples retain the longest connected sky band, with half a degree trimmed at each vertical edge. Unseen sectors remain closed. Add explicit exclusion polygons in **Opening** for posts or complex internal obstructions. Thin features may be lost at this sampling resolution.
4. Set an inward angular allowance for alignment error, lens displacement, the radius of the objective and differences between the calibration camera and the imaging lens. For example, 3 cm of transverse uncertainty at 1 m corresponds to about 1.7°. The angular mask cannot infer obstacle distances. The physical model in **Opening** handles measured distances directly. The planner checks the imaging frame separately.
5. Confirm and choose **Save measured profile**. This replaces the previous opening, keeping its exclusion polygons and camera roll. If needed, use **Restore previous opening**. Use **Edge checks** with actual telephoto captures to check for partial shading during tracking. A clear line of sight cannot guarantee safe mechanical movement of the mount.

## Optional desktop plate solution

On a desktop, follow the [Astrometry.net installation guide](https://astrometry.net/doc/build.html) and its [local solving and index instructions](https://astrometry.net/doc/readme.html). Install index files suitable for the camera's angular scale. Once installed, the desktop solver can run locally. No extra software is needed in Pythonista or Juno.

For a wide JPEG approximately 30°–55° across, run in a fresh directory containing the image.

```sh
solve-field --no-plots --scale-units degwidth --scale-low 30 --scale-high 55 balcony.jpg
```

These bounds describe the horizontal image width. Change them for a different camera. Check that the solver reports a match. Transfer the unchanged JPEG and corresponding `balcony.wcs` to Files. Load the JPEG first, enter UTC capture time, select **Solved image · WCS** and choose the matching file.

The importer reads the first 128 KiB of a FITS primary header or a plain-text header. It supports RA/Dec TAN and TAN-SIP in degrees with the standard pole orientation, CD matrix, reference pixel, reference sky position and image dimensions. Use ICRS or J2000 coordinates. It does not display FITS pixels or infer a crop. Match both axes and row order exactly. If the file picker is unavailable in the host, use manual anchors or run the same planner on desktop and copy the reviewed opening profile into the phone editor.

## Verification

Run `node tests/photo_checks.js` from the full desktop checkout for synthetic projection, roll, angle wrap, segmentation, overlap, WCS and catalog-pattern checks. The simulated star field uses real catalog directions and synthetic light peaks. Test your own camera, sky and balcony before relying on predicted boundaries.
