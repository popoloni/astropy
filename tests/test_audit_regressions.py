"""Independent, frozen reference cases. No reference packages needed on iOS."""
from datetime import datetime, date, timedelta, timezone
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from analysis.night_plan import _moon_events, _moon_interference
from astronomy.celestial import (calculate_moon_position, calculate_moon_illumination,
                                  find_configured_twilight)
from astronomy.precision.config import get_precision_config, precision_context
from astronomy.precision.high_precision import calculate_high_precision_moon_phase
from astronomy.visibility import find_visibility_window, calculate_visibility_duration
from mobile_app.ios_app import _selection
from catalogs import get_object_by_name, get_objects_from_catalog
from config import settings
from models import CelestialObject

UTC = timezone.utc


class TestIndependentCases(unittest.TestCase):
    def test_december_disc_and_atmosphere(self):
        # PyEphem, 1010 hPa at 15 C, and Astroplan. The geometric centre
        # and the refracted centre differ by about 0.6 degrees here.
        t = datetime(2026, 12, 18, tzinfo=UTC)
        with _selection({'location':'cavriglia'}):
            self.assertAlmostEqual(calculate_moon_position(t)[0], -0.23729, delta=.02)
            self.assertAlmostEqual(calculate_moon_position(t, refraction=False)[0], -.85096, delta=.02)
            self.assertAlmostEqual(calculate_moon_illumination(t), .579455, delta=.0003)

    def test_upper_limb_and_presence(self):
        # Reference upper limb, 34 arcminutes horizon refraction. In July
        # the upper limb stays up until after dawn at all three sites.
        with _selection({'location':'cavriglia','twilight':'civil'}):
            for day, expected in [('2026-03-28','2026-03-29T03:26:06'),
                                  ('2026-06-21','2026-06-21T23:02:36'),
                                  ('2026-12-17','2026-12-17T23:59:51')]:
                _, setting = _moon_events(*find_configured_twilight(date.fromisoformat(day)))
                self.assertLess(abs(setting-datetime.fromisoformat(expected).replace(tzinfo=UTC)),
                                timedelta(seconds=6))
        for site in ('cavriglia','lozio','milano'):
            with _selection({'location':site,'twilight':'civil'}):
                self.assertIsNone(_moon_events(*find_configured_twilight(date(2026,7,28)))[1])

    def test_phase_label_is_not_obtained_from_lit_fraction(self):
        t = datetime(2026, 10, 24, 16, 46, 1, tzinfo=UTC)
        phase = calculate_high_precision_moon_phase(t)
        self.assertAlmostEqual(phase['illumination'], .970885, delta=.0003)
        self.assertEqual(phase['phase_name'], 'Waxing Gibbous')

    def test_last_partial_minute(self):
        # Apparent coordinates from Astropy. A 10 second interval remains
        # between crossing the local mask and morning civil twilight.
        with _selection({'location':'lozio','twilight':'civil'}):
            import math
            obj = CelestialObject('NGC247', math.degrees(0.20569752432304372)/15, math.degrees(-0.3623373340310308))
            p,q = find_configured_twilight(date(2026,6,21))
            periods = find_visibility_window(obj,p,q,True)
            self.assertEqual(len(periods),1)
            self.assertAlmostEqual(calculate_visibility_duration(periods)*3600,10.48,delta=4)
            self.assertEqual(periods[0][1],q)

    def test_warning_is_clipped_to_each_interval(self):
        t = datetime(2026,10,25,tzinfo=UTC)
        obj = CelestialObject('Example',0,0,magnitude=8)
        obj.visibility_periods = [(t,t+timedelta(seconds=150)),
                                  (t+timedelta(minutes=30),t+timedelta(minutes=40))]
        with patch('analysis.night_plan.calculate_moon_position', return_value=(40,100)), \
                patch('analysis.night_plan.is_near_moon', side_effect=lambda *a:
                      a[-1]>=t+timedelta(seconds=80)):
            _moon_interference(obj)
        periods = [(x.astimezone(UTC),y.astimezone(UTC)) for x,y in obj.moon_influence_periods]
        self.assertEqual(len(periods),2)
        self.assertAlmostEqual((periods[0][0]-t).total_seconds(),80,delta=1)
        self.assertEqual(periods[0][1],obj.visibility_periods[0][1])
        self.assertEqual(periods[1],obj.visibility_periods[1])

    def test_distinct_catalog_identities(self):
        for use_csv in (True,False):
            with patch.multiple(settings,USE_CSV_CATALOG=use_csv,MERGING_CATALOGS=True), redirect_stdout(StringIO()):
                objects = get_objects_from_catalog()
            cloud=get_object_by_name('M24',objects)
            self.assertIs(cloud,get_object_by_name('IC 4715',objects))
            self.assertEqual(cloud.magnitude,4.6)
            self.assertIsNot(cloud,get_object_by_name('NGC 6603',objects))
            self.assertIsNot(get_object_by_name('M45',objects),get_object_by_name('NGC 1432',objects))

    def test_context_restoration(self):
        before = get_precision_config()['precision']['use_high_precision']
        with precision_context('auto', use_high_precision=not before):
            self.assertEqual(get_precision_config()['precision']['use_high_precision'],not before)
        self.assertEqual(get_precision_config()['precision']['use_high_precision'],before)
