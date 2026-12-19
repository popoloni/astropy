"""Seasonal samples must agree with the night planners, also under python -S."""
from contextlib import redirect_stderr, redirect_stdout
from copy import copy
from datetime import date, datetime
from io import StringIO
import unittest
from unittest.mock import patch

import astroseasonplanner as season
from analysis.night_plan import build_night_plan
from astronomy.precision import get_precision_mode
from astronomy.time_utils import as_utc
from catalogs import get_object_by_name, get_objects_from_catalog
from config import settings
from config.session import selection


class CalendarTests(unittest.TestCase):
    def test_select_thursdays_by_actual_month(self):
        weeks = season.get_weeks_for_period('month', 12, 2026)
        self.assertEqual(weeks, [49, 50, 51, 52, 53])
        self.assertEqual([d.day for d in season.get_weekly_dates(weeks, 2026).values()],
                         [3, 10, 17, 24, 31])
        self.assertEqual(season.get_best_month_for_object([(53, 12)], 2026), 'Dec')
        self.assertEqual(season.get_best_month_for_object([(53, 12), (1, 13)], 2026), 'Jan')
        self.assertEqual(season.get_weekly_dates([1], 2027)[1], datetime(2027, 1, 7))

    def test_periods_partition_the_year(self):
        for year, count in [(2026, 53), (2027, 52)]:
            weeks = season.get_weeks_for_period('year', None, year)
            self.assertEqual(weeks, list(range(1, count + 1)))
            for kind, values in [('half', ['H1', 'H2']), ('quarter', ['Q1', 'Q2', 'Q3', 'Q4']),
                                 ('month', range(1, 13))]:
                self.assertEqual([week for v in values
                                  for week in season.get_weeks_for_period(kind, v, year)], weeks)


@patch('config.session.read_store', return_value={'revision': 0, 'setups': {}})
class SeasonalPlannerTests(unittest.TestCase):
    def test_sample_matches_one_night_with_lunar_warnings_and_mosaics(self, _store):
        with redirect_stdout(StringIO()):
            catalog = get_objects_from_catalog()
        names = ('M3', 'M33', 'M37', 'M45', 'NGC2392', 'NGC1435')
        objects = [get_object_by_name(name, catalog) for name in names]
        with selection(dict(location='milano', scope='vespera_passenger'), active=True):
            evening = date(2026, 12, 17)
            expected = build_night_plan(evening, objects=[copy(o) for o in objects],
                                        multi_night=False, use_margins=False, no_duplicates=False)
            sample = season.analyze_weekly_conditions(objects, evening)
            season.analyze_weekly_conditions(objects, date(2026, 12, 24))

        self.assertEqual(sample['twilight_evening'], expected.start)
        self.assertEqual(sample['twilight_morning'], expected.end)
        self.assertAlmostEqual(sample['moon_illumination'], 0.546, delta=0.002)
        self.assertEqual(sample['insufficient_time_objects'], len(expected.insufficient))
        self.assertEqual(sample['sufficient_time_objects'], len(expected.visible))
        for key, affected in [('moon_free_objects', False), ('moon_affected_objects', True)]:
            self.assertTrue(sample[key])
            self.assertEqual([(o.name, o.visibility_periods) for o, _ in sample[key]],
                             [(o.name, o.visibility_periods) for o in expected.visible
                              if o.near_moon == affected])
        # NGC 2392 is 0.9 arcminutes. M45 needs a second row in this field.
        self.assertEqual(sample['mosaic_stats']['single_frame_targets'], len(expected.visible) - 1)
        self.assertTrue(expected.groups)
        self.assertEqual([[o.name for o in g] for g in sample['mosaic_groups']],
                         [[o.name for o in g.objects] for g in expected.groups])
        summary = season.analyze_yearly_object_conditions([51], 2026, {51: sample}, objects)
        self.assertEqual(summary[objects[3].name]['panel_weeks'], [51])
        self.assertEqual(summary[objects[4].name]['panel_weeks'], [])
        self.assertEqual(summary[objects[5].name]['group_weeks'], [51])

    def test_cli_builds_each_week_once_and_restores_context(self, _store):
        before = settings.OBSERVER, settings.BALCONY, settings.IMAGING, get_precision_mode()
        with patch.object(season, '_site_year', return_value=2026), \
                patch.object(season, 'get_objects_from_catalog', return_value=[]), \
                patch.object(season, 'build_night_plan', wraps=build_night_plan) as build, \
                redirect_stdout(StringIO()) as output:
            results, objects = season.main([
                '--month', '12', '--no-plots', '--high-precision', '--location', 'milano',
                '--scope', 'dwarf_mini', '--mount', 'eq', '--threshold', '0.5',
                '--twilight', 'astronomical', '--frame', '15', '--overhead', '35'])
        self.assertEqual(build.call_count, 5)
        self.assertEqual(objects, {})
        self.assertIn('Dwarf Mini · eq', output.getvalue())
        self.assertIn('2026-12-31', output.getvalue())
        self.assertEqual(results[53]['config_window_stats']['min_visibility_hours'], 0.5)
        self.assertEqual(before, (settings.OBSERVER, settings.BALCONY, settings.IMAGING,
                                  get_precision_mode()))

    def test_elapsed_time_uses_real_hours_across_autumn_clock_change(self, _store):
        with selection(dict(location='cavriglia', twilight='civil'), active=True):
            sample = season.analyze_weekly_conditions([], date(2026, 10, 24))
        elapsed = as_utc(sample['twilight_morning']) - as_utc(sample['twilight_evening'])
        self.assertAlmostEqual(sample['night_duration'], elapsed.total_seconds() / 3600)
        self.assertAlmostEqual(sample['night_duration'] * 60, 745, delta=1)

    def test_unsupported_mount_reports_a_usage_error(self, _store):
        with redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit) as failure:
            season.main(['--scope', 'vespera_passenger', '--mount', 'eq', '--no-plots'])
        self.assertEqual(failure.exception.code, 2)
        self.assertIn('mount', err.getvalue())


if __name__ == '__main__':
    unittest.main()
