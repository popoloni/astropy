# What was verified

The review started from [the 1.4.1 merge on main](https://github.com/popoloni/astropy/commit/15e7fe2d21896a1e5d332936d7b92191c4af769a). The reference evening is **17 December 2026 in Milano**. Use an unmodified checkout with no personal observing data to reproduce the sample. See [running the tests](../tests/README.md) for prerequisites and [the manual](guide/AstroScope_Guide.pdf) for screenshots.

## Check the same evening

```sh
python3 astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17
```

Open **Setup** in the app. Use the same equipment and date, civil twilight, one hour minimum visibility, multi-night integration and hidden duplicate members. Expect **17:14 CET to 07:24 CET** the next day. **Targets** shows 57 rows for the Passenger, including mosaics. Switching to DWARF Mini Alt/Az gives 83. A group can replace several member rows. The number of rows and the total number of individual objects can differ.

## Checks and interpretation

On a clean copy of the revised source, Python 3.12 with warnings treated as errors passed 363 tests and 157 subtests. The packaged app passed all 11 release checks, including a simulated upgrade from the earlier 1.4.1 distribution. Counts below describe the same review. Some checks exercise the same functions, so their totals should be read separately.

| Check | What it establishes |
| --- | --- |
| `python3 -m pytest -q -rs` | Runs the maintained tests, including observing dates, balcony geometry, camera fields, calculations, planner comparisons, wrapper arguments, plotting, local links and the portable manual. |
| `python3 -S tests/run_tests.py` | Exercises 11 report cases using the standard library and system time-zone data. |
| `python3 -S tests/regression/test_frontend_consistency.py` | Compares the app and multi-night reports and checks seasonal samples against the single-night planner at civil, nautical and astronomical twilight. |
| `python3 -S -m tests.check_imaging_matrix` | Checks 14 instrument and mount combinations across seven strategies. The review covered 98 schedules, 1,413 bookings and 74,230 clearance samples, including clock transitions. |
| `python3 -m tests.check_exposure_reference` | Compares 13,824 cases and their whole-frame counts with Astropy's CCD equation. The largest relative SNR difference was below 5 × 10⁻¹⁶. See [exposure assumptions](EXPOSURE.md). |
| `node tests/photo_checks.js` | Exercises synthetic star matching, masks, projection and plate calibration. |
| [Mobile release checks](guide/README.md) | Two Python checks and nine browser tours test the local server, host launch paths, saved state, all six tabs, gestures, setup changes, retries, imaging and photo calibration. |
| [Guide verification](guide/README.md) | Checks 56 pages, all 53 illustrated lessons, 178 internal links and 65 bookmarks. The PDF uses the screenshots from the same passing run used to generate it. |

The full-year seasonal run sampled all 53 Thursdays of 2026. A monthly selection for December included the 31st. The seasonal output is a weekly comparison. Use the night planner for exact dates between samples.

## What still needs a device

Chromium and simulated host calls cannot confirm iOS window size, Safari handoff, the native photo picker or behavior after iOS suspends the host. The [device checklist](guide/README.md) covers those actions. Recheck real obstructions from each lens position. Detector response, filter throughput and sky brightness also need real measurements.

The maintained entry points are listed in the [quick start](user-guides/QUICK_START.md). [Archived scripts](../legacy/README.md) and old Kivy screens are historical references and fall outside these checks.
