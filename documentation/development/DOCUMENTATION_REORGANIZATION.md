# Development notes

For installation and observing instructions, start with the [quick start](../user-guides/QUICK_START.md). This directory explains earlier changes and points to their current implementations. Each page links to the original development record for historical details.

## Follow the code

| Topic | What changed |
| --- | --- |
| [Astronomy modules](phases/PHASE3_SUMMARY.md) | Time handling, celestial positions and visibility calculations were separated. |
| [Selection and scheduling](phases/PHASE4_SUMMARY.md) | Filtering, grouping and scheduling moved into the analysis package. |
| [Analysis checks](phases/PHASE4_COMPLETION_REPORT.md) | Compare eligible targets, scheduled blocks and report output independently. |
| [Plotting split](refactoring_plan.md) | Locate the [current plot modules](REFACTORING_COMPLETE_SUMMARY.md) and [SVG presets](REFACTORING_SUMMARY.md). |

## Precision experiments

The project used “Phase 3” for two different efforts. The astronomy module split above and the precision experiments below have separate histories.

- [Precision integration](PRECISION_INTEGRATION_PLAN.md)
- [Benchmark design](phases/PHASE3_IMPLEMENTATION_PLAN.md)
- [Experimental components](phases/PHASE3_COMPLETE_SUMMARY.md)

## Fixes worth remembering

- [Imports between configuration and utilities](phases/CIRCULAR_IMPORT_FIX_SUMMARY.md)
- [Schedule entries in reports](phases/PHASE3_FIX_SUMMARY.md)
- [Simulating a local time after midnight](phases/SIMULATION_FIX_SUMMARY.md)

For a practical comparison between the app and the scripts, see [target selection](../project/DSO_SELECTION_UNIFICATION_PLAN.md).

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/DOCUMENTATION_REORGANIZATION.md)
