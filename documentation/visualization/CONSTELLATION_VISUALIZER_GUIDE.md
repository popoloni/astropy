# Exporting a constellation map

Use the [SVG utility](../../utilities/show_all_constellations.py) to make a chart that you can zoom in a browser or place in a document. The map uses the project’s local catalogues. For the sky at a particular time and place, open [AstroScope](../../mobile_app/README.md) instead.

## Your first map

On a desktop with the project’s plotting dependencies installed, open a terminal in the folder containing `config.json`. List the available constellation codes, then export Orion.

```sh
python3 utilities/show_all_constellations.py --all
python3 utilities/show_all_constellations.py Ori --no-live --output orion.svg
```

Open `orion.svg` in a browser. The terminal prints the saved path. A new export to the same filename replaces the previous file. Use distinct filenames to keep different versions.

## A map of the whole sky

Omit the constellation code to export the celestial grid.

```sh
python3 utilities/show_all_constellations.py --no-live --output sky-grid.svg
```

The flag `--all` **lists** the 88 available codes. Running without a code **draws** the grid. If you omit `--output`, the default files are `images/celestial_grid.svg` or a file such as `images/constellation_ori.svg`.

## Choose the layers

| Option | What changes |
| --- | --- |
| `--show-star-names` | Adds names or identifiers for bright constellation stars. |
| `--no-labels` | Hides constellation codes on the grid. Individual object labels are separate. |
| `--no-dso` | Keeps the constellation stars and connecting lines, skipping the extra catalogue layers. |
| `--no-ellipses` | Hides fitted object ellipses. Traced nebula outlines can remain. |
| `--no-colors-for-dso` | Uses red for deep-sky object markers instead of colours by type. |
| `--no-live` | Saves the SVG without requesting an automatic preview. |
| `--output FILE.svg` | Chooses the file path. Relative paths start in the working directory. |

For a simpler view of Cygnus, keep the line pattern and show bright star names.

```sh
python3 utilities/show_all_constellations.py Cyg --no-live --no-dso --show-star-names --output cygnus.svg
```

## Read the map

Right ascension increases to the left, and declination increases upward. Star sizes convey relative prominence. A marker is a symbol, while an ellipse or traced boundary indicates an approximate extent. The map uses a flat coordinate grid, so distances on screen can be misleading close to the poles. For a camera fit, use **Sky → Fit FOV** with a selected target in AstroScope.

## Troubleshooting

- If the ID is unknown, copy a three-letter code from `--all`. For example, Orion is `Ori` and Ursa Major is `UMa`.
- If the viewer stays closed, use `--no-live` and open the saved file manually. A preview depends on the host environment.
- If the grid looks crowded, export one constellation or simplify the layers. [Resolution and zoom](ULTRA_HIGH_DPI_SUMMARY.md) explains how to preserve line quality.
- If you prefer a desktop plot, use the [Matplotlib viewer](LEGACY_CONSTELLATION_DOCS.md).

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/CONSTELLATION_VISUALIZER_GUIDE.md)
