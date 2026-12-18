"""Offline checks for footprint geometry, whole frames and scheduling scores."""

from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from analysis.object_selection import calculate_max_altitude, calculate_object_score
from analysis.scheduling import generate_observation_schedule
from astronomy.visibility import calculate_required_exposure, calculate_required_panels
from config import settings
from models import CelestialObject, MosaicGroup, SchedulingStrategy


class TestPlanningPrecision(TestCase):
    def setUp(self):
        parameters = patch.multiple(
            settings, SCOPE_FOV_WIDTH=1, SCOPE_FOV_HEIGHT=1, BORTLE_INDEX=4,
            SINGLE_EXPOSURE=7, MOSAIC_FOV_WIDTH=2.8, MOSAIC_FOV_HEIGHT=2.8,
            TRAJECTORY_INTERVAL_MINUTES=15)
        parameters.start()
        self.addCleanup(parameters.stop)
        self.start = datetime(2026, 10, 25, 0, 0, tzinfo=timezone.utc)

    def test_axis_units_and_panel_boundaries(self):
        for fov, expected in [(None, 1), ('1°x1°', 1), ('1.9°x1°', 2),
                              ('2.8°x1°', 3), ('2.80001°x1°', 4),
                              ('2.8° × 114\'', 6), ('10080"x1°', 3),
                              ('168\'x114\'', 6)]:
            with self.subTest(fov=fov):
                self.assertEqual(calculate_required_panels(fov), expected)

    def test_rounding_is_per_panel(self):
        # 3600 s per panel takes 515 full seven-second frames, not 514.
        hours, frames, panels = calculate_required_exposure(10, 4, '2.8°x1°')
        self.assertEqual((frames, panels), (1545, 3))
        self.assertAlmostEqual(hours * 3600, frames * 7)
        self.assertEqual(calculate_required_exposure(10, 4, None, 10), (1, 360, 1))
        for bad in (0, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                calculate_required_exposure(10, 4, None, bad)

    def test_every_strategy_needs_room_for_the_last_frame(self):
        obj = CelestialObject('Target', 0, 0, magnitude=10)
        for seconds, fits in [(3600, False), (3604, False), (3605, True)]:
            end = self.start + timedelta(seconds=seconds)
            slots = [(self.start, end, obj)] if fits else []
            with patch('analysis.scheduling.find_visibility_window',
                       return_value=[(self.start, end)]):
                for mode in SchedulingStrategy:
                    with self.subTest(seconds=seconds, mode=mode):
                        self.assertEqual(generate_observation_schedule(
                            [obj], self.start, end, mode, min_duration=0), slots)

    def test_mosaic_score_uses_same_panel_cost_as_schedule(self):
        members = [CelestialObject(name, 0, 0, magnitude=10) for name in 'AB']
        periods = [(self.start, self.start + timedelta(hours=12))]
        group = MosaicGroup(members, periods)
        self.assertAlmostEqual(calculate_object_score(
            group, periods, SchedulingStrategy.MINIMAL_MOSAIC), 1 / 9)
        hours = 515 * 7 * 9 / 3600
        self.assertAlmostEqual(calculate_object_score(
            group, periods, SchedulingStrategy.DIFFICULTY_BALANCED),
            (12 / hours) / (10 / 20 + 9 / 10))

    def test_very_bright_and_unknown_magnitudes(self):
        periods = [(self.start, self.start + timedelta(hours=2))]
        obj = CelestialObject('Bright', 0, 0, magnitude=-2)
        mode = SchedulingStrategy.DIFFICULTY_BALANCED
        self.assertGreater(calculate_object_score(obj, periods, mode), 0)
        obj.magnitude = None
        self.assertEqual(calculate_object_score(obj, periods, mode), 0)
        self.assertEqual(generate_observation_schedule([obj], *periods[0], mode), [])

    def test_maximum_altitude_includes_repeated_hour(self):
        rome = ZoneInfo('Europe/Rome')
        times = [self.start + timedelta(minutes=m) for m in (0, 15, 30, 45, 60, 67)]
        seen = []

        def altitude(_, t):
            seen.append(t.astimezone(timezone.utc))
            return (80 if seen[-1] == times[2] else 20), 0

        with patch('analysis.object_selection.calculate_altaz', side_effect=altitude):
            maximum = calculate_max_altitude(
                None, times[0].astimezone(rome), times[-1].astimezone(rome))
        self.assertEqual(seen, times)
        self.assertEqual(maximum, 80)
