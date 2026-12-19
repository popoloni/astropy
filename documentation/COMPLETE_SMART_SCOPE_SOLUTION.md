# Match telescope settings between the planner and scripts

The app shows descriptive names. The scripts use IDs from [scope_data.json](../scope_data.json). Set the **mount** explicitly when comparing two plans. The same telescope can allow a different frame length or mosaic mode on an equatorial mount.

[Choose a telescope](SMART_SCOPE_SOLUTION.md) · [Sensors, fields and sources](INSTRUMENTS.md) · [Illustrated app manual (PDF)](guide/AstroScope_Guide.pdf)

## Profile reference

The numbers are planning caps in seconds per light frame. A dash means the mount is unavailable for that profile. The controller may offer fewer options.

| Setup name | Telescope ID | `altaz` | `eq` | Automatic mosaic |
| --- | --- | ---: | ---: | --- |
| Vespera Passenger | `vespera_passenger` | 15 | — | Alt/Az |
| Vespera I | `vespera_1` | 15 | — | Alt/Az |
| Vespera II | `vespera_2` | 15 | — | Alt/Az |
| Vespera Pro | `vespera_pro` | 25 | — | Alt/Az |
| Seestar S50 | `seestar_s50` | 30 | 60 | Both |
| Seestar S30 | `seestar_s30` | 30 | 60 | Both |
| Dwarf II | `dwarf_2` | 15 | 15 | Disabled |
| Dwarf 3 | `dwarf_3` | 15 | 120 | EQ only |
| Dwarf Mini | `dwarf_mini` | 15 | 180 | EQ only |

## Compare a report with the phone

From the repository root, run a fixed evening through [astromultinightplanner.py](../astromultinightplanner.py).

```sh
python3 -S astromultinightplanner.py --report-only --date 2026-12-17 --location milano --scope vespera_passenger --mount altaz --twilight civil --threshold 1 --schedule best_imaging_window
```

Look for Milano, Vespera Passenger, Sony IMX585, 2.4° × 1.8° and an observing window of **17:14 to 07:24 CET**. Use the [same evening in the app](MOBILE_APP_SOLUTION.md). Check the report before comparing row counts. A list that groups mosaic members can have fewer selectable rows than visible objects.

To compare results from a personal setup, use matching catalogues, `config.json`, equipment IDs, tripod position and [observatory data](mobile-app/SETUP_GUIDE.md). A fresh checkout has no record of your measured opening, filter choices or previous exposures.

## Check a circular target in Python

From the repository root, start `python3 -S` and try this example. The comparison helper accepts a **diameter in arcminutes**.

```python
from analysis.telescope_analysis import calculate_fov_compatibility, calculate_pixel_scale

for mount in ("altaz", "eq"):
    fits = calculate_fov_compatibility("dwarf_mini", 90, use_mosaic=True, mount=mount)
    print(mount, fits)
print(round(calculate_pixel_scale("dwarf_mini"), 2))
```

A 90′ circle spans 1.5°. It exceeds the Mini's shorter native axis of 1.201°. Expect `altaz False`, `eq True` and a nominal scale of **3.99 arcseconds per pixel**. Setting `use_mosaic=False` gives a negative result for both mounts.

This quick comparison checks the shorter side of the native field and, when allowed, the mosaic preset. Use the [exposure and panel calculation](EXPOSURE.md) for rectangular targets, overlap and panel counts. Check the opening and field rotation separately.

## Maintain the instrument data

- The shared planner reads the root [instrument file](../scope_data.json). The [second copy](../mobile_app/scope_data.json) supports older demos. Keep both in step when maintaining the repository. The portable ZIP needs only the root copy.
- [Camera controls](../config/exposure.py) define filter choices, gain limits and reference values. The [comparison helpers](../analysis/telescope_analysis.py) and the older [ScopeManager](../mobile_app/utils/smart_scopes.py) do not change the active observing setup. Generic ISO estimates do not translate directly into instrument gain.
- After editing the catalogue, run `python3 -S -m unittest tests.test_instruments`. For broader coverage, follow the [imaging and browser checks](guide/README.md) for all 14 telescope and mount combinations.
