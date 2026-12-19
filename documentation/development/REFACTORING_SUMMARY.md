# How the constellation map presets work

The original SVG utility repeated display settings for a sky grid and an individual constellation. The current [constellation utility](../../utilities/show_all_constellations.py) keeps those settings in `VectorConfig`.

| Preset | Purpose |
| --- | --- |
| `VectorConfig.for_grid_view()` | Fits the celestial grid into a wide canvas. Labels and points need to stay legible in a dense overview. |
| `VectorConfig.for_constellation(id)` | Frames one constellation using a smaller field, with room for individual objects. |

The [shared SVG renderer](../../plots/constellation/svg.py) draws the layers. When changing a preset, export both a grid and a single constellation. Inspect the edges, labels and faint objects at the intended viewing size. A change to the shared renderer can affect both.

See [how to export a map](../visualization/CONSTELLATION_VISUALIZER_GUIDE.md) for current commands. The old `show_all.py` name appears in the archive.

---

[Development notes](../development/DOCUMENTATION_REORGANIZATION.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/development/REFACTORING_SUMMARY.md)
