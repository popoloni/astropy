# Reading star sizes in a crowded field

The earlier raster maps used different minimum marker sizes for normal and bright stars. Large symbols made it hard to distinguish nearby stars, so later experiments reduced minimum sizes and moved the legend away from crowded areas.

The current [SVG presets](../development/REFACTORING_SUMMARY.md) choose sizes for the entire grid or one constellation. Stars are drawn with a minimum visible symbol size. A larger symbol suggests a brighter star. It does not show the star’s physical diameter or predict saturation in a camera exposure.

## Make the pattern easier to see

Export one constellation with only its line pattern and bright star names.

```sh
python3 utilities/show_all_constellations.py Ori --no-dso --show-star-names --no-live --output orion-stars.svg
```

Compare it with an [export containing all layers](CONSTELLATION_VISUALIZER_GUIDE.md). If a new star-size setting is being tested, check that each marker still meets its connecting lines and label. Zooming an SVG scales the whole drawing, including label spacing.

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/MICRO_SIZING_FINAL.md)
