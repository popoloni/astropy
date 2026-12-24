# AstroScope app manual

## AstroScope 1.5.0 beta 1 · RC5

| Telescope | English · PDF | Italiano · PDF |
|---|---|---|
| DWARFLAB · DWARF Mini | [Mini field guide](DWARF_Mini_EN.pdf) | [Manuale Mini](DWARF_Mini_IT.pdf) |
| Vaonis · Vespera Passengers | [Passengers field guide](Vespera_Passengers_EN.pdf) | [Manuale Passengers](Vespera_Passengers_IT.pdf) |

Each manual has a **transfer diagram on page 2** and a **troubleshooting FAQ on page 10**. Use these field guides instead of the earlier transfer chapters.

- **DWARF Mini** · AstroScope → Mini ↔ DWARFLAB. Send over local Wi-Fi in the 12 hours before the first selected field. Editing a pending schedule in DWARFLAB cancels its previous sync: save, sync again and verify the Mini queue. [Diagram (EN)](DWARF_Mini_EN.svg) · [Schema (IT)](DWARF_Mini_IT.svg)
- **Vespera Passengers** · AstroScope → Vaonis profile → Singularity → Vespera. Stop in Plan My Night for a draft. Start plan sends and activates it separately. The iPhone test confirmed generic, linked and multi-night imports, not telescope execution for those drafts. [Diagram (EN)](Vespera_Passengers_EN.svg) · [Schema (IT)](Vespera_Passengers_IT.svg)

[Beta download and general guides](https://popoloni.github.io/astropy/#beta) · [Transfer workflows](../night-plans/README.md) · [Technical findings (IT)](../night-plans/vaonis-passengers.md)

### Rebuild the four illustrated field guides

On the desktop install Playwright, markdown-it-py and PyMuPDF, plus Chromium for Playwright or set BROWSER_PATH to an installed Chrome executable. From the repository root run `python3 documentation/guide/build_field_guides.py`. The script generates the SVG transfer maps, reuses the existing Mini illustrations and captures the Passenger UI with simulated account data on an isolated local server. It builds ten bookmarked pages per manual without contacting a telescope or external account. The iOS ZIP includes the Markdown, SVG and PDF files.

### General beta manuals

[English](https://popoloni.github.io/astropy/downloads/AstroScope_Guide_1_5_0_beta1.pdf#page=68) · [Italiano](https://popoloni.github.io/astropy/downloads/AstroScope_Manuale_1_5_0_beta1.pdf#page=68). The transfer diagrams are on pages 68–69, with FAQs on pages 70–71. Pages 62–67 retain the earlier examples of local night files.

To refresh the 72-page manuals, first rebuild the four field guides. Use the original PDFs from the [previous Pages revision](https://github.com/popoloni/astropy/tree/e71412401bedccf431a9d833ab1f381eddc5fb5b/downloads) as inputs, not an already updated PDF. With the Pages branch available locally, run from the beta root:

```sh
mkdir -p build/originals
for f in AstroScope_Guide_1_5_0_beta1.pdf AstroScope_Manuale_1_5_0_beta1.pdf; do
  git show "e71412401bedccf431a9d833ab1f381eddc5fb5b:downloads/$f" > "build/originals/$f"
done
python3 documentation/guide/build_transfer_chapter.py build/originals build/updated
```

## Stable 1.4.2

**[Open the illustrated manual (PDF)](AstroScope_Guide.pdf)** · [Look up a task by page](../README.md) · [Install the app](../../mobile_app/README.md)

The 62-page manual covers AstroScope 1.4.2. Use the contents on page 2 or the bookmarks to reach all 59 illustrated lessons. The stable iOS release includes the PDF in `documentation/guide`.

## Add a location, balcony or tripod position

Open **Setup → Observatories**. Use **Add** in the section that matches what changed. For example, a west-facing balcony at your existing address can share the time zone and sky brightness of your east-facing balcony.

| What changed | What to do | PDF page |
| --- | --- | --- |
| New observing address | Choose **Add** under **Location**. Tap **Use current location** on site, or enter latitude, longitude and elevation by hand. Review the suggested time zone, set Bortle and save. | 56–57 |
| Another side of the building | Select your location. Add and name a balcony, such as **West balcony**. | 58 |
| A second tripod mark | Select that balcony. Add a position, such as **Window side**. Choose **Use this position**. | 58–59 |
| A different telescope or mount | Choose the instrument and mount in **Setup**. Tap **View updated night**. Check **Balcony → Opening** and use **Apply & replan** after measuring. | 38–46, 59 |
| Transferring one location | Select **Export**. On the other device choose **Import**, then **Import as new**. Keep the file private because it contains coordinates and logbook data. | 60 |
| Testing a different arrangement | **Duplicate** copies openings and settings while leaving observations with the original. Back up the location before deleting any part of it. | 61 |

**Milano, Lozio and Cavriglia are protected against deletion**, even if renamed. A location must also keep at least one balcony and a balcony must keep at least one position. Export a backup before deleting any custom item. Deleting a balcony also removes its positions and their saved records.

Check the location, balcony and position together before recording an observation. A new location starts with a full sky until you [measure its opening](../BALCONY.md). If you move the tripod or switch the Mini between Alt/Az and EQ, check the opening again at the imaging lens.

### If you cannot save a site

- **Location access denied** — enter latitude and longitude in decimal degrees, negative for south and west. Enter elevation in metres above sea level.
- **Wrong time zone** — the offline boundary map can be approximate near a border or coast. A live reading can fall back to the device zone. Enter the site's IANA name, such as `Europe/Rome`, so the planner applies daylight saving changes.
- **Name already used** — select the original and choose **Edit** to correct it, or use a distinct name for a separate site. **Cancel → Keep editing** returns to the unsaved form. **Discard** abandons the draft.

### Keep your records when upgrading

For an upgrade from 1.4.1, follow pages 3 and 56. Stop the old script and keep its folder as a backup. Copy `observatory.json` beside the new `config.json`. To resume the previous view, also copy `astroscope-display.json`. If you added a site by hand in the old `config.json`, bring its entry across under the original ID to reconnect its records. Edit and save the site in **Observatories** so that future upgrades can carry it in `observatory.json`.

## Reproduce the guide on a computer

The mobile app runs separately from the desktop verification tools. Keep these tools and their packages on a desktop. The iOS ZIP contains the app, its local catalogs and user documentation.

## Run the release checks

Use a desktop Python 3.10+ environment with IANA time-zone data available, including Europe/Rome and America/New_York. Run these commands in the AstroScope source directory with a fresh evidence directory.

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
| observatories | Built-in protection, simulated GPS and denied permission, time zones, manual entry, independent positions, transfers and deletion |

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

1. Stop the old script and back up the project folder. Confirm the settings after updating. Verify that native opening, rotation, closing and reopening work in each host.
2. With Balcony selected, change between Milano with the Passenger and Lozio with the Mini in EQ. Submit quickly and repeat after a longer pause. Confirm the final setup across the six tabs.
3. Pan, inspect Fit FOV and Restore, choose All sky and return with Default. Check Night on every view, the photo picker and the host title bar. Verify persistence after a cold launch.
4. Reopen the project after changing the setup, target order and active tab. Verify the app restores them. Switch between Auto and a chosen evening. Try Full screen, rotate, and use Exit to recover the standard view.
5. On a network connection, open Wikipedia for M33 and a mosaic headed by M45. Check the browser opens the correct pages and return to the planner. The automated test intercepts the destinations before any external request.
6. Compare the predicted field against the imaging camera near the walls and the ceiling. Test the beginning and end of an actual observing window.
7. In **Observatories**, try a current location and a manual one. Check the suggested time zone and native permissions. If you decline GPS access, confirm that you can still enter coordinates.
8. Add a test balcony and a second position. Set different openings, close and reopen the planner, then switch between them. Export the test site, import a new copy and verify its positions and logbook before removing the copy.
