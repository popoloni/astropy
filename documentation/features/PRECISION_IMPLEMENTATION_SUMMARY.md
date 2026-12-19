# Checking a precision change

The precision work introduced configurable calculation paths and independent reference checks. To assess a change, separate the calculated position, event search and final display.

1. **Position.** Compare like quantities at one UTC instant. A refracted altitude and a geometric reference will differ near the horizon.
2. **Crossing.** Check the solar angle at dusk and dawn, the direction of travel and the site’s UTC offsets. A small time step in the event search only describes the numerical resolution.
3. **Display.** Compare unrounded times before interpreting a one-minute label difference. Check elapsed duration in UTC, especially across a clock change.
4. **Planning.** Verify that the time window reaches the target list and schedule with the same site, mount and opening profile.

Run these checks from the repository root.

```sh
python3 -S -m unittest -q tests.test_local_twilight tests.test_input_precision tests.test_audit_regressions
```

See [the reference limits](../coordinate-system-fixes/COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md), [precision settings](HIGH_PRECISION_CALCULATIONS.md) and [the experimental components](../development/phases/PHASE3_COMPLETE_SUMMARY.md). The archive describes an earlier implementation and its original goals.

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/PRECISION_IMPLEMENTATION_SUMMARY.md)
