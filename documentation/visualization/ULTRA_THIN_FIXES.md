# Lines, ellipses and nebula outlines

Early charts used heavy strokes that could hide nearby objects. The current [SVG renderer](../../plots/constellation/svg.py) draws several distinct layers. A thin boundary can have a different meaning from a connecting line.

| Layer | How to read it |
| --- | --- |
| Coordinate grid | A positional reference in right ascension and declination. |
| Constellation lines | A familiar pattern linking stars. These lines do not delimit official constellation borders. |
| Fitted ellipse | An approximate object extent when the catalogue supplies a suitable fit. |
| Traced nebula path | A separate shape that can remain visible when fitted ellipses are hidden. |

## Simplify the map

Run from the repository root to compare two views of Andromeda.

```sh
python3 utilities/show_all_constellations.py And --no-live --no-ellipses --output andromeda-markers.svg
python3 utilities/show_all_constellations.py And --no-live --no-dso --output andromeda-stars.svg
```

The second command skips the catalogue overlays. For a telescope’s actual camera footprint, open the target in **Sky** and tap **Fit FOV**. A static outline can be useful for identification but cannot confirm the field clears a balcony.

See [all map options](CONSTELLATION_VISUALIZER_GUIDE.md).

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/ULTRA_THIN_FIXES.md)
