"""Compare the public planners and app without editing the user's config."""
import contextlib
from datetime import date
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import astronightplanner
import astroseasonplanner
from catalogs import get_objects_from_catalog
from config import session
from mobile_app import ios_app
from wrappers import run_mosaic_plots


class FrontendConsistency(unittest.TestCase):
    # A Thursday under standard time, so it is also a season-planner sample.
    setup = dict(location='milano', scope='vespera_passenger', mount='altaz',
                 date='2026-12-17', threshold='1')
    windows = [('civil', '17:14', '07:24'), ('nautical', '17:52', '06:46'),
               ('astronomical', '18:28', '06:10')]

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = patch.object(session, 'STORE', Path(folder.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)

    def cli(self, planner, twilight, *options):
        arguments = ['--report-only', '--twilight', twilight, *options]
        for key, value in self.setup.items():
            arguments.extend(['--' + key, value])
        with contextlib.redirect_stdout(io.StringIO()):
            return planner(arguments)

    def test_mobile_and_multi_night_mosaics(self):
        counts = []
        for twilight, dusk, dawn in self.windows:
            with self.subTest(twilight=twilight):
                plan = self.cli(run_mosaic_plots.main, twilight)
                data = ios_app.calculate(dict(self.setup, twilight=twilight))
                self.assertEqual(data['twilight'], twilight)
                self.assertEqual((data['start'], data['end']), (dusk + ' CET', dawn + ' CET'))
                self.assertEqual(data['report'], plan.report)
                self.assertEqual(data['count'], len(plan.visible))
                self.assertTrue(any(row['multi'] for row in data['targets']))
                groups = [row for row in data['targets'] if row['members']]
                self.assertTrue(groups)
                self.assertCountEqual([row['name'] for row in groups], [g.name for g in plan.groups])
                for row in groups:
                    self.assertGreater(len(row['members']), 1)
                    grid = row['imaging']['grid']
                    self.assertGreaterEqual(grid['panels'], 1)
                    self.assertEqual(grid['panels'], grid['columns'] * grid['rows'])
                    # A magnitude-free target has geometry but no exposure estimate.
                    if row['panels'] is None:
                        self.assertEqual(row['imaging']['reason'], 'Magnitude unknown')
                    else:
                        self.assertEqual(row['panels'], grid['panels'])
                counts.append(data['count'])
        self.assertEqual(len(counts), 3)
        self.assertGreater(counts[0], counts[1])
        self.assertGreater(counts[1], counts[2])

    def test_season_and_single_night(self):
        for twilight, dusk, dawn in self.windows:
            with self.subTest(twilight=twilight):
                plan = self.cli(astronightplanner.main, twilight, '--mosaic')
                with session.selection(dict(self.setup, twilight=twilight), active=True):
                    week = astroseasonplanner.analyze_weekly_conditions(
                        get_objects_from_catalog(), date.fromisoformat(self.setup['date']))
                self.assertIn(f'Observation Window: {dusk} - {dawn}', plan.report)
                self.assertEqual((week['twilight_evening'], week['twilight_morning']),
                                 (plan.start, plan.end))
                self.assertGreater(len(plan.visible), 0)
                self.assertEqual(week['sufficient_time_objects'], len(plan.visible))
                self.assertTrue(plan.groups)
                self.assertEqual(len(week['mosaic_groups']), len(plan.groups))


if __name__ == '__main__':
    unittest.main()
