# Keeping map labels legible

The old desktop renderer experimented with scaling fonts according to the visible area and reducing the legend footprint. The SVG utility uses separate layouts for the grid and for one constellation. Choose the field and the layers before changing font sizes.

## Choose a layout

| Problem | Try this |
| --- | --- |
| The sky grid is too dense | Export a single constellation by code, such as `Ori`. |
| Constellation abbreviations cover objects | Add `--no-labels` to the grid export. |
| You need bright reference stars | Add `--show-star-names`. Faint stars can remain unlabelled. |
| Fitted shapes obscure the lines | Try `--no-ellipses` or hide the catalogue layer with `--no-dso`. |
| Text blurs when enlarged | Open the [source SVG](ULTRA_HIGH_DPI_SUMMARY.md) directly. |

## When changing the rendering code

Check [both presets](../development/REFACTORING_SUMMARY.md) at the intended size. Include a dense field and a constellation near the right ascension wrap. Verify that long labels stay within the drawing, line endpoints meet the stars and the map remains usable at a full-page scale.

See the [export commands](CONSTELLATION_VISUALIZER_GUIDE.md) or the [interactive observing app](../../mobile_app/README.md).

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/VISUALIZATION_IMPROVEMENTS.md)
