# Formatting a scheduled observation

The historical failure occurred after the planner had already produced a schedule. The reporting code tried to read a scheduled item using dictionary keys. The scheduler supplied a tuple, so the report could fail even when the chosen observations were valid.

## The schedule format

[Scheduling](../../../analysis/scheduling.py) and [reporting](../../../analysis/reporting.py) exchange entries in the order `(start, end, object)`. Keep the two times timezone-aware. An entry describes the allocated interval. A target’s total integration goal can be longer than the allocation, especially when work spans several nights.

When modifying `ReportGenerator` or the schedule formatter, check the empty schedule, a single slot and a partially completed target. For a clock change, compare elapsed time in UTC.

From the repository root with desktop test dependencies installed, run

```sh
python3 -m pytest -q tests/test_reporting_exposure.py tests/test_planning_precision.py
```

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE3_FIX_SUMMARY.md)
