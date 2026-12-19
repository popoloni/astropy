# Star and deep-sky position checks

A deep-sky object (DSO) is a target such as a nebula, galaxy or star cluster. AstroScope converts catalog coordinates into altitude and azimuth for the observing site and time. The desktop tests compare these directions with Astropy. They also check coordinate parsing and print a separate comparison of calculation modes.

Install the [desktop test packages](README.md#run-the-desktop-tests), then run this command in the project folder.

```sh
python3 -m pytest -q -s tests/test_astronomy_dso_precision.py
```

## What the results mean

The sample below used Cavriglia, Italy, with Astropy 8.0.3. An arcminute is 1/60 of a degree. The table shows the angular separation between each pair of calculated directions.

| Sample | Comparisons | Mean difference | Largest difference | Test requires less than |
| --- | ---: | ---: | ---: | ---: |
| Six deep-sky objects at three instants | 18 | 1.5′ | 7.5′ | 60′ |
| Stars in Orion, Ursa Major and Cassiopeia | 18 | 2.7′ | 27.5′ | 30′ |

The six targets were M1, M42, M97, M33, M106 and M37. Each was checked at 22:00 UTC on 15 January, 15 April and 15 July 2024. The star sample used 15 April at 22:00 UTC. Some test objects were below the horizon to exercise the coordinate conversion.

## Why the largest difference is near the horizon

The planner includes an estimate of atmospheric refraction in apparent stellar altitude. This reference comparison uses Astropy’s geometric altitude in vacuum. Near the horizon the two can differ significantly. Betelgeuse was close to the horizon in the star sample and accounted for the largest difference. These figures include that difference in conventions and do not predict your telescope’s pointing accuracy.

For a balcony opening, use a measured clearance margin and check the whole sensor field against the edges. The [app manual](../documentation/guide/AstroScope_Guide.pdf) explains the opening and edge checks. The [after-midnight tests](ASTRONOMY_ACCURACY_SUMMARY.md#local-time-and-visibility) compare apparent altitude with apparent altitude for specific visibility crossings.

The separate calculation-mode comparison prints diagnostic values in equatorial coordinates. Its output is outside the altitude and azimuth statistics above. The older `dso_precision_accuracy_report.json` is a historical snapshot. Re-run the tests to check your own settings.

[All checks](README.md) · [Sun, Moon and clock changes](ASTRONOMY_ACCURACY_SUMMARY.md)
