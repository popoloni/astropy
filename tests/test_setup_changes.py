"""Cross-panel and persistence checks with a temporary local profile store."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from astronomy.calibration import fit_profile
from config import session, settings
from mobile_app.ios_app import calculate
from models import CelestialObject


class SetupTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fake = patch.object(session, 'STORE', Path(tmp.name) / 'observatory.json')
        fake.start()
        self.addCleanup(fake.stop)
        self.rig = dict(location='milano', scope='dwarf_mini', mount='eq',
                        date='2026-10-24', threshold='0')
        self.p = dict(mode='rect', limits=[10, 78, 0, 360], margin=1.5, roll=35)

    def save(self, op, **kwargs):
        return session.update_setup(self.rig, dict(action=op,
                                    revision=session.read_store()['revision'], **kwargs))

    def test_isolated_setups_and_settings_restored_after_failure(self):
        original = vars(settings).copy()
        self.save('profile', profile=self.p)
        self.save('imaging', frame=90, overhead=37, weights=session.WEIGHTS)
        self.save('target', name='M45', priority=5, seconds=250, date='2026-10-24')
        with self.assertRaisesRegex(RuntimeError, 'interrupt'):
            with session.selection(self.rig, active=True):
                self.assertEqual(settings.SINGLE_EXPOSURE, 90)
                self.assertEqual(settings.IMAGING['progress'], {'M45': 250})
                self.assertEqual(settings.BALCONY.profile['roll'], 35)
                for change in (dict(location='lozio'), dict(mount='altaz'),
                               dict(scope='vespera_passenger', mount='altaz')):
                    with session.selection(dict(self.rig, **change), active=True) as (_, record):
                        self.assertFalse(record)
                        self.assertEqual(settings.SINGLE_EXPOSURE, 10)
                        self.assertEqual(settings.BALCONY.margin, 0.5)
                        self.assertFalse(settings.IMAGING['progress'])
                        if 'scope' in change:
                            self.assertEqual(settings.APERTURE, 50)
                            self.assertEqual(settings.FOCAL_LENGTH, 200)
                            self.assertEqual(settings.SCOPE_FOV_WIDTH, 2.4)
                self.assertEqual(settings.SINGLE_EXPOSURE, 90)
                self.assertEqual(settings.APERTURE, 30)
                self.assertEqual(settings.FOCAL_LENGTH, 150)
                raise RuntimeError('interrupt')
        for key in ('IMAGING','BALCONY','OBSERVER','SINGLE_EXPOSURE','BORTLE_INDEX',
                    'SCOPE_NAME','APERTURE','PIXEL_SIZE','DEFAULT_SCOPE_CONFIG','SCOPE_FOV_AREA',
                    'MOSAIC_FOV_WIDTH','MOSAIC_ENABLED','TIMEZONE','LONGITUDE','ELEVATION'):
            self.assertIs(getattr(settings, key), original[key], key)

    def test_invalid_or_stale_writes_are_atomic_and_undo_survives_reload(self):
        self.save('profile', profile=self.p)
        backup = session.STORE.read_bytes()
        with self.assertRaises(ValueError):
            session.update_setup(self.rig, dict(action='restore', revision=0))
        with self.assertRaises(ValueError):
            self.save('profile', profile=dict(mode='mask', mask=[[5,40,30],[20,10,20]]))
        with self.assertRaises(ValueError):
            self.save('imaging', frame=181, overhead=0, weights=session.WEIGHTS)
        self.assertEqual(backup, session.STORE.read_bytes())
        self.save('restore')
        with session.selection(self.rig, active=True):
            self.assertEqual(settings.BALCONY.margin, .5)
        self.save('restore')
        with session.selection(self.rig, active=True):
            self.assertEqual(settings.BALCONY.margin, 1.5)

    def test_log_cannot_change_an_earlier_evening(self):
        self.save('profile',profile=self.p)
        target = CelestialObject('M42', 5.588, -5.391, magnitude=4)
        for day in ['2026-10-24','2026-10-25']:
            self.save('target', name=target.name, priority=4, seconds=300, date=day)
        with patch('analysis.night_plan.get_objects_from_catalog', return_value=[target]):
            for day, expected in [('2026-10-23',0),('2026-10-24',300),('2026-10-25',600)]:
                data = calculate(dict(self.rig, date=day))
                self.assertEqual(data['targets'][0]['imaging']['logged'],expected)
                self.assertEqual(len(data['log']),2)
                self.assertNotIn('_log',data['imaging'])
            self.save('undo',index=0)
            self.assertFalse(calculate(self.rig)['imaging']['progress'])

    def test_switch_and_return_rebuilds_every_view_including_cached_target(self):
        self.save('profile', profile=self.p)
        self.save('imaging', frame=60, overhead=45, weights=session.WEIGHTS)
        obj = CelestialObject('M42', 5.588, -5.391, magnitude=4)
        with patch('analysis.night_plan.get_objects_from_catalog', return_value=[obj]):
            a = calculate(self.rig)
            b = calculate(dict(self.rig,scope='vespera_passenger', location='lozio',mount='altaz'))
            self.assertEqual(a,calculate(self.rig))
            self.assertNotEqual(a['scopeFov'],b['scopeFov'])
            for key in ['report','targets','catalog','imaging','schedules','latitude','moon','ticks','profile']:
                self.assertNotEqual(a[key],b[key],key)
            self.assertIn('IMX585',b['report'])
            self.assertIn('IMX662',a['report'])
            self.assertEqual(a['targets'][0]['nightTrack'][0][0],0)
            self.assertTrue(a['schedules']['best_imaging_window'])
            self.assertFalse(calculate(dict(self.rig,threshold='24'))['targets'])
            self.assertEqual(a,calculate(self.rig))
            self.save('profile',profile=dict(self.p,limits=[85,90,0,360]))
            c=calculate(self.rig)
            self.assertFalse(c['targets'])
            self.assertFalse(any(c['schedules'].values()))
            self.assertFalse(c['catalog'][0]['windows'])

    def test_clock_change_check_and_observation_undo(self):
        obs = dict(kind='clip', name='M42', ra=83.82, dec=-5.4, edge='top')
        for time in ('2026-03-29T02:25', '2026-10-25T02:25'):
            with self.assertRaisesRegex(ValueError,'Ambiguous'):
                self.save('observation',time=time,**obs)
        self.save('observation',time='2026-10-25T00:25:00+00:00',**obs)
        self.save('observation',time='2026-10-25T01:25:00+00:00',**obs)
        with session.selection(self.rig,active=True) as (_,record):
            a,b=record['observations']
            self.assertEqual(a['time'][:16],b['time'][:16])
            self.assertNotEqual(a['time'],b['time'])
            self.assertNotEqual(a['az'],b['az'])
            with self.assertRaises(ValueError):
                fit_profile(settings.BALCONY, record['observations'])
        self.save('forget',index=0)
        with session.selection(self.rig,active=True) as (_,record):
            self.assertEqual(record['observations'],[b])

    def test_refine_across_north_and_keep_exclusions(self):
        shape=dict(mode='rect',limits=[20,72,322,60],blocks=[[[15,24],[19,24],[19,48]]])
        self.save('profile',profile=shape)
        with session.selection(self.rig,active=True):
            fitted=fit_profile(settings.BALCONY,[dict(az=359,alt=68,edge='top',kind='centre')])
            self.assertEqual(fitted['blocks'],shape['blocks'])
        self.save('profile',profile=fitted)
        with session.selection(self.rig,active=True):
            self.assertEqual(settings.BALCONY.bounds(359)[1],68)
            self.assertLess(settings.BALCONY.bounds(1)[1],72)
            self.assertEqual(settings.BALCONY.bounds(7)[1],72)
