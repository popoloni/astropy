# Opening a constellation in Matplotlib

The [desktop constellation viewer](../../utilities/constellation_visualizer.py) displays one constellation through Matplotlib. It is useful for browsing a catalogue on a computer. For a file to zoom or share, use the [SVG export utility](CONSTELLATION_VISUALIZER_GUIDE.md).

## Try a constellation

Use a desktop Python environment with the plotting dependencies installed. Run from the repository root.

```sh
python3 utilities/constellation_visualizer.py
python3 utilities/constellation_visualizer.py Ori
python3 utilities/constellation_visualizer.py Cyg --no-colors-for-dso --no-ellipses
```

The first command lists the available IDs. The second opens Orion. The third requests Cygnus with red deep-sky markers and no fitted ellipses. Close the plot window to return to the shell when running interactively.

## Which utility should I use?

| Task | Matplotlib viewer | SVG utility |
| --- | --- | --- |
| List constellation IDs | Run without arguments | Pass `--all` |
| Draw one constellation | Pass its code | Pass its code |
| Draw a celestial grid | Use the SVG utility | Omit the constellation code |
| Save a named SVG directly | Use the SVG utility | Pass `--no-live --output map.svg` |

A headless Matplotlib backend may finish without opening a window. On iOS, use the [interactive app](../../mobile_app/README.md) for a site-specific sky chart.

---

[Star maps](README.md) · [Documentation](../README.md) · [Quick start](../user-guides/QUICK_START.md) · [Original archive entry](https://github.com/popoloni/astropy/blob/15e7fe2d21896a1e5d332936d7b92191c4af769a/documentation/visualization/LEGACY_CONSTELLATION_DOCS.md)
