# Sun, Moon and clock checks

These desktop tests compare the planner with Astropy using the same observing site and instant. The app runs with its own calculation code. To see the measurements, install the [desktop test packages](README.md#run-the-desktop-tests) and run this command from the project folder.

```sh
python3 -m pytest -q -s tests/test_astronomy_accuracy.py
```

## Sample measurements

A run with Astropy 8.0.3 used the repository’s calculation settings for Cavriglia, Italy. The three instants were 15 January and 15 July 2024 at 12:00 UTC, and 17 June 2025 at 14:30 UTC.

| Quantity | Largest observed difference, rounded | Test requires less than |
| --- | ---: | ---: |
| Julian date | 0.000 seconds at displayed precision | 0.0864 seconds |
| Sun position | 0.004° | 0.1° |
| Moon position | 0.002° | 0.02° |

The position differences measure the angle between two directions as seen from the observer. The comparison uses geometric positions with atmospheric refraction disabled. A displayed apparent altitude can differ, especially near the horizon. Three instants provide a regression check. They cannot establish a maximum error for every date and site.

## Local time and visibility

The same test file also covers the evenings of 28 March, 21 June, 24 October and 17 December 2026. The March and October nights include Italy’s clock changes.

- **Civil twilight.** At both Cavriglia and Milano, the reference Sun must cross −6° within 15 seconds of the computed dusk and dawn, with dawn on the next local date.
- **After midnight.** M39, M31, M81 and M51 each enter a sample opening at Cavriglia after midnight on their respective nights. The predicted entry time and elapsed visibility duration must each agree with the reference within five seconds. The autumn case spans the repeated hour.

The reference uses the Earth-orientation data bundled with Astropy. Results may change slightly with reference data or site settings. The older `astronomy_accuracy_report.json` is a historical snapshot. Run the tests above to check your working copy.

[All checks](README.md) · [Stars and deep-sky objects](DSO_PRECISION_ACCURACY_SUMMARY.md)
