# What the accuracy checks cover

The [twilight and position tests](../../tests/test_local_twilight.py) include saved reference values from Astropy. The checks run offline without installing an astronomy package on the phone. The table gives test thresholds for those examples. It does not predict the error of every observation.

| Quantity | Example coverage | Allowed difference |
| --- | --- | --- |
| Civil dusk and dawn | Cavriglia, evenings of 28 March, 21 June, 24 October and 17 December 2026, both precision modes | 30 seconds per crossing |
| Target altitude and azimuth | M31 and M42, including the small effect of refraction relative to the reference | 0.05° per coordinate |
| Topocentric lunar centre, without refraction | Four midnight UTC samples | 0.02° altitude and 0.03° azimuth |
| Lunar phase | Same four samples | 0.0001 of a cycle |

The two transition nights exercise Europe/Rome daylight saving changes. A phase difference of 0.0001 is a fraction of a full lunation, distinct from the percentage of illuminated disc.

## Interpreting a discrepancy

The [audit tests](../../tests/test_audit_regressions.py) cover additional cases including the Moon’s limb, illumination and proximity. A wall, atmospheric conditions, camera alignment and uncertain target sizes can affect actual visibility even with a correct sky position.

Older benchmarks in the archive used different methods and samples. They cannot establish a universal percentage accuracy or a fixed improvement from switching modes. [Run the current checks](COORDINATE_SYSTEM_VERIFICATION_COMPLETE.md) before comparing versions.

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md)
