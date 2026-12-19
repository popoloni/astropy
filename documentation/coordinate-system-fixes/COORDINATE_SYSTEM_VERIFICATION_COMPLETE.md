# Recheck the coordinate calculations

Run the following from the repository root with Python 3 and timezone data for Europe/Rome. The first command disables third-party site packages and uses saved reference values.

```sh
python3 -S -m unittest -q tests.test_local_twilight tests.test_audit_regressions tests.test_input_precision tests.test_visibility_wrap_logic
```

For the shared night planner and mosaic integration, use a desktop environment with the project’s test dependencies installed.

```sh
python3 -m pytest -q tests/test_ios_night_plan.py tests/test_night_mosaics.py
```

## If a check fails

Record the failing test name and the actual and expected values. Check the observer, evening date and UTC offset. For the Moon, distinguish the topocentric centre from the upper limb. For targets, match the reference epoch and refraction setting. See [the comparison limits](COMPREHENSIVE_ACCURACY_ASSESSMENT_SUMMARY.md).

The original report described a single development run. A passing run today covers the listed examples only. It cannot verify the phone’s clock, site data or measured wall positions.

---

[Coordinate notes](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/coordinate-system-fixes/COORDINATE_SYSTEM_VERIFICATION_COMPLETE.md)
