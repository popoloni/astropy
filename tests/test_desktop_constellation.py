"""Verify marker centres, labels and catalogue coverage in exported maps."""
import re
import unittest
from unittest.mock import Mock
from xml.etree import ElementTree

from plots.constellation import (
    ConstellationPlotter, ObjectStats, VectorConfig, calculate_bounds, coord_to_svg,
    create_svg_output, plot_bright_stars_svg, plot_constellation_lines_svg,
    plot_constellation_stars, plot_deep_sky_objects, plot_dso_objects_svg, plot_stars_svg,
)


class ConstellationTests(unittest.TestCase):
    def test_scaling_preserves_centres_of_stars_and_line_ends(self):
        bounds = (0, 360, -90, 90)
        config = VectorConfig(width=360, height=180, show_star_names=True, show_ellipses=False)
        stars = [
            dict(id='a', name='A & B', ra=120, de=30, visualMagnitude=-1),
            dict(id='b', ra=180, de=0, visualMagnitude=4),
        ]
        bright = [dict(id='bright', ra=120, de=30, magnitude=-1)]
        elements, positions = plot_stars_svg(stars, config, bounds)
        elements += plot_constellation_lines_svg({'shapes': [['a', 'b']]}, positions, config)
        elements += plot_bright_stars_svg(bright, config, bounds)
        elements += plot_dso_objects_svg(bright, set(), config, bounds, ObjectStats(), None)
        svg = ElementTree.fromstring(create_svg_output(config, bounds, elements, ObjectStats()))
        line = svg.find('{*}line')
        symbols = svg.findall('{*}use')
        self.assertEqual(len(symbols), 3)
        for symbol, endpoint in zip(symbols, ('1', '2', '1')):
            self.assertNotIn('x', symbol.attrib)
            self.assertNotIn('y', symbol.attrib)
            transform = re.fullmatch(r'translate\((\S+) (\S+)\) scale\((\S+)\)',
                                     symbol.get('transform'))
            self.assertIsNotNone(transform)
            x, y, size = map(float, transform.groups())
            self.assertGreater(size, 0)
            self.assertEqual(x, float(line.get('x' + endpoint)))
            self.assertEqual(y, float(line.get('y' + endpoint)))
        self.assertEqual(svg.find('{*}text').text, 'A & B')
        self.assertGreater(float(svg.find('{*}circle').get('r')), 0)

    def test_catalog_bounds_include_signed_and_unsigned_right_ascension(self):
        plotter = ConstellationPlotter()
        config = VectorConfig()
        for constellation in plotter.constellations:
            name = constellation['id']
            objects = plotter.get_constellation_objects(name)
            bounds = calculate_bounds([(constellation, name)], {name: objects})
            plotter.normalize_constellation_coordinates(constellation, objects)
            if name in ('Cyg', 'Peg'):
                self.assertLess(bounds[1] - bounds[0], 90)
            for star in constellation['stars'] + objects:
                for view in (bounds, (0, 360, -90, 90)):
                    x, y = coord_to_svg(star['ra'], star['de'], config, view)
                    self.assertTrue(0 <= x <= config.width and 0 <= y <= config.height, name)

    def test_negative_magnitudes_in_desktop_plot(self):
        ax = Mock()
        star = dict(id='a', ra=42, de=7, type='star', magnitude=-1, visualMagnitude=-2)
        plot_constellation_stars(ax, {'stars': [star]})
        plot_deep_sky_objects(ax, None, [star])
        self.assertEqual(ax.scatter.call_count, 2)
        for call in ax.scatter.call_args_list:
            self.assertGreater(call.kwargs['s'], 0)


if __name__ == '__main__':
    unittest.main()
