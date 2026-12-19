# Checking the analysis package after a change

The original completion report counted moved functions and files. A more useful check for an observer is whether a common set of inputs still produces a consistent shortlist, schedule and report.

1. Choose one site, evening, instrument, mount, twilight and minimum visible duration. Use the same progress log for both runs.
2. Compare the target identifiers and visible intervals. When grouping is enabled, inspect the members before treating a missing individual target as an error.
3. Compare the exposure goal with the time remaining. A multi-night plan may allocate only part of the goal.
4. Check the start and end of each slot against a clear interval. Check that the schedule has no overlaps and the report gives the same allocation.

Use the desktop test environment from the repository root.

```sh
python3 -m pytest -q tests/test_ios_night_plan.py tests/test_night_mosaics.py tests/test_planning_precision.py tests/test_reporting_exposure.py
```

See the [analysis module map](PHASE4_SUMMARY.md) and the [comparison guide](../../project/DSO_SELECTION_UNIFICATION_PLAN.md).

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE4_COMPLETION_REPORT.md)
