# How to compare precision and run time

The original experiment proposed additional atmospheric models and caching. To evaluate an implementation now, measure calculation differences and run time separately.

## Check the calculation first

1. Save the exact inputs, including observer, UTC instant, object and refraction assumptions.
2. Run standard and high precision with those same inputs. Compare each result with an independent reference using the same definitions.
3. For azimuth, use the smaller angular separation across north. For elapsed time, compare UTC instants across daylight saving changes.
4. Repeat for a low target, a high target and an event close to the visibility limit. Check whether the difference changes the actual observing recommendation.

## Then time it

Measure the first calculation in a fresh process. Repeat with the same inputs to measure the effect of caching. Change date or observer and confirm the result follows the new inputs. Record hardware, interpreter, sample count and spread of timings. An old speed ratio is unsuitable as a phone performance guarantee.

See [the experimental modules](PHASE3_COMPLETE_SUMMARY.md), [precision settings](../../features/HIGH_PRECISION_CALCULATIONS.md) and [reference checks](../../coordinate-system-fixes/COORDINATE_SYSTEM_VERIFICATION_COMPLETE.md).

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE3_IMPLEMENTATION_PLAN.md)
