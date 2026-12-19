# Converting coordinates to altitude and azimuth

When two tools disagree, first compare the observing site and the instant in UTC. For example, 19:45 CET in Milano on 17 December 2026 is 18:45 UTC. In daylight saving time the offset is two hours. Passing the local clock reading as UTC shifts the sky.

## Inputs used today

- [Observer](../../models/celestial_objects.py) accepts latitude and longitude in degrees and elevation in metres. Longitudes east of Greenwich are positive. The observer stores angular coordinates in radians.
- [Time helpers](../../astronomy/time_utils.py) distinguish site wall time from ephemeris time. Use timezone-aware datetimes. `as_utc` treats a naive ephemeris value as UTC. Localize a site clock reading before calling the astronomy routines.
- [calculate_altaz](../../astronomy/celestial.py) uses the configured observer. When comparing scripts, check that they actually loaded the same site.

## The earlier error

The old transformation mixed coordinate conventions. The horizontal calculation now derives the altitude from the vertical component, clamped to the domain of arcsine, and computes [azimuth](AZIMUTH_CALCULATION_FIX_SUMMARY.md) from both horizontal components.

Apparent target altitude includes an approximate correction for atmospheric refraction near and above the horizon. Twilight uses the geometric solar centre. Compare like quantities, particularly near the horizon where refraction is uncertain.

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/CELESTIAL_ALTAZ_FIX_SUMMARY.md)
