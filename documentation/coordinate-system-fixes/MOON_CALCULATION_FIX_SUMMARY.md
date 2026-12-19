# Why the Moon’s centre, rise time and brightness differ

The early lunar calculation had problems with coefficient units and the rotation from ecliptic to equatorial coordinates. The [current lunar routines](../../astronomy/celestial.py) use periodic terms for longitude, latitude and distance and account for the observer’s location through parallax.

## Choose the right quantity

| Question | What to compare |
| --- | --- |
| Where is the centre? | For an unrefracted topocentric comparison, use `calculate_moon_position(dt, refraction=False)`. |
| When does the last edge set? | `moon_upper_limb_altitude` includes the angular semidiameter and a conventional 34′ horizon refraction allowance. The centre can be below 0° at the event. |
| How far through the monthly cycle? | [Phase](../features/MOON_PHASE_CALCULATION_FIX.md) tracks the Sun–Moon longitude difference. |
| How bright will the image background be? | The [moonlight model](../MOON_SKY.md) estimates an exposure penalty separately from the proximity warning. |

The [night plan](../../analysis/night_plan.py) limits the displayed events to the night window. A missing moonrise can mean the Moon was already up at dusk. Local buildings may hide it before the calculated horizon crossing.

Check the [lunar samples and tolerances](COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md) before interpreting a difference.

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/MOON_CALCULATION_FIX_SUMMARY.md)
