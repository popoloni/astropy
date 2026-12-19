# Comparing target lists in the app and scripts

AstroScope and both night planners call [build_night_plan](../../analysis/night_plan.py). The original project proposal compared several separate selection routines. The shared calculation now supports different choices about grouping, completion and scheduling. Align those choices before comparing results.

## Reproduce an evening

Run this from the repository root. It requests a single dusk-to-dawn report and allows integration to continue on later nights.

```sh
python3 -S astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-12-17 --twilight civil --threshold 1
```

In [AstroScope](../guide/AstroScope_Guide.pdf), choose **Milano**, **Vespera Passenger**, **Alt/Az** and the evening of **17 December 2026**. Set civil twilight and a one-hour minimum. Enable multi-night integration and hide duplicate mosaic members. Apply the update. Clear any target search and choose the whole night before comparing the target list and report.

Compare the local dusk and dawn first. For the shipped site these are approximately 17:14 CET and 07:24 CET the next morning. Then compare a named object, its visible intervals and the remaining integration. Differences in sort order alone do not change eligibility.

## Match the entry point

| Entry point | What it selects |
| --- | --- |
| [AstroScope](../../mobile_app/README.md) | Starts with the app defaults on first use and can restore saved choices on later launches. |
| [astronightplanner.py](../../astronightplanner.py) | Plans one night for complete integrations. Add `--mosaic` for group analysis and `--no-duplicates` to hide individual members. |
| [astromultinightplanner.py](../../astromultinightplanner.py) | Plans one night with groups enabled, duplicate members hidden and partial integrations allowed. Use `--single-night` to require completion, or `--show-members` to keep individual members. |
| [astroseasonplanner.py](../../astroseasonplanner.py) | Surveys a longer period. Compare the same dates and assumptions before drawing conclusions from a seasonal summary. |

Run `python3 astronightplanner.py --list-observatories` and use the `--location` and `--position` pair for your balcony. Match the scope and mount explicitly. The shipped scripts default to Cavriglia and Dwarf Mini in Alt/Az. The app starts with Milano and Vespera Passenger in Alt/Az on a fresh installation.

## If one target is missing

1. **Catalogue.** A command-line `--object` or `--type` filter restricts the input before grouping. To reproduce a multi-object group, leave both filters off. App search narrows the displayed results after calculation.
2. **Site and setup.** [Session configuration](../../config/session.py) combines the selected site, tripod position, scope and mount with saved data from `observatory.json`. A phone and a desktop can have different balcony measurements, Bortle values and accepted exposures. Compare the [opening](../BALCONY.md) and [exposure settings](../EXPOSURE.md).
3. **Visibility.** [Visibility calculations](../../astronomy/visibility.py) can return several intervals. The minimum visible duration and a long enough continuous block are separate checks. Edge times are numerical estimates. The measured obstructions and actual pointing accuracy limit how closely they predict a photograph.
4. **Grouping.** [Mosaic selection](../../analysis/mosaic_analysis.py) checks compatible fields, common intervals and the camera sweep. Existing integration on an individual target can keep it out of a new group. See [the group example](../features/RECENT_UPDATES.md).
5. **Completion.** A target can need more time than one clear block. Compare the remaining goal, frame duration and the multi-night setting. Log dates after the selected evening do not count toward that plan.
6. **Scheduling.** The [scheduler](../../analysis/scheduling.py) resolves competing time slots and setup time. A visible object can lose its slot to another target. Match the strategy before comparing scheduled times.

## Regression checks

The [app and CLI tests](../../tests/test_ios_night_plan.py) check the shared result. [Mosaic tests](../../tests/test_night_mosaics.py) and [setup change tests](../../tests/test_setup_changes.py) cover differences caused by grouping and configuration. See the [verification commands](../development/phases/PHASE4_COMPLETION_REPORT.md) for a focused run.

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/project/DSO_SELECTION_UNIFICATION_PLAN.md)
