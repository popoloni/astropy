# What was verified

This review covers **AstroScope 1.4.2**, built on [the consolidated planners](https://github.com/popoloni/astropy/commit/125de945d34bd0d7fc50925e7b026089b3533f0d). The reference evening is **17 December 2026 in Milano**. Use an unmodified checkout with no personal observing data to reproduce the sample. See [running the tests](../tests/README.md) for prerequisites and [the manual](guide/AstroScope_Guide.pdf) for screenshots.

## Check the same evening

```sh
python3 astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17
```

Open **Setup** in the app. Use the same equipment and date, civil twilight, one hour minimum visibility, multi-night integration and hidden duplicate members. Expect **17:14 CET to 07:24 CET** the next day. **Targets** shows 57 rows for the Passenger, including mosaics. Switching to DWARF Mini Alt/Az gives 83. A group can replace several member rows. The number of rows and the total number of individual objects can differ.

## Checks and interpretation

Python 3.12 passed **389 tests and 223 subtests** with warnings treated as errors and unrelated pytest plugins disabled. The mobile release suite covers **12 groups**. The checks overlap, so their totals should be read separately.

| Check | What it establishes |
| --- | --- |
| `python3 -m pytest -q -rs` | Runs the maintained tests, including observing dates, balcony geometry, camera fields, calculations, planner comparisons, wrapper arguments, plotting, local links and the portable manual. |
| `python3 -S tests/run_tests.py` | Exercises 11 report cases using the standard library and system time-zone data. |
| `python3 -S tests/regression/test_frontend_consistency.py` | Compares the app and multi-night reports and checks seasonal samples against the single-night planner at civil, nautical and astronomical twilight. |
| `python3 -S -m tests.check_imaging_matrix` | Checks 14 instrument and mount combinations across seven strategies. The review covered 98 schedules, 1,413 bookings and 74,230 clearance samples, including clock transitions. |
| `python3 -m tests.check_exposure_reference` | Compares 13,824 cases and their whole-frame counts with Astropy's CCD equation. The largest relative SNR difference was below 5 × 10⁻¹⁶. See [exposure assumptions](EXPOSURE.md). |
| `node tests/photo_checks.js` | Exercises synthetic star matching, masks, projection and plate calibration. |
| [Mobile release checks](guide/README.md) | Two Python groups and ten browser tours test the local server, host launch paths, saved state, all six tabs, gestures, setup changes, retries, imaging, photo calibration and observatory management. |
| [Guide verification](guide/README.md) | Checks 62 pages, all 59 illustrated lessons, 207 internal links and 72 bookmarks. The PDF uses the screenshots from the same passing run used to generate it. |

The previous full-year seasonal run sampled all 53 Thursdays of 2026. A monthly selection for December included the 31st. The seasonal output is a weekly comparison. Use the night planner for exact dates between samples.

## Upgrading and managing locations

A separate upgrade check used the published 1.4.1 ZIP in a temporary directory. It wrote two openings, an undo record, a filtered log, an edge check across a clock change, brightness, imaging settings and display choices using the old app. After copying both saved files into 1.4.2, the same setup returned the same 67 target results, Moon information and schedules. A second launch retained both the original position and a new position with a different opening and log.

To repeat the site checks, follow pages 56–61 of the [illustrated manual](guide/AstroScope_Guide.pdf). The release tests cover the following cases.

- Milano, Lozio and Cavriglia reject deletion through the interface and the local server. Renaming a default keeps its protection. Each location retains at least one balcony and each balcony retains at least one position.
- A new position keeps DWARF Mini Alt/Az, DWARF Mini EQ and Vespera Passenger measurements separate. Duplicating a position copies the settings without granting credit for prior exposures.
- A failed save, a stale revision, a removed position or a malformed import leaves existing history intact. Imports create new locations. The tests include duplicate JSON keys, invalid coordinates, unknown time zones and repeated names.
- A simulated GPS fix, denied permission and manual entry exercise the location form. A New York site shows both 01:00 EDT and 01:00 EST on the night starting 31 October 2026.

## What still needs a device

Chromium and simulated host calls cannot confirm GPS accuracy, location permission prompts, iOS window size, Safari handoff, the native photo picker or behavior after iOS suspends the host. The [device checklist](guide/README.md) covers those actions. Recheck real obstructions from each lens position. Detector response, filter throughput and sky brightness also need real measurements.

The maintained entry points are listed in the [quick start](user-guides/QUICK_START.md). [Archived scripts](../legacy/README.md) and old Kivy screens are historical references and fall outside these checks.
