"""Geometric regression tests usable with site packages disabled."""

import random
import unittest
from datetime import datetime, timedelta, timezone
from math import atan, cos, degrees, radians, sin, tan
from unittest.mock import patch
from zoneinfo import ZoneInfo

from astronomy.balcony import Balcony
from astronomy.visibility import (
    clip_balcony_periods,
    filter_visible_objects,
    find_visibility_window,
    is_visible,
)
from config import settings
from models import CelestialObject

SITE = {
    'latitude': 45.0,
    'min_azimuth': 315,
    'max_azimuth': 90,
    'min_altitude': 35,
    'max_altitude': 85,
}
SCOPE = {'native_fov_deg': [2.4, 1.8], 'aperture_mm': 50}
OPEN = {
    'mode': 'physical',
    'heading': 0,
    'depth': 100,
    'top': 100,
    'bottom': -20,
    'left': 165,
    'right': 165,
}
ALL = [0, 90, 0, 360]


class BalconyGeometry(unittest.TestCase):
    def test_angular_limits_north_and_zenith(self):
        scope = Balcony({}, SITE, SCOPE)
        self.assertEqual(scope.classify(48, 359)[0], 'clear')
        self.assertEqual(scope.classify(48, 0), scope.classify(48, 360))
        self.assertEqual(scope.classify(35.4, 15)[0], 'partial')
        self.assertEqual(scope.classify(34, 15)[0], 'blocked')
        self.assertEqual(scope.classify(48, 89.9)[0], 'partial')
        self.assertEqual(scope.classify(85.1, 359)[0], 'blocked')
        sphere = Balcony({'limits': ALL}, SITE, SCOPE)
        self.assertEqual(sphere.classify(90, 12)[0], 'clear')
        self.assertEqual(sphere.classify(0.1, 180)[0], 'partial')
        wide = Balcony({'limits': [0, 90, 30, 330]}, SITE, SCOPE)
        self.assertEqual(wide.classify(89.9, 180)[0], 'partial')
        self.assertEqual(wide.classify(85, 180)[0], 'clear')

    def test_edge_maximum_even_when_corners_pass(self):
        # The top edge arches above its corners on a spherical sky.
        scope = Balcony({'limits': [0, 75.99, 0, 360]}, SITE, dict(SCOPE, native_fov_deg=[6, 2]))
        self.assertTrue(all(h < 75.99 for _, h in scope.corners(75, 0, (6, 2))))
        self.assertEqual(scope.classify(75, 0, (6, 2)), ('partial', 'Upper limit'))

    def test_altaz_mosaic_sweep_protects_every_orientation(self):
        # A horizontal mosaic can rotate toward the ceiling when the
        # celestial grid turns relative to the sensor.
        profile = {'limits': [10, 65, 50, 260]}
        horizon = Balcony(profile, SITE, SCOPE)
        polar = Balcony(profile, SITE, SCOPE, 'eq')
        self.assertEqual(horizon.classify(63, 180)[0], 'clear')
        self.assertEqual(horizon.classify(63, 180, (4.56, 1.8))[0], 'partial')
        self.assertEqual(polar.classify(63, 180, (4.56, 1.8))[0], 'clear')

    def test_rotation_and_conservative_margins(self):
        west = {'limits': [10, 65, 50, 260]}
        level = Balcony(west, SITE, SCOPE)
        tilted = Balcony(dict(west, roll=90), SITE, SCOPE)
        buffered = Balcony(dict(west, margin=0.3), SITE, SCOPE)
        self.assertEqual(level.classify(64, 170)[0], 'clear')
        self.assertEqual(tilted.classify(64, 170)[0], 'partial')
        self.assertEqual(buffered.classify(64, 170)[0], 'partial')
        with patch.object(settings, 'BALCONY', level):
            self.assertFalse(is_visible(68, 170, use_margins=True))
            self.assertFalse(is_visible(64.5, 170, use_margins=False))

    def test_eq_rows_project_to_equal_declination(self):
        scope = Balcony({}, SITE, SCOPE, 'eq')
        lat = radians(SITE['latitude'])

        def declination_sine(az, alt):
            return sin(lat) * sin(radians(alt)) + cos(lat) * cos(radians(alt)) * cos(radians(az))

        for h, a in [(67, 75), (20, 320), (45, 180), (89.5, 0), (50, 359)]:
            a0, a1, a2, a3 = [declination_sine(*point) for point in scope.corners(h, a)]
            self.assertAlmostEqual(a0, a1, places=11)
            self.assertAlmostEqual(a2, a3, places=11)
            self.assertGreater(a2, a0)

    def test_ceiling_shape_independent_depth_and_pupil(self):
        scope = Balcony(OPEN, SITE, SCOPE)
        self.assertEqual(scope.bounds(0), (0, 45))
        self.assertAlmostEqual(scope.bounds(45)[1], 35.26438968)
        self.assertIsNone(scope.bounds(75))
        self.assertEqual(scope.classify(44, 0), ('partial', 'Ceiling'))
        self.assertEqual(scope.classify(46, 0), ('blocked', 'Ceiling'))
        self.assertEqual(scope.classify(42, 0)[0], 'clear')
        moved = Balcony(dict(OPEN, movement=5), SITE, SCOPE)
        self.assertEqual(moved.classify(42, 0)[0], 'partial')
        recessed = Balcony(dict(OPEN, topDepth=150, bottom=50, bottomDepth=200), SITE, SCOPE)
        self.assertAlmostEqual(recessed.bounds(0)[0], degrees(atan(0.25)))
        self.assertAlmostEqual(recessed.bounds(0)[1], degrees(atan(2 / 3)))

    def test_independent_rays_and_lens_displacements(self):
        """Check visible frames via direct intersection with four physical edges."""
        scope = Balcony(
            dict(
                OPEN,
                heading=350,
                leftDepth=82,
                rightDepth=120,
                topDepth=91,
                bottomDepth=120,
                bottom=15,
                movement=3,
            ),
            SITE,
            SCOPE,
            'eq',
        )
        rng = random.Random(123)
        clear = 0
        for _ in range(600):
            a, h = rng.uniform(-85, 65), rng.uniform(0, 55)
            if scope.classify(h, a)[0] != 'clear':
                continue
            clear += 1
            for az, alt in scope.corners(h, a):
                direction = radians(az - 350)
                for dx, dy, dz in (
                    (5.5, 0, 0),
                    (-5.5, 0, 0),
                    (0, 5.5, 0),
                    (0, -5.5, 0),
                    (0, 0, 5.5),
                    (0, 0, -5.5),
                ):
                    self.assertGreaterEqual(dx + (82 - dy) * tan(direction), -165)
                    self.assertLessEqual(dx + (120 - dy) * tan(direction), 165)
                    self.assertGreaterEqual(
                        dz + (120 - dy) * tan(radians(alt)) / cos(direction), 15
                    )
                    self.assertLessEqual(dz + (91 - dy) * tan(radians(alt)) / cos(direction), 100)
        self.assertGreater(clear, 100)

    def test_clockwise_outline_wrap_notch_and_exclusion(self):
        notch = Balcony(
            {
                'mode': 'mask',
                'mask': [
                    [315, 8, 66],
                    [355, 12, 70],
                    [359, 10, 70],
                    [359.5, 10, 24],
                    [0, 10, 70],
                    [90, 8, 80],
                ],
            },
            SITE,
            SCOPE,
        )
        self.assertAlmostEqual(notch.bounds(335)[1], 68)
        self.assertIsNone(notch.bounds(180))
        self.assertEqual(notch.classify(25, 0)[0], 'partial')
        self.assertEqual(notch.classify(25, 359.5)[0], 'blocked')
        post = [[359.9, 30.2], [0.2, 30.2], [0.2, 30.5], [359.9, 30.5]]
        blocked = Balcony({'limits': ALL, 'blocks': [post]}, SITE, SCOPE)
        self.assertEqual(blocked.classify(30, 0), ('partial', 'Exclusion 1'))
        self.assertEqual(blocked.classify(30.3, 0), ('blocked', 'Exclusion 1'))
        self.assertEqual(blocked.classify(30, 3)[0], 'clear')
        all_az = Balcony(
            {'mode': 'mask', 'mask': [[315, 0, 90], [80, 10, 72], [315, 0, 90]]}, SITE, SCOPE
        )
        self.assertEqual(all_az.classify(60, 315)[0], 'clear')

    def test_irregular_mask_can_fit_rotated_frame(self):
        # Axis-aligned bounding box alone would cut off this rotated frame.
        scope = Balcony(
            {'mode': 'mask', 'mask': [[0, 10, 20], [20, 30, 40]], 'roll': 45}, SITE, SCOPE
        )
        self.assertEqual(scope.classify(29.5, 10, (2, 0.2))[0], 'clear')
        self.assertEqual(scope.classify(29.5, 10, (2, 2))[0], 'partial')

    def test_invalid_profiles(self):
        for profile in [
            {'mode': 'unknown'},
            {'limits': [35, 30, 0, 360]},
            {'limits': [0, 90, 45, 45]},
            {'margin': -1},
            {'roll': float('nan')},
            {'blocks': [[[0, 10], [0, 20], [0, 50]]]},
            {'mode': 'physical'},
            dict(OPEN, leftDepth=3, movement=2),
            dict(OPEN, bottom=101),
            {'mode': 'mask', 'mask': [[0, 20, 90], [120, 30, 15]]},
            {'mode': 'mask', 'mask': [[300, 0, 90], [20, 0, 90], [310, 0, 90], [10, 0, 90]]},
            {'mode': 'mask', 'mask': [[300, 0, 90], [300, 0, 45]]},
        ]:
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                Balcony(profile, SITE, SCOPE)


class BalconyWindows(unittest.TestCase):
    def test_thin_post_splits_an_interval_even_between_minute_ticks(self):
        start = datetime(2026, 1, 1, 20, tzinfo=timezone.utc)
        stop = start + timedelta(seconds=60)
        target = CelestialObject('Test', 0, 0)
        scope = Balcony(
            {'limits': ALL, 'blocks': [[[9.99, 20], [10.01, 20], [10.01, 60], [9.99, 60]]]},
            SITE,
            SCOPE,
        )

        def transit(o, t):
            return 40, 9.88 + (t - start).total_seconds() * 0.004

        with (
            patch.object(settings, 'BALCONY', scope),
            patch('astronomy.visibility.calculate_altaz', transit),
        ):
            pieces = clip_balcony_periods(target, [(start, stop)], (0.04, 0.04))
            self.assertEqual(len(pieces), 2)
            self.assertEqual(pieces[0][0], start)
            self.assertEqual(pieces[1][-1], stop)
            self.assertLess((pieces[0][1] - start).total_seconds(), 22)
            self.assertGreater((pieces[1][0] - start).total_seconds(), 38)
            self.assertEqual(clip_balcony_periods(target, [(start, stop)], (2, 2)), [])

    def test_setting_switch_invalidates_cache_and_utc_arithmetic(self):
        day = datetime(2026, 10, 25, tzinfo=timezone.utc)
        local = ZoneInfo('Europe/Rome')
        a, b = day.astimezone(local), (day + timedelta(hours=1)).astimezone(local)
        target = CelestialObject('Fixed', 0, 0)
        with (
            patch('astronomy.visibility.calculate_altaz', return_value=(41, 75)),
            patch('astronomy.visibility.calculate_sun_position', return_value=(-25, 60)),
            patch.object(settings, 'BALCONY', Balcony({}, SITE, SCOPE)),
        ):
            filter_visible_objects([target], a, b, exclude_insufficient=False)
            self.assertAlmostEqual(target.visibility_hours, 1)
            self.assertEqual(target.exit_reasons, ['Dawn'])
            self.assertEqual(target.visibility_periods[0][1].fold, 1)
            settings.BALCONY = Balcony({'limits': [45, 80, 0, 360]}, SITE, SCOPE)
            self.assertEqual(find_visibility_window(target, a, b), [])


if __name__ == '__main__':
    unittest.main()
