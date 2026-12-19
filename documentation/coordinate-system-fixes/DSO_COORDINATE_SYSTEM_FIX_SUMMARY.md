# Right ascension, declination and catalogue epoch

The old deep-sky object bug came from mixing angular units. An hour of right ascension equals 15°. Converting twice or skipping the conversion can move the object into a different part of the sky.

| Interface | Right ascension | Declination |
| --- | --- | --- |
| [JSON catalogue reader](../../catalogs/json_catalog.py) | Degrees in the catalogue | Signed degrees |
| [CelestialObject constructor](../../models/celestial_objects.py) | Hours | Signed degrees |
| Internal trigonometry | Radians | Radians |

## Check an imported object

- IC 361 provides a historical example. Its catalogue position of 04h 18m 55.5s, +58° 15′ 09″ corresponds to approximately 64.73125°, +58.2525°. Divide the RA in degrees by 15 when passing it to a constructor that expects hours.
- Preserve the sign on the whole declination. A value of −00° 12′ 36″ is −0.21° even though the degrees field is zero.
- Compare like epochs. The [position calculation](../../astronomy/celestial.py) updates J2000 coordinates for the observing date, with approximate precession, aberration and nutation and proper motion where available. A catalogue label can differ slightly from a position of date.

For a reproducible check, see [input precision tests](../../tests/test_input_precision.py) and [reference positions](../../tests/test_local_twilight.py).

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/DSO_COORDINATE_SYSTEM_FIX_SUMMARY.md)
