# Precision experiments and their limits

The precision project explored atmospheric corrections, caching and reference comparisons. These components are useful for experiments. Their presence in the repository does not establish that the phone uses every correction.

| Component | Purpose of the experiment |
| --- | --- |
| [Atmospheric models](../../../astronomy/precision/advanced_atmospheric.py) | Explore how local pressure, temperature and altitude affect refraction. |
| [Caching](../../../astronomy/precision/advanced_cache.py) | Reuse repeated calculations and limit retained data. |
| [Benchmarks](../../../astronomy/precision/benchmarks.py) | Compare execution times for controlled inputs. |
| [Validation](../../../astronomy/precision/validation.py) | Compare numerical outputs with reference values. |

For a specific result, check the [active astronomy functions](../../features/PRECISION_FUNCTIONS_INVENTORY.md) and [current reference tests](../../coordinate-system-fixes/COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md). The earlier completion report included timing and accuracy estimates from a particular development environment.

The [astronomy package split](PHASE3_SUMMARY.md) was a separate project with the same phase number.

---

[Development notes](../../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../../README.md) · [Quick start](../../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/phases/PHASE3_COMPLETE_SUMMARY.md)
