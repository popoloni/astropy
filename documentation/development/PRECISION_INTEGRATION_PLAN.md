# How precision settings reach the planner

The original integration plan proposed replacing astronomy routines in stages. Some of those experiments are still optional modules. Use the actual call path when assessing whether a setting affects a result.

1. [Precision configuration](../../astronomy/precision/config.py) resolves the requested mode and the automatic setting.
2. [Celestial calculations](../../astronomy/celestial.py) select the applicable solar and sidereal routines. A twilight calculation depends on both the solar position and the rotation of the Earth.
3. [Visibility](../../astronomy/visibility.py) applies the opening and field of view to positions. A precise solar crossing alone cannot improve a measured balcony edge.
4. [Night planning](../../analysis/night_plan.py) combines the visible intervals with exposure and scheduling requirements.

## Before changing a default

Compare the same observer and UTC instants in both modes. Include nights with daylight saving changes and sites where the chosen solar angle has no crossing. Check numerical differences independently from execution time. Keep reference packages outside the mobile runtime.

See the [current mode guide](../features/HIGH_PRECISION_CALCULATIONS.md), the [benchmark design](phases/PHASE3_IMPLEMENTATION_PLAN.md) and [reference checks](../coordinate-system-fixes/COORDINATE_SYSTEM_VERIFICATION_COMPLETE.md).

---

[Development notes](../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/PRECISION_INTEGRATION_PLAN.md)
