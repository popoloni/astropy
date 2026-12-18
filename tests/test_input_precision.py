"""Standard-library regressions for angular inputs and catalog selection."""
from contextlib import redirect_stdout
from io import StringIO
import math
import unittest
from unittest.mock import patch

from astronomy.coordinates import (
    calculate_total_area, dms_dd, parse_dec, parse_fov, parse_fov_dimensions, parse_ra,
)
from catalogs import get_object_by_name
from catalogs.improved_fov_calculator import calculate_boundary_fov, calculate_ellipse_fov
from catalogs.json_catalog import calculate_fov_basic, convert_json_coordinates, get_objects_from_json
from config import settings
from models import CelestialObject
from models.mosaic_groups import _field_size


class TestInputPrecision(unittest.TestCase):
    def test_equatorial_coordinates(self):
        for text in ('12:34:56.7', '12h34m56.7s', '12 34 56.7'):
            self.assertAlmostEqual(parse_ra(text), 188.73625)
        self.assertAlmostEqual(parse_ra('12.5h'), 187.5)
        self.assertEqual(parse_ra('24:00'), 0)
        self.assertAlmostEqual(parse_dec('-00:12:36'), -0.21)
        self.assertAlmostEqual(parse_dec('−00° 12′ 36″'), -0.21)
        self.assertAlmostEqual(parse_dec('-0.5'), -0.5)
        self.assertAlmostEqual(parse_dec('+12.3°'), 12.3)
        self.assertAlmostEqual(dms_dd(-0.0, 12, 36), -0.21)
        self.assertEqual(convert_json_coordinates(0, 0), (0, 0))

    def test_invalid_coordinates_are_not_located_at_the_origin(self):
        for parser, text in [(parse_ra, '24:00:01'), (parse_ra, '1h 60m'), (parse_ra, ''),
                             (parse_dec, '90:01'), (parse_dec, 'oops'), (parse_dec, '13°oops')]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parser(text)
        for coords in [(math.nan, 2), (-1, 0), (15, -90.1)]:
            with self.assertRaises(ValueError):
                convert_json_coordinates(*coords)

    def test_field_units_agree_for_area_and_mosaic_footprint(self):
        fov = '2° × 30′, 60" x 3′'
        self.assertEqual(parse_fov(fov), [3600, 3])
        self.assertEqual(parse_fov_dimensions("60x30"), [(1.0, 0.5)])
        self.assertEqual(parse_fov_dimensions('2x1°'), [(2.0, 1.0)])
        self.assertEqual(parse_fov_dimensions('unknown'), [])
        target = CelestialObject('Test', 1, 1, fov)
        self.assertAlmostEqual(target.total_area * 3600, calculate_total_area(fov))
        self.assertEqual(tuple(map(math.degrees, _field_size(fov))), (2, 0.5))

    def test_full_axes_and_projected_boundaries(self):
        ellipse = {'a': 0.55, 'b': 0.55}  # M13 is 33′ across in this catalog.
        self.assertEqual(parse_fov(calculate_ellipse_fov(ellipse)), [33 * 33])
        self.assertEqual(parse_fov(calculate_fov_basic({'ellipse': ellipse})), [33 * 33])
        # Every contour contributes. Two degrees in RA span about 1° at Dec 60°.
        contours = [{'path': [(359, 60), (359.2, 59.8), (359.5, 60.2)]},
                    {'path': [(0.8, 60), (1, 60), (0.8, 60.1)]}]
        (width, height), = parse_fov_dimensions(calculate_boundary_fov(contours))
        self.assertAlmostEqual(width, 1, delta=0.001)
        self.assertAlmostEqual(height, 0.4, delta=0.003)

    def test_favorites_keep_source_positions(self):
        with patch.multiple(settings, MERGING_CATALOGS=True, MIN_TOTAL_AREA=225), redirect_stdout(StringIO()):
            objects = get_objects_from_json()
        for name, ra in [('M63', 198.95), ('M92', 259.275), ('NGC 2467', 118.077)]:
            self.assertAlmostEqual(get_object_by_name(name, objects).ra_degrees, ra)
        self.assertIsNotNone(get_object_by_name('M57', objects))

    def test_ic361_icrs_position(self):
        # SIMBAD IC 361, J2000, 2023A&A...674A..37G. The previous stored
        # declination put the cluster more than 42° away.
        with patch.multiple(settings, MERGING_CATALOGS=False, MIN_TOTAL_AREA=0), redirect_stdout(StringIO()):
            cluster = get_object_by_name('IC 361', get_objects_from_json())
        self.assertAlmostEqual(cluster.ra_degrees, parse_ra('04:18:55.5'))
        self.assertAlmostEqual(cluster.dec_degrees, parse_dec('+58:15:09'))
