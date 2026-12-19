"""Exercise the position selected by each desktop launcher in an isolated store."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import astromultinightplanner as multi
import astronightplanner as night
import astroseasonplanner as season
from config import session
from models import CelestialObject


class ObservatoryCommands(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = patch.object(session, 'STORE', Path(folder.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)
        site = self.create('site', 'Belvedère', latitude=45.5, longitude=9.2,
                           timezone='Europe/Rome', elevation=145, bortle_index=4)
        self.site = site['location']
        self.create('balcony', 'Ovest')
        balcony = session.site_directory()[self.site]['balconies'][-1]
        self.position = self.create('position', 'Angolo', balcony=balcony['id'])['position']
        self.flags = ['--location', self.site, '--position', self.position]

    def create(self, kind, name, balcony=None, **values):
        return session.manage_observatory(dict(
            action='create', kind=kind, location=getattr(self, 'site', None), balcony=balcony,
            values=dict(name=name, **values), revision=session.read_store()['revision']))

    def test_listing_shows_usable_ids_without_reading_the_sky_catalogue(self):
        before = session.STORE.read_bytes()
        for planner in (night, multi, season):
            with self.subTest(planner=planner.__name__), redirect_stdout(StringIO()) as out, \
                    patch.object(season, 'get_objects_from_catalog', side_effect=AssertionError), \
                    patch.object(night, 'build_night_plan', side_effect=AssertionError):
                planner.main(['--list-observatories'])
                self.assertIn('Belvedère', out.getvalue())
                self.assertIn('Ovest · Angolo', out.getvalue())
                self.assertIn(' '.join(self.flags), out.getvalue())
                self.assertIn('--location milano --position main', out.getvalue())
                self.assertNotIn('45.5', out.getvalue())
                self.assertEqual(session.STORE.read_bytes(), before)

    def test_position_changes_the_actual_night_and_the_seasonal_opening(self):
        # Orion clears an unrestricted opening at this latitude, but never reaches 75°.
        session.update_setup(dict(location=self.site, position=self.position,
                                  scope='dwarf_mini', mount='eq'),
                             dict(action='profile', revision=session.read_store()['revision'],
                                  profile=dict(mode='rect', limits=[75, 85, 0, 360])))
        rig = ['--scope', 'dwarf_mini', '--mount', 'eq']
        date = ['--date', '2026-12-17', '--report-only']
        with patch('analysis.night_plan.get_objects_from_catalog',
                   side_effect=lambda: [CelestialObject('M42', 5.588, -5.391, magnitude=4)]), \
                redirect_stdout(StringIO()):
            for planner in (night, multi):
                with self.subTest(planner=planner.__name__):
                    opened = planner.main([*self.flags[:2], *rig, *date])
                    blocked = planner.main([*self.flags, *rig, *date])
                    self.assertTrue(opened.visible)
                    self.assertFalse(blocked.visible)
                    for label in ('Belvedère', 'Ovest', 'Angolo', 'Bortle 4'):
                        self.assertIn(label, blocked.report)
        with patch.object(season, '_site_year', return_value=2026), \
                patch.object(season, 'get_objects_from_catalog', return_value=[]), \
                redirect_stdout(StringIO()) as out:
            results, _ = season.main([*self.flags, *rig, '--month', '12', '--no-plots'])
        self.assertIn('Angolo', out.getvalue())
        self.assertEqual(results[51]['config_window_stats']['min_altitude'], 75)
        self.assertEqual(results[51]['bortle_index'], 4)

    def test_foreign_or_missing_ids_are_usage_errors(self):
        session.manage_observatory(dict(action='delete', kind='balcony', location=self.site,
                                        balcony='main', revision=session.read_store()['revision']))
        for planner in (night, multi, season):
            for flags in (['--location', 'milano', '--position', self.position],
                          ['--location', self.site, '--position', 'main'],
                          ['--location', 'missing']):
                with self.subTest(planner=planner.__name__, flags=flags), \
                        redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit) as failure:
                    planner.main(flags)
                self.assertEqual(failure.exception.code, 2)
                self.assertIn('error:', err.getvalue())

    def test_invalid_store_reports_the_file_and_leaves_it_alone(self):
        damaged = b'{"version":1,"setups":'
        session.STORE.write_bytes(damaged)
        with redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit) as failure:
            night.main(['--list-observatories'])
        self.assertEqual(failure.exception.code, 2)
        self.assertIn('observatory.json', err.getvalue())
        self.assertEqual(session.STORE.read_bytes(), damaged)
