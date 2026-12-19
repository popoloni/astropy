# Estimate exposure time in AstroScope

## First run

1. Open **Setup**. Choose the location, balcony and tripod position, then set the Bortle class. If you have a clear, moonless zenith measurement in mag/arcsec², type it in **Moonless SQM**. It overrides the Bortle approximation for exposure. Clear the box to use Bortle again. A reading taken with the Moon up would count some scattered light twice.
2. Select the camera, mount and actual **Filter**. Leave **Gain** blank to use the device default. Enter a manual gain only if the controller allows it. **SNR and calibration** lets you change the signal-to-noise goal, spectrum and detector assumptions. Tap **View updated night** to save. **Cancel** discards the exposure edits.
3. In **Plan → Imaging** choose the seconds per light frame and changeover allowance on your actual rig. The initial planning frame is 10 seconds. Check the [mount limits](INSTRUMENTS.md) and what the firmware actually offers. The camera app controls the telescope.
4. Open an object in **Targets → Exposure and panels**. Check any crop warning, total frames, frames per panel, Moon factor and the source of the brightness estimate. **Best individual block** considers that target in isolation. **Plan → Tonight** fits it among competing targets.
5. For a known feature use **Log time → Feature brightness** to enter a more representative broadband surface brightness in mag/arcsec² above the atmosphere. Use zero minutes to update only the feature or priority. Clear the feature box to restore catalogue mode.

### Which choices travel with you?

| Saved with | Values |
| --- | --- |
| Location, shared by all its balconies and positions | Bortle 1–9 and optional moonless zenith brightness |
| Telescope ID across sites and mounts | Filter, manual gain or default, measured read noise at this gain, dark current and efficiency |
| All setups | Target SNR over 3 × 3 pixels and spectrum selection |
| Tripod position at that location, telescope and mount | Balcony profile, frame seconds, overhead, weights, feature brightness, priorities and logbook |
| Target within this setup and filter | Accepted seconds through the chosen evening. Pre-1.3 entries count under Astro or broadband. |

A change of gain clears the measured read noise. Filter changes preserve the history. Entries are never automatically credited across different filters. If you previously logged filtered exposures, the old files have no filter metadata. Back up the file before correcting these entries manually. Exposure preferences are added to the existing version-1 `observatory.json` store. The desktop planners read the same file. Use `--list-observatories` to find matching location and position IDs.

## What the numbers mean

**One exposure** is one subframe. **Per panel** is the number of usable subframes times the subframe duration. **Exposure** is the combined light time across the scheduled grid. **Remaining** gives an equivalent duration at the average conditions across the clear intervals. **Booked time** uses the actual conditions in the selected slot. A dark slot can complete the goal faster. A brighter slot can need longer. A slot can also cover just part of the goal.

**Moon ×1.065** means about 6.5% extra integration at the same target SNR, compared with a moonless version of those same clear windows. It uses unrounded times. The orange Moon warning and scoring weight are separate proximity preferences. Even a zero weight leaves the physical sky contribution in the exposure calculation.

**Read-noise reference** gives the duration at which a faint feature loses approximately 5% of its SNR to read noise, compared with a noiseless read at the same total time. It is R² / [(0.95⁻² − 1) × (B + D)] using the mean filtered sky. It can exceed the camera or tracking limit. Shorten individual frames for star trails or saturation. The solver accounts for extra reads.

## From the sky to the stack

- **Zenith.** Bortle is a visual, ordinal scale. Published [example ranges](https://www.adb.org/sites/default/files/project-documents/56085/56085-001-esia-en_1.pdf#page=120) vary. Our explicit working values for classes 1 through 9 are 22.0, 21.9, 21.7, 21.1, 20.0, 19.2, 18.7, 18.1 and 17.5 mag/arcsec². A measured SQM improves the input, though SQM and visual passbands differ.
- **Sampling.** Each clear interval is divided into segments of at most five minutes in UTC. The midpoint supplies target and Moon altitudes, angular separation and illuminated fraction. We convert the moonless background to linear units, apply the airmass correction, add [Krisciunas–Schaefer moonlight](MOON_SKY.md), then apply the filter. Atmospheric extinction is 0.172 mag per airmass. The Moon contributes zero below the horizon. Twilight sets the time window only. For faint objects choose astronomical twilight to limit the effect of sunlight.
- **Source.** Given integrated magnitude m and ellipse axes w and h in arcseconds, the mean is m + 2.5 log10(πwh/4). A missing or ambiguous size uses a flagged 15′ diameter for signal only. Measuring a bright filament can give a very different result from averaging a whole nebula. Clusters, dust silhouettes, multiple-band catalogue entries and large faint objects are especially uncertain. With neither magnitude nor feature override, the planner cannot prescribe a time.
- **Photons.** The model approximates magnitudes as AB equivalents, with 3631 Jy integrated over an ideal 430–690 nm band. The zero point is 25,914,653,169 photons/m²/s. Effective area is π × (aperture in metres / 2)². Pixel area is (206.264806 × pitch in µm / focal length in mm)² arcsec². We apply a combined efficiency of 32% by default and extinction to the source. These assumptions approximate optical losses, sensor response and colour sampling.
- **Filters.** The default broadband response is 1. For continuum and sky the model scales nominal bandwidth by 260 nm. The dual-band widths total 45 nm on the Mini and 3, 24 nm on Vespera and 50 nm on Seestar. VIS uses 220 nm and CLS uses an assumed 140 nm effective width. For line-dominated emission, assumed retained fractions are 0.85 for dual band, 0.90 for CLS and 0.35 for VIS. Auto treats emission, planetary, unclassified nebulae and supernova remnants as line sources. Other types use continuum. Override when necessary. These simplified bands cannot reproduce the actual spectrum of LED lighting, a nebula or the filter transmission curve.
- **Gain.** Electronic gain changes the readout, never the number of incoming photons. See [camera references](GAIN_FILTER_SOURCES.md). With no lab calibration the illustrative input-referred read noise is sqrt(0.9² + (1.2 / r)²) electrons. The default r is 1, giving 1.5 electrons. Vaonis uses r = 10^((gain_dB − 20)/20). DWARF uses a planning proxy r = gain / 60. The app allows 40–240 on the Mini using the matched-dark range and limits II and 3 to the documented recommended region and lower settings, 40–80. The blank DWARF default is Auto with a reference of 60. The actual choice can change per target. Vaonis uses a common 1–27 dB planning range. Fixed Seestar gain cannot be edited. A measured RMS in electrons replaces the entire approximation. Dark current defaults to 0.05 electrons/pixel/s. Check your actual frame temperature and gain.

For the [STScI CCD signal-to-noise equation](https://hst-docs.stsci.edu/acsihb/chapter-9-exposure-time-calculations/9-3-computing-exposure-times), C is the total source electron rate across n = 9 pixels, B and D are per-pixel sky and dark rates, R is RMS read noise in electrons per pixel per read, and f is the frame duration. Each of the t/f frames incurs read noise. For constant conditions the seconds to reach SNR q are

    t = q² × [C + n × (B + D + R²/f)] / C²

For varying conditions the independent, inverse-variance weighted model accumulates the fraction Δt/t of the target SNR² per segment per panel. The window-average estimate is the reciprocal of the time-weighted mean of 1/t. The scheduler finds the shortest complete frame cycle count reaching the remaining goal at the proposed start. Accepted historical time is credited at the current night's average quality because old logs contain no noise measurements. All panels are assumed to share the sky conditions equally. One setup allowance per block is separate from integration. Tile changes, rejected frames, clouds and tracking failures can extend wall-clock time.

## Framing and mosaics

For each axis the first panel covers one native width. Each subsequent panel adds at most one width times (1 − overlap). Round up the extra panels separately on each axis, then multiply columns by rows. The geometry is axis-aligned. Check actual position angle and off-centre composition in your controller. Clearance uses the field swept by the planned grid, bounded by the configured mosaic preset. A group uses its projected member extent and the member needing longest integration at the group centre. Missing member magnitudes are flagged.

The [DWARF mini manual, sections 3.7.1–3.7.3](https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en&page=1) allows one or two views per axis up to 1.8×, equivalent to at least 20% shared width for the widest pair. Its example gives 15 s × 50 frames × 4 views = 50 minutes. Mini and 3 require EQ for Astro Mosaic. If coverage is unavailable the app shows the required full grid separately and charges one native crop. Other devices use a 10% planning overlap. [CovalENS](https://vaonis.com/blogs/travel-journal/covalens-the-first-panorama-mode-ever-embedded-telescope) and Seestar automatic framing use estimated equivalent panels. Only the vendor can supply the actual scanning path.

## Independent checks

From a full desktop checkout with Astropy installed, run `python3 -m tests.check_exposure_reference`. The desktop check compares the unrounded inverse and first sufficient whole-frame count against [Astropy signal_to_noise_oir_ccd](https://docs.astropy.org/en/stable/api/astropy.stats.signal_to_noise_oir_ccd.html). A separate spectral-density integral checks the photon zero point. The app imports neither Astropy nor NumPy. See [lunar validation](MOON_SKY.md) for the published examples and observations. These checks cover arithmetic and the stated assumptions. They cannot certify the exposure for your hardware or the detail you wish to capture.
