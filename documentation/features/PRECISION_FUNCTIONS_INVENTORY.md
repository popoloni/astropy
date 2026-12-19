# Astronomy functions and units

Use these interfaces when checking a result or adding a script. They are defined in [astronomy/celestial.py](../../astronomy/celestial.py). Supply timezone-aware datetimes so an observation refers to a single instant.

| Function | Inputs to check | Result |
| --- | --- | --- |
| `calculate_lst(dt, observer_lon)` | Longitude in radians, positive east | Local sidereal time in radians |
| `calculate_sun_position(dt)` | Active observer | Geometric solar altitude and azimuth in degrees |
| `calculate_altaz(obj, dt)` | [Catalogue object](../coordinate-system-fixes/DSO_COORDINATE_SYSTEM_FIX_SUMMARY.md) and active observer | Apparent target altitude and azimuth in degrees |
| `calculate_moon_position(dt)` | Active observer, optional `refraction=False` | Topocentric lunar centre, altitude and azimuth in degrees |
| `moon_upper_limb_altitude(dt)` | Active observer | Upper edge with conventional horizon correction, in degrees |
| `calculate_moon_phase(dt)` | Instant | Fraction through the lunar cycle |
| `calculate_moon_illumination(dt)` | Instant | Fraction of the visible disc illuminated |
| `find_configured_twilight(date)` | Local evening date and configured twilight | Site-local dusk and following dawn |
| `find_twilight(dt, observer_lat, observer_lon, ...)` | Local solar date, latitude and longitude in radians, event and twilight type | One UTC crossing on that solar day |

## Common mistakes

- Use `find_configured_twilight` for an observing night. A separate morning event requested from `find_twilight` uses the morning of the supplied day.
- The [observer constructor](../../models/celestial_objects.py) accepts degrees. Its stored latitude and longitude are already in radians.
- The [time helpers](../../astronomy/time_utils.py) distinguish local wall time from UTC. Convert time zones once, then compare actual instants.
- Use the optional `precision_mode` only on functions that expose it. See [the mode guide](HIGH_PRECISION_CALCULATIONS.md).

The original inventory lists experimental and planned functions as well. Check the linked implementation before basing a new script on those names.

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/PRECISION_FUNCTIONS_INVENTORY.md)
