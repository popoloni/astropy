"""Offline app/CLI parity checks. Also run with python -S -m unittest tests.test_ios_night_plan."""
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from io import StringIO
import json
import os
import sys
import unittest
from unittest.mock import patch
from urllib.request import build_opener, ProxyHandler
from urllib.error import HTTPError
from threading import Thread

import astromultinightplanner
from analysis.night_plan import build_night_plan
from analysis.scheduling import generate_observation_schedule
from astronomy.time_utils import UTC, as_utc
from astronomy.visibility import calculate_visibility_duration, find_visibility_window
from config import settings
from mobile_app import ios_app
from models import CelestialObject, SchedulingStrategy


class TestPlanner(unittest.TestCase):
    def test_summer_target_only_after_midnight(self):
        target = CelestialObject('M31', 0.712, 41.269, magnitude=4.5)
        with ios_app._selection({'location': 'cavriglia', 'twilight': 'civil'}):
            plan = build_night_plan(date(2026, 6, 21), objects=[target], use_margins=False)
            (a, b), = target.visibility_periods
            self.assertEqual(a.date(), date(2026, 6, 22))
            self.assertEqual(b, plan.end)
            self.assertAlmostEqual(a.hour * 60 + a.minute, 168, delta=2)
            self.assertIn('M31\nVisibility: 02:', plan.report)
            self.assertIn('CEST +0200', plan.report)
            # Changing margins must invalidate the cached result.
            (early, _), = find_visibility_window(target, plan.start, plan.end)
            self.assertAlmostEqual((a - early).total_seconds() / 60, 31, delta=2)

    def test_separate_intervals_are_reported_without_bridging(self):
        target = CelestialObject('Split', 4, 45, magnitude=12)
        with patch('astronomy.visibility.calculate_altaz',
                   side_effect=lambda obj, t: (50, 350 if t.hour in (20, 1) else 200)), \
                ios_app._selection({'location': 'cavriglia', 'twilight': 'civil'}):
            plan = build_night_plan(date(2026, 12, 17), objects=[target])
        self.assertIn('Visibility: 21:', plan.report)
        self.assertIn(', 02:', plan.report)
        self.assertAlmostEqual(target.visibility_hours, 2)
        self.assertTrue(target.is_multi_night_candidate)
        self.assertTrue(all(not slots for slots in plan.schedules.values()))

    def test_cli_and_ios_match_for_actual_catalog(self):
        args = ['--report-only', '--date', '2026-10-24', '--no-margins', '--mount', 'eq']
        old_argv = list(sys.argv)
        old_mode = os.environ.get('FORCE_MULTI_NIGHT_MODE')
        with redirect_stdout(StringIO()):
            plan = astromultinightplanner.main(args)
            data = ios_app.calculate({'date': '2026-10-24', 'mount': 'eq'})
        self.assertEqual(old_argv, sys.argv)
        self.assertEqual(old_mode, os.environ.get('FORCE_MULTI_NIGHT_MODE'))
        self.assertEqual(data['report'], plan.report)
        self.assertEqual(data['count'], len(plan.visible))
        self.assertEqual(set(data['schedules']), {mode.value for mode in SchedulingStrategy})
        self.assertTrue(plan.groups)
        self.assertCountEqual([row['name'] for row in data['targets']], [o.name for o in plan.targets])
        names = [m['name'] for row in data['targets'] for m in row['members'] or [row]]
        self.assertCountEqual(names, [o.name for o in plan.visible])
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(any(row['multi'] for row in data['targets']))
        self.assertTrue(any(data['schedules'].values()))
        for slots in plan.schedules.values():
            cursor = as_utc(plan.start)
            for a, b, obj in slots:
                self.assertGreaterEqual(as_utc(a), cursor)
                self.assertTrue(any(as_utc(lo) <= as_utc(a) < as_utc(b) <= as_utc(hi)
                                    for lo, hi in obj.visibility_periods))
                cursor = as_utc(b)

    def test_clock_changes_and_temporary_site_selection(self):
        original = (settings.OBSERVER, settings.SCOPE_NAME, settings.TWILIGHT_TYPE)
        for day, expected, minutes in [
                ('2026-03-28', [], 628), ('2026-10-24', ['02:00 CEST', '02:00 CET'], 745)]:
            with patch('analysis.night_plan.get_objects_from_catalog', return_value=[]):
                data = ios_app.calculate(dict(date=day, location='cavriglia',
                                              twilight='civil', scope='vespera_passenger'))
            self.assertEqual(data['scope'], 'Vespera Passenger')
            self.assertEqual(data['count'], 0)
            self.assertAlmostEqual(data['minutes'], minutes, delta=1)
            self.assertEqual([label for m, label in data['ticks'] if label.startswith('02:')], expected)
        self.assertEqual(original, (settings.OBSERVER, settings.SCOPE_NAME, settings.TWILIGHT_TYPE))

    def test_repeated_hour_is_counted_twice_inside_real_window(self):
        obj = CelestialObject('M42', 5.588, -5.391, magnitude=4)
        with ios_app._selection({'location': 'milano', 'twilight': 'civil'}):
            plan = build_night_plan(date(2026, 10, 24), objects=[obj], use_margins=False)
            self.assertAlmostEqual(calculate_visibility_duration(obj.visibility_periods) * 60, 201, delta=2)
            self.assertIn('CET', plan.report)
            self.assertIn('CEST', plan.report)
            self.assertEqual(obj.visibility_periods[0][1].tzname(), 'CET')

    def test_schedule_cannot_shift_into_a_gap(self):
        t = datetime(2026, 10, 25, 0, tzinfo=UTC)
        hour = timedelta(hours=1)
        objects = [CelestialObject(name, 0, 0, magnitude=10) for name in 'AB']
        periods = {objects[0]: [(t, t + hour)], objects[1]: [(t + 2 * hour, t + 3 * hour)]}
        with patch.object(settings, 'BORTLE_INDEX', 4), \
                patch('analysis.scheduling.find_visibility_window', side_effect=lambda o,*a,**k: periods[o]):
            schedule = generate_observation_schedule(objects, t, t + 3 * hour,
                SchedulingStrategy.MAX_OBJECTS, min_duration=1)
        self.assertEqual(schedule, [(*periods[o][0], o) for o in objects])

    def test_loopback_endpoints_and_invalid_input(self):
        client = build_opener(ProxyHandler({}))
        with ios_app.make_server() as server:
            self.assertEqual(server.server_address[0], '127.0.0.1')
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                def get(path):
                    with client.open(server.url + path, timeout=10) as r:
                        return r.read()
                self.assertIn(b'AstroScope', get(''))
                self.assertEqual(get('sky.js?v=1'), (ios_app.HERE / 'sky.js').read_bytes())
                self.assertIn('dwarf_mini', json.loads(get('options'))['scopes'])
                for path, code in [('plan?scope=bad', 400), ('plan?date=invalid', 400),
                                   ('plan?threshold=nan', 400), ('../config.json', 404),
                                   ('nested/sky.js', 404), ('%2e%2e%2fsky.js', 404)]:
                    with self.assertRaises(HTTPError) as err:
                        get(path)
                    self.assertEqual(err.exception.code, code)
                    err.exception.close()
                with patch('analysis.night_plan.get_objects_from_catalog', return_value=[]):
                    data = json.loads(get('plan?date=2026-12-17&location=milano&twilight=nautical'))
                self.assertEqual((data['site'], data['twilight']), ('Milano', 'nautical'))
            finally:
                server.shutdown()
                worker.join()


if __name__ == '__main__':
    unittest.main()
