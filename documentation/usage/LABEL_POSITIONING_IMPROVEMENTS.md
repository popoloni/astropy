# Identifying a crowded trajectory

In the current desktop night chart, find the target’s name beside its time bar. Follow the same colour into the altitude curve and the azimuth plot. Use **Previous** or **Next** if the target is on another page. Colours are reused from page to page.

When two paths overlap, try the [four-quarter view](TRAJECTORY_IMPROVEMENTS.md) or narrow the report to an individual target with `--object M33`. A single-object filter runs before mosaic grouping, so remove it when checking a group.

## Why older plots look different

Previous trajectory plots placed labels beside paths. Their placement algorithm favoured straight sections away from endpoints, reserved space for hour markers and other labels, and tried alternative offsets when a label collided. Crowded fields could still be ambiguous.

The [night chart](../../plots/night.py) uses a shared row of names and time bars to keep the curve area readable. The [trajectory helpers](../../plots/trajectory/) retain the earlier approach for other plots. The historical spacing and transparency values apply to those older experiments.

---

[Legacy scripts](../usage/LEGACY_SCRIPTS.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/usage/LABEL_POSITIONING_IMPROVEMENTS.md)
