#!/usr/bin/env python3
"""
Constellation plotting module

Provides matplotlib and SVG-based constellation visualization capabilities.
"""

from .desktop import (
    ConstellationPlotter,
    plot_constellation_map,
    plot_constellation_stars,
    plot_constellation_lines,
    plot_deep_sky_objects,
    plot_nebula_paths,
    create_constellation_legend
)

from .svg import (
    coord_to_svg,
    create_svg_output,
    plot_stars_svg,
    plot_constellation_lines_svg,
    plot_bright_stars_svg,
    plot_dso_objects_svg,
    plot_nebula_paths_svg,
    calculate_bounds,
)

SVG_AVAILABLE = True

# The command-line viewer owns these classes. Load it only when requested,
# so importing a desktop plot never initializes the host's UI modules.
_VIEWER_CLASSES = ('VectorConfig', 'ObjectStats', 'PythonistaWebView', 'MacOSBrowserView')


def __getattr__(name):
    if name in _VIEWER_CLASSES:
        from utilities import show_all_constellations
        return getattr(show_all_constellations, name)
    raise AttributeError(name)


__all__ = [
    'ConstellationPlotter',
    'plot_constellation_map',
    'plot_constellation_stars',
    'plot_constellation_lines',
    'plot_deep_sky_objects',
    'plot_nebula_paths',
    'create_constellation_legend',
    'coord_to_svg',
    'create_svg_output',
    'plot_stars_svg',
    'plot_constellation_lines_svg',
    'plot_bright_stars_svg',
    'plot_dso_objects_svg',
    'plot_nebula_paths_svg',
    'calculate_bounds',
    *_VIEWER_CLASSES,
]
