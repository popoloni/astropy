# Why plotting was separated from planning

The original plan aimed to let a report run on a machine without a graphical display and to reuse calculations between charts. Today the night planner can produce a text report independently of the desktop figure. The mobile app draws its own interactive views.

## Check the separation

From the repository root, run a small example with third-party site packages disabled.

```sh
python3 -S astromultinightplanner.py --report-only --location milano --scope vespera_passenger --mount altaz --date 2026-10-24 --twilight nautical --object M33
```

On a desktop with plotting dependencies installed, repeat the command without `-S` and `--report-only`. Compare the evening date, dusk and dawn, target and visible intervals. The autumn clock change makes this a useful check of local time labels. In the app, match the same observing settings before comparing the chart.

## Maintaining the split

Keep catalogue filtering, exposure estimates and schedule decisions in the shared analysis code. Renderers should consume the results and format the display. See the [current file map](REFACTORING_COMPLETE_SUMMARY.md) and [trajectory guide](../usage/TRAJECTORY_IMPROVEMENTS.md).

---

[Development notes](../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/refactoring_plan.md)
