# Run a planner with a shortcut

The [wrappers folder](../../wrappers/README.md) in the full repository contains scripts that choose common options for you. The lightweight iOS package has its own [interactive launcher](../../mobile_app/README.md). Use the full repository for these examples. The planner shortcuts accept the same date, location and instrument options as the scripts they call.

From the project root, run

```sh
python3 wrappers/run_report_only.py --date 2026-12-17 --location milano --scope vespera_passenger
python3 wrappers/run_telescope_analysis.py list
```

## Which shortcut should I use?

| Script in `wrappers/` | Purpose |
| --- | --- |
| `run_report_only.py` | Single-night text report |
| `run_with_plots.py` | Single-night report and charts |
| `run_quarters.py` | Four sky panels covering the same night |
| `run_quarters_report.py` | Text report only. The quarter option changes the chart, so the text is unchanged. |
| `run_longest_duration.py` | Chart the strategy favouring long visibility |
| `run_max_objects.py` | Chart the strategy favouring early finishes |
| `run_optimal_snr.py` | Chart the strategy favouring signal accumulation |
| `run_mosaic_analysis.py` | Single-night planner with grouping and the mosaic scheduling strategy |
| `run_mosaic_plots.py` | Multi-night planner, including eligible groups and partial projects |
| `run_telescope_analysis.py` | Instrument information and comparative estimates, separate from the nightly exposure model |

To choose an exact date, site and telescope, you can always run the underlying planner directly. For a DWARF Mini in EQ mode, try

```sh
python3 astromultinightplanner.py --date 2026-12-17 --location milano --scope dwarf_mini --mount eq --quarters
```

Use [desktop setup](QUICK_START.md) for plotting dependencies. An empty schedule can mean that no complete exposure fits the selected strategy. Check **Best imaging window** in the multi-night report for possible partial integrations. See [planning a session](../SESSION_PLANNING_GUIDE.md).
