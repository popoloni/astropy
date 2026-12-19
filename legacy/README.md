# Archived scripts

These files preserve earlier implementations for reference. Use the [current planners](../README.md) for observing. Some snapshots expect old configuration keys, older time-zone handling or imports that have since moved. A snapshot can print a report using outdated calculations even if it starts successfully.

| Archived files | Current replacement |
| --- | --- |
| `astronightplanner_legacy.py`, `astropy_legacy.py`, `astropy_monolithic.py` | [Single-night planner](../astronightplanner.py) |
| `astropy_backup_phase2.py`, `astropy_backup_before_phase5.py`, `astropy_experimental.py` | [Single-night planner](../astronightplanner.py) or [multi-night planner](../astromultinightplanner.py) |
| `astroseasonplanner_legacy.py` | [Seasonal planner](../astroseasonplanner.py) |
| `plot_mosaic_trajectories.py` | [Mosaic shortcut](../wrappers/run_mosaic_analysis.py) |
| `constellation_visualizer_legacy.py` | [Constellation chart](../utilities/constellation_visualizer.py) |
| `show_all_constellations_legacy.py` | [Constellation SVG export](../utilities/show_all_constellations.py) |

See [how to replace an old command](../documentation/usage/LEGACY_SCRIPTS.md) for tested examples. Keep your current `config.json` and saved observations in the main project folder.
