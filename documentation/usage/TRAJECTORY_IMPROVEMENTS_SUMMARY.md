# Troubleshooting a night chart

The earlier plotting work reduced label collisions and simplified the four-quarter view. The current [night chart](../../plots/night.py) uses the same target colours across several panels and splits long target lists into pages.

| What you see | What to check |
| --- | --- |
| A report appears without a window | Remove `--report-only`, check for eligible targets and use a graphical Matplotlib environment. A headless backend can render without showing a window. |
| A target name seems missing | Check the labels beside the time bars and the other pages. A group can replace its members in the list. |
| A path breaks near north | Azimuth wraps from 360° to 0°. Compare the continuous altitude curve and [azimuth convention](../coordinate-system-fixes/AZIMUTH_CALCULATION_FIX_SUMMARY.md). |
| The path is inside the opening but faint | The opening shows the raw limits. Check field corners, mount orientation, exclusions and the safety buffer. |
| The four panels span unexpected clock readings | Each panel covers one quarter of elapsed time. Check local time-zone changes and the actual dusk and dawn. |
| A clear window has no solid bar | Compare the available block with other bookings, setup time and the remaining integration. |

For the desktop example and legend, see [Reading a night chart](TRAJECTORY_IMPROVEMENTS.md). Regression examples are in the [night chart](../../tests/test_night_chart.py) and [wrap-around](../../tests/test_azimuth_wrap_plots.py) tests.

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/TRAJECTORY_IMPROVEMENTS_SUMMARY.md)
