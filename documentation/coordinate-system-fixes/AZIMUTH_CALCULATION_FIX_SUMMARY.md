# Which way is east?

AstroScope measures azimuth clockwise from true north. North is 0°, east 90°, south 180° and west 270°. On a sky map viewed looking up, east can appear on the left. Compare compass labels before judging a chart by its screen orientation.

## A balcony that crosses north

An opening from 315° to 90° runs from northwest through north to east. Azimuths of 350° and 20° are inside. An azimuth of 270° is outside. Check both ends of a crossing window when editing a mask. The full camera frame can still touch an obstruction even if its centre clears the edge.

## Why the quadrant matters

Earlier calculations could put the target on the wrong side of the meridian. The current [horizontal transform](../../astronomy/celestial.py) uses the signed east and north components together. With latitude `φ`, declination `δ` and hour angle `H = local sidereal time − right ascension`, all in radians,

- `east = −cos(δ) sin(H)`
- `north = sin(δ) cos(φ) − cos(δ) cos(H) sin(φ)`
- `azimuth = degrees(atan2(east, north)) % 360`

At the zenith, azimuth is undefined. A rapid swing there can accompany a smooth altitude curve. For the north crossing, see the [visibility tests](../../tests/test_visibility_wrap_logic.py) and [plot tests](../../tests/test_azimuth_wrap_plots.py).

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/AZIMUTH_CALCULATION_FIX_SUMMARY.md)
