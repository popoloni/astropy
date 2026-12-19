# Moon phase and illumination

**First quarter** means the Moon is about a quarter of the way through its cycle. Roughly half of the visible disc is illuminated at that point. The same illuminated fraction occurs again at last quarter.

| Phase | Fraction through the cycle | Approximate illuminated disc |
| --- | --- | --- |
| New Moon | 0 | 0% |
| First quarter | 0.25 | 50% |
| Full Moon | 0.50 | 100% |
| Last quarter | 0.75 | 50% |

An earlier display could pair a full-Moon label with a value near 50% by treating the cycle fraction as brightness. The [current calculations](../../astronomy/celestial.py) keep two values separate. `calculate_moon_phase` uses the difference in lunar and solar longitude. `calculate_moon_illumination` uses the Sun–Moon–Earth geometry to estimate the illuminated fraction.

## What to check when planning

The [night summary](../../analysis/night_plan.py) uses the start of the observing window for its phase. A live reading later in the night can differ. The phase name covers an interval, so a first-quarter label and 55% illumination can be consistent.

Two targets on the same night can face different moonlight. Compare their angular distance from the Moon, the Moon’s altitude and their clear intervals. Read [how moonlight affects exposure](../MOON_SKY.md) and [how lunar rise and set work](../coordinate-system-fixes/MOON_CALCULATION_FIX_SUMMARY.md).

---

[Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/features/MOON_PHASE_CALCULATION_FIX.md)
