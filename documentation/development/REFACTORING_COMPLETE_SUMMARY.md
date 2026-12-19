# Where the plots are drawn

The plotting refactor separated chart generation from scheduling and catalogue processing. Use this map when a chart disagrees with a report.

| Output | Starting point |
| --- | --- |
| Desktop night plan, time bars, altitude and track | [plots/night.py](../../plots/night.py) |
| Shared plotting infrastructure | [plots/base.py](../../plots/base.py) |
| Other desktop views | [Trajectory](../../plots/trajectory/), [mosaic](../../plots/mosaic/), [visibility](../../plots/visibility/) and [weekly](../../plots/weekly/) |
| Static constellation maps | [Constellation renderers](../../plots/constellation/) |
| App sky map and target charts | [sky.js](../../mobile_app/sky.js) and [charts.js](../../mobile_app/charts.js) |

## Trace a discrepancy

Compare the numerical result in the [shared night plan](../../analysis/night_plan.py) first. If the time or direction is already incorrect there, start with the inputs and astronomy calculations. If the data agree and only the picture differs, check the appropriate renderer’s clock labels, azimuth wrapping and field orientation.

The original completion report refers to an earlier directory layout. See the [plotting overview](../../plots/README.md) for current usage.

---

[Development notes](../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/REFACTORING_COMPLETE_SUMMARY.md)
