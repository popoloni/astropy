# Separating astronomy from the command line

This part of the refactor moved astronomical calculations out of the original planner script. The [astronomy package](../../../astronomy/__init__.py) exposes shared functions, so the app and command-line planners can work with the same conventions.

| If you are checking… | Start here |
| --- | --- |
| Site wall time, timezone conversion or the evening date | [Time helpers](../../../astronomy/time_utils.py) |
| Sexagesimal input and coordinate conversions | [Coordinate helpers](../../../astronomy/coordinates.py) |
| Solar and lunar positions, altitude, azimuth or twilight | [Celestial calculations](../../../astronomy/celestial.py) |
| When the field clears the observing window | [Visibility](../../../astronomy/visibility.py) |

A position and a visible interval answer different questions. Check the [coordinate conventions](../../coordinate-system-fixes/README.md) first, then follow the interval into [selection and scheduling](PHASE4_SUMMARY.md).

The archive calls this work Phase 3. The [precision experiments](PHASE3_COMPLETE_SUMMARY.md) used the same label later.

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE3_SUMMARY.md)
