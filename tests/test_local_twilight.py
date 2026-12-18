"""Offline regression fixtures for the planner's UTC and local-time boundary."""

import math
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch

from astronomy.celestial import (
    NoSolarEventError, calculate_altaz, calculate_lst, calculate_moon_phase,
    calculate_moon_position, calculate_sun_position, find_configured_twilight,
    find_twilight, observing_night,
)
from astronomy.time_utils import UTC, as_utc, format_time, localize, utc_to_local
from astronomy.visibility import find_sunset_sunrise
from config import settings
from models import CelestialObject, Observer


class LocalNightTests(unittest.TestCase):
    def setUp(self):
        site = patch.multiple(
            settings, OBSERVER=Observer(43.521567, 11.486436),
            TIMEZONE='Europe/Rome', TWILIGHT_TYPE='civil',
        )
        site.start()
        self.addCleanup(site.stop)

    def test_solar_crossings_cavriglia(self):
        # Independent Astropy reference, geometric solar centre at -6 degrees.
        # Both endpoints are UTC, so the duration covers skipped/repeated hours.
        cases = [
            ('2026-03-28', '18:04:33', '04:32:40', 'CET', 'CEST'),
            ('2026-06-21', '19:34:35', '02:57:21', 'CEST', 'CEST'),
            ('2026-10-24', '16:46:01', '05:11:03', 'CEST', 'CET'),
            ('2026-12-17', '16:11:31', '06:09:18', 'CET', 'CET'),
        ]
        for day, dusk, dawn, evening_zone, morning_zone in cases:
            start = datetime.fromisoformat(day + 'T' + dusk).replace(tzinfo=UTC)
            end = datetime.fromisoformat(day + 'T' + dawn).replace(tzinfo=UTC) + timedelta(days=1)
            for mode in ('standard', 'high'):
                with self.subTest(day=day, mode=mode):
                    a, b = find_configured_twilight(date.fromisoformat(day), mode)
                    self.assertEqual((a.tzname(), b.tzname()), (evening_zone, morning_zone))
                    self.assertLess(abs(as_utc(a) - start), timedelta(seconds=30))
                    self.assertLess(abs(as_utc(b) - end), timedelta(seconds=30))
                    self.assertLess(calculate_sun_position(a, mode)[0], -6)
                    self.assertGreaterEqual(calculate_sun_position(b, mode)[0], -6)

    def test_night_selection_at_dawn_and_across_midnight(self):
        night = find_configured_twilight(date(2026, 12, 17))
        dusk, dawn = night
        self.assertEqual(observing_night(dusk), night)
        self.assertEqual(observing_night(datetime(2026, 12, 18, 6, 50)), night)
        self.assertEqual(observing_night(dawn - timedelta(seconds=1)), night)
        self.assertEqual(observing_night(dawn)[0].date(), date(2026, 12, 18))
        self.assertEqual(observing_night(datetime(2026, 6, 22, 5))[0].date(), date(2026, 6, 22))
        # A UTC instant may already fall on the following local calendar day.
        self.assertEqual(find_configured_twilight(datetime(2026, 12, 16, 23, 30, tzinfo=UTC)), night)

    def test_spring_gap_and_fall_overlap(self):
        for wall in (datetime(2026, 3, 29, 2, 30), datetime(2026, 10, 25, 2, 30)):
            with self.assertRaises(ValueError):
                localize(wall)
        first = datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
        second = first + timedelta(hours=1)
        self.assertEqual(format_time(first), '02:30 CEST')
        self.assertEqual(format_time(second), '02:30 CET')
        self.assertEqual(observing_night(first), observing_night(second))
        for instant in (first, second):
            self.assertEqual(as_utc(utc_to_local(instant)), instant)
            for mode in ('standard', 'high'):
                self.assertAlmostEqual(calculate_lst(utc_to_local(instant), 0, mode),
                                       calculate_lst(instant, 0, 'standard'), delta=1e-6)

    def test_twilight_depth_and_sunset(self):
        day = date(2026, 6, 21)
        left, right = find_sunset_sunrise(day)
        for kind in ('civil', 'nautical', 'astronomical'):
            with patch.object(settings, 'TWILIGHT_TYPE', kind):
                a, b = find_configured_twilight(day)
                self.assertTrue(left < a < b < right)
                left, right = a, b

    def test_remote_sites_use_their_own_calendar_day(self):
        for zone, lat, lon in [('Asia/Tokyo', 35.68, 139.65),
                               ('America/Los_Angeles', 34.05, -118.24)]:
            with patch.multiple(settings, TIMEZONE=zone, OBSERVER=Observer(lat, lon)):
                a, b = find_configured_twilight(date(2026, 6, 21))
                self.assertEqual(a.date(), date(2026, 6, 21))
                self.assertEqual(b.date(), date(2026, 6, 22))
                self.assertTrue(18 <= a.hour <= 21)
                self.assertTrue(3 <= b.hour <= 6)
            # The direct API must honor explicit radians, even when the
            # active site has reverted to Italy.
            event = find_twilight(a.date(), math.radians(lat), math.radians(lon))
            self.assertLess(abs(event - as_utc(a)), timedelta(seconds=2))

    def test_no_crossing(self):
        with patch.multiple(settings, TIMEZONE='Europe/Oslo', OBSERVER=Observer(78.2, 15.6)):
            for day in (date(2026, 6, 21), date(2026, 12, 21)):
                with self.assertRaises(NoSolarEventError):
                    find_configured_twilight(day)
                with self.assertRaises(NoSolarEventError):
                    find_sunset_sunrise(day)

    def test_target_positions(self):
        # Astropy ICRS -> geometric AltAz. Allow for low-order precession,
        # aberration and the planner's small apparent refraction correction.
        for obj, dt, altitude, azimuth in [
            (CelestialObject('M31', 0.712, 41.269), datetime(2026, 6, 22, 1, 53), 45.9608, 70.7204),
            (CelestialObject('M42', 5.588, -5.391), datetime(2026, 12, 18), 39.5051, 198.1265),
        ]:
            alt, az = calculate_altaz(obj, utc_to_local(dt))
            self.assertAlmostEqual(alt, altitude, delta=0.05)
            self.assertAlmostEqual(az, azimuth, delta=0.05)

    def test_moon_positions_and_cycle(self):
        # Topocentric Astropy AltAz and geocentric ecliptic longitude
        # difference from the Sun, sampled at midnight UTC in Cavriglia.
        for day, altitude, azimuth, phase in [
            ('2026-03-29', 35.30847, 258.45264, 0.363384),
            ('2026-06-22', -11.06394, 275.58457, 0.252840),
            ('2026-10-25', 45.90532, 228.57604, 0.456949),
            ('2026-12-18', -0.85096, 277.11231, 0.275034),
        ]:
            dt = datetime.fromisoformat(day).replace(tzinfo=UTC)
            alt, az = calculate_moon_position(dt, refraction=False)
            self.assertAlmostEqual(alt, altitude, delta=0.02)
            self.assertAlmostEqual(az, azimuth, delta=0.03)
            self.assertAlmostEqual(calculate_moon_phase(dt), phase, delta=0.0001)
