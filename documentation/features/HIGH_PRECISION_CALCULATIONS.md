# What the precision modes change

The planner includes two calculation paths for selected solar and sidereal functions. For ordinary planning, keep the supplied settings. When a displayed time seems wrong by an hour, check the site, date and time zone before investigating numerical precision.

| Mode | Behaviour |
| --- | --- |
| `auto` | Reads `precision.use_high_precision` from [config.json](../../config.json), which ships as `false`. |
| `standard` | Requests the standard calculation. |
| `high` | Requests the alternative precision implementation where available. |

The mode applies to functions that support it, such as `calculate_sun_position` and `calculate_lst`. Twilight depends on the calculated position of the Sun. The Moon has its own position routine. A mode change does not replace the camera model, weather assumptions or the measured balcony opening.

## Compare the same observation

Run this example from the project root using the configured observer. It prints the geometric solar altitude and azimuth in degrees.

```python
from datetime import datetime, timezone
from astronomy.celestial import calculate_sun_position

instant = datetime(2026, 12, 17, 16, 15, tzinfo=timezone.utc)
for mode in ("standard", "high"):
    altitude, azimuth = calculate_sun_position(instant, precision_mode=mode)
    print(mode, round(altitude, 5), round(azimuth, 5))
```

A difference between implementations alone cannot establish which one is closer to an independent reference. The [saved comparisons](../coordinate-system-fixes/COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md) specify the quantities and tolerances used for regression checks. Their coverage is narrower than the predictions in earlier design notes.

See the [function reference](PRECISION_FUNCTIONS_INVENTORY.md) or [implementation notes](PRECISION_IMPLEMENTATION_SUMMARY.md).

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/HIGH_PRECISION_CALCULATIONS.md)
