# AstroScope app manual

**[Open the illustrated manual (PDF)](AstroScope_Guide.pdf)** · [Look up a task by page](../README.md) · [Install the app](../../mobile_app/README.md)

The 56-page manual covers AstroScope 1.4.1. Use the contents on page 2 or the bookmarks to reach any of the 53 illustrated lessons. The iOS package includes the PDF in `documentation/guide` when it is present at build time.

## Reproduce the guide on a computer

The mobile app runs separately from the desktop verification tools. Keep these tools and their packages on a desktop. The iOS ZIP contains the app, its local catalogs and user documentation.

## Run the release checks

Use a desktop Python 3.10+ environment with the Europe/Rome time zone available. Run these commands in the AstroScope source directory with a fresh evidence directory.

```sh
python3 -m pip install playwright pillow
python3 -m playwright install chromium
python3 tests/check_mobile_release.py --output mobile-evidence
```

By default the command builds a temporary iOS ZIP. Use `--ios AstroScope_Balcony_iOS.zip` to test an existing trusted build instead. The environment variable `BROWSER_PATH` selects an existing Chromium executable. Run normally so Python assertions stay enabled. Install Node.js on the desktop to include the four optional offline Wikipedia tests. The browser tour always exercises the links. The browser checks run against the extracted app, using throwaway data directories. The two unittest groups run from the source with site packages disabled.

| Evidence | What it checks |
| --- | --- |
| stdlib | Night calculations, local HTTP, profile separation, job identity, retries, clock changes, preference persistence |
| preferences | Four separate launches with different local ports, first visibility, saved selections, evening rollover, full screen and intercepted article links |
| selection | Reused interpreter, every target and mosaic member for Milano, tab handoff, missing Wikipedia script, quick return and relaunch |
| sky_touch | Touches at rendered label and ring positions, full screen, selector input and change, gesture cancellation, drag and pinch |
| exposure | Filters, site brightness, detector calibration, gain default and limits, Moon factor, panels, crop, logbook, cancel and reload |
| hosts | Simulated Pythonista modal view, legacy title options and Juno browser launch on a real loopback socket |
| setup_sky_night | Interrupted previews, rapid site and scope changes, retry controls, red rendering in all tabs, maps and clock choices |
| navigation | Touch scrolling, fixed controls, labels, rotation, expanding targets and tab transitions |
| sky | Field fits and restore, tracking, camera pointing, defaults, mosaics, live and playback |
| observing | Filtering, individual and grouped targets, charts, every scheduling strategy, imaging, logbook and report copy |
| balcony | Opening editor, three models, masks, import, profile restore, synthetic camera calibration and edge review |

Read `summary.json` first. The runner exits unsuccessfully if any group fails. The simulated connection failures in the browser tour are intentional. The generated Orion image and M42 crossing are test inputs. A successful browser run cannot establish physical iOS behaviour or the accuracy of measurements on a real balcony.

### Upgrade and WebKit checks

Set `PREVIOUS_PROJECT` to an extracted, trusted prior AstroScope_Balcony folder to include an in-place upgrade rehearsal in the selection test. It runs the previous script in a temporary directory, copies in the new build and runs the new launcher in that same interpreter. Personal data and bytecode caches are excluded.

For a separate Linux WebKitGTK run, install MiniBrowser and WebKitWebDriver and use an X display or Xvfb. Point TEST_PROJECT at the extracted mobile build. The WebDriver test uses mouse clicks at the coordinates of the rendered objects.

```sh
TEST_PROJECT=/path/to/AstroScope_Balcony CAPTURE_DIR=mobile-evidence/webkit python3 -S tests/browser_webkit.py
```

## Validate the integration model

From the same source directory, run the following desktop checks. Only the reference calculation uses Astropy and NumPy. Keep both out of the phone project.

```sh
python3 -S -m tests.check_imaging_matrix > matrix.json
python3 -m pip install astropy numpy
python3 -m tests.check_exposure_reference > astropy.json
```

The matrix checks all 14 supported telescope and mount combinations. The reference test compares the inverse CCD equation and complete frames to Astropy, with a separate integral for the photon zero point. See [the assumptions](../EXPOSURE.md) for what these tests can establish.

## Rebuild the PDF

Use two local Inter TrueType files. Supply the actual paths to the regular and bold files. From the source directory run the following.

```sh
python3 -m pip install reportlab pymupdf pillow
python3 documentation/guide/build_guide.py mobile-evidence Guide.pdf Inter_400Regular.ttf Inter_700Bold.ttf
python3 documentation/guide/verify_guide.py Guide.pdf mobile-evidence
```

Use the same evidence directory for building and checking the PDF. A separate capture can differ in tap highlights or canvas pixels. The verification command checks the text and embedded screenshot for every lesson, all bookmarks and internal destinations, and page bounds. The generator requires a passing suite and a named screenshot for every illustrated lesson. The explanatory numbers in `lessons.py` refer to the packaged catalogs and the example profiles for 17 December 2026. Recheck them against the captured JSON whenever the underlying data changes. The screenshots show the planner inside the host window. After reviewing the output, replace `documentation/guide/AstroScope_Guide.pdf` with the verified PDF, rebuild the iOS ZIP and test the final archive.

## Confirm on hardware

1. Stop the old script and keep a backup of observatory.json. Confirm the settings after updating. Verify that native opening, rotation, closing and reopening work in each host.
2. With Balcony selected, change between Milano with the Passenger and Lozio with the Mini in EQ. Submit quickly and repeat after a longer pause. Confirm the final setup across the six tabs.
3. Pan, inspect Fit FOV and Restore, choose All sky and return with Default. Check Night on every view, the photo picker and the host title bar. Verify persistence after a cold launch.
4. Reopen the project after changing the setup, target order and active tab. Verify the app restores them. Switch between Auto and a chosen evening. Try Full screen, rotate, and use Exit to recover the standard view.
5. On a network connection, open Wikipedia for M33 and a mosaic headed by M45. Check the browser opens the correct pages and return to the planner. The automated test intercepts the destinations before any external request.
6. Compare the predicted field against the imaging camera near the walls and the ceiling. Test the beginning and end of an actual observing window.
