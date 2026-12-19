# Why importing the mosaic utilities used to fail

The old mosaic analysis utility imported the main planner while the planner was loading its helpers. Python could then see a partially initialized module. Which import failed depended on which entry point started first.

## Current structure

- [The mosaic utility](../../../utilities/analyze_mosaic_groups.py) imports the functions it needs from their owning modules.
- [Configuration](../../../config/settings.py) defers loading mosaic helpers where necessary.
- [The plots package](../../../plots/__init__.py) can defer loading individual plotters. A text report should be usable without importing the desktop plotting stack.

When adding a shared calculation, place it in a library module. Keep command-line parsing and execution in the entry point.

## A quick check

Use a fresh Python process for each command from the project root. Successfully importing a module after another test has already imported it can hide an import cycle.

```sh
python3 -S astronightplanner.py --help
python3 -S astromultinightplanner.py --help
```

Then run the [headless report example](../refactoring_plan.md) to check calculation and formatting as well.

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/CIRCULAR_IMPORT_FIX_SUMMARY.md)
