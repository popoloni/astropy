# How to check sky positions

These notes explain past calculation errors and show how to check the current planner. The archived reports at the bottom of each page describe earlier code. Use the linked tests for the accuracy limits actually checked today.

## Start with the symptom

| What looks wrong | Where to look |
| --- | --- |
| The sky seems hours out of step | [Local time, site and observer](CELESTIAL_ALTAZ_FIX_SUMMARY.md) |
| East and west appear reversed, or a window crosses north | [Compass convention](AZIMUTH_CALCULATION_FIX_SUMMARY.md) |
| A particular star or nebula is misplaced | [Catalogue units and epoch](DSO_COORDINATE_SYSTEM_FIX_SUMMARY.md) |
| The Moon sets while its centre is still marked below the horizon | [Lunar position and the visible limb](MOON_CALCULATION_FIX_SUMMARY.md) |
| A target is inside the opening but missing from a plan | [Position and visibility](COORDINATE_SYSTEM_FIXES_SUMMARY.md) |

## Verify a result

1. [Collect the inputs for a comparison](CURRENT_ASTRONOMY_STATUS_SUMMARY.md).
2. [Run the regression checks](COORDINATE_SYSTEM_VERIFICATION_COMPLETE.md).
3. [Read the reference tolerances](COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md).

See also [twilight](../features/CONFIGURABLE_TWILIGHT_SYSTEM.md), [precision settings](../features/HIGH_PRECISION_CALCULATIONS.md) and [moonlight](../MOON_SKY.md).

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/README.md)
