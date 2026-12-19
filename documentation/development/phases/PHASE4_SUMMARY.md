# Where targets are selected and scheduled

The analysis refactor separated the decision to include a target from the decision to assign it a time slot. When a target appears on a list but has no scheduled exposure, trace the steps below.

| Question | Relevant code |
| --- | --- |
| Which inputs and intervals did the shared night planner use? | [Night plan](../../../analysis/night_plan.py) |
| What filters and ranking rules apply? | [Filtering](../../../analysis/filtering.py) and [object selection](../../../analysis/object_selection.py) |
| Which objects can be grouped? | [Mosaic analysis](../../../analysis/mosaic_analysis.py) |
| How much integration is required? | [Imaging](../../../analysis/imaging.py) |
| How are competing slots assigned? | [Scheduling](../../../analysis/scheduling.py) and [strategy names](../../../models/enums.py) |
| What do the allocated times mean? | [Reporting](../../../analysis/reporting.py) |

A sort order changes how an observer browses results. A scheduling strategy changes how the planner assigns available time. They can produce different orders even for the same candidates.

See [how to check the result](PHASE4_COMPLETION_REPORT.md).

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE4_SUMMARY.md)
