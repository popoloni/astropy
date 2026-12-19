# Image resolution and zoom

Early versions generated very large bitmap charts so that fine lines survived zooming on a tablet. Large bitmaps require more memory and can make panning slow. The [current map utility](CONSTELLATION_VISUALIZER_GUIDE.md) writes scalable SVG drawings.

## Viewing or sharing a map

- **On screen**, open the original SVG in a browser and zoom there. Enlarging a screenshot will reveal its individual pixels.
- **In a document**, insert the SVG directly when the editor accepts it. Preserve its aspect ratio.
- **For bitmap-only software**, export a copy at the final size. For example, a 6-inch print at 300 pixels per inch needs about 1,800 pixels across. Keep the SVG as the source for future sizes.

The grid uses a 1,440 × 720 coordinate space. A single constellation uses 800 × 600. Those dimensions define the drawing’s proportions. They do not impose a maximum display resolution. The old device-specific DPI presets belong to the historical implementation.

For crowded labels, [use fewer layers or a smaller field](VISUALIZATION_IMPROVEMENTS.md).

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/ULTRA_HIGH_DPI_SUMMARY.md)
