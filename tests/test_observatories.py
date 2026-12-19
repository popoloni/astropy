"""Observatory manager coverage. Never write into a real user's observing history."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from config import observatories, session, settings


EXAMPLE = dict(name='La terrazza', latitude=45.4, longitude=9.1, elevation=110,
               timezone='Europe/Rome', bortle_index=7)
RIG = dict(location='milano', scope='dwarf_mini', mount='eq')
ANGLES = dict(mode='rect', limits=[10, 78, 315, 60], margin=.5, roll=12)
MEASURED = dict(mode='mask', mask=[[320, 10, 35], [0, 15, 50], [60, 10, 42]],
                blocks=[[[358, 17], [0, 21], [4, 17]]])
PHYSICAL = dict(mode='physical', heading=22, depth=60, left=100, right=80, bottom=-15,
                top=112, movement=1, topDepth=72)


class Observatories(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = patch.object(session, 'STORE', Path(folder.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)

    def manage(self, action, kind='site', **params):
        return session.manage_observatory(dict(action=action, kind=kind, **params,
                                               revision=session.read_store()['revision']))

    def save(self, action, rig=RIG, **change):
        return session.update_setup(rig, dict(action=action, revision=session.read_store()['revision'],
                                              **change))

    def rejected(self, action, kind='site', **params):
        before = session.read_store()
        with self.assertRaises(ValueError):
            self.manage(action, kind, **params)
        self.assertEqual(before, session.read_store())

    def test_all_default_locations_protected_even_when_renamed(self):
        before = deepcopy(session.SITES)
        for key in ('milano', 'lozio', 'cavriglia'):
            with self.subTest(key=key):
                self.rejected('delete', location=key)
                got = self.manage('edit', location=key,
                                  values=dict(name=key+' edited', protected=False, default=False))
                self.assertTrue(got['observatories'][key]['protected'])
                self.rejected('delete', location=key)
                self.rejected('delete', 'balcony', location=key, balcony='main')
                self.rejected('delete', 'position', location=key, balcony='main', position='main')
        self.assertEqual(before, session.SITES)

    def test_custom_config_and_ios_defaults_protected(self):
        entries = dict(session.SITES, user=dict(EXAMPLE, default=True),
                       winter=dict(EXAMPLE, name='Winter', default=False))
        with patch.object(session, 'SITES', entries), patch.dict(
                settings.CONFIG, ios={'default_location': 'winter'}):
            self.rejected('delete', location='winter')
            self.rejected('delete', location='user')
        # A custom site can be the desktop default purely by file order.
        entries = {'first': EXAMPLE, 'winter': entries['winter']}
        with patch.object(session, 'SITES', entries):
            self.rejected('delete', location='first')

    def test_config_overlay_can_be_removed_or_kept_across_an_upgrade(self):
        with patch.object(session, 'SITES', dict(session.SITES, user=dict(EXAMPLE, default=False))):
            self.manage('edit', location='user', values=dict(name='Italian hills'))
        self.assertEqual(session.site_directory()['user']['name'], 'Italian hills')
        with patch.object(session, 'SITES', dict(session.SITES, user=dict(EXAMPLE, default=False))):
            self.manage('delete', location='user')
            self.assertNotIn('user', session.site_directory())
        self.assertNotIn('user', session.site_directory())

    def test_names_validation_wrap_and_duplicate_collisions(self):
        for key, bad in dict(name=['', ' \t ', 'x'*65, 'Milano ', 'LOZIO', 'a\x00b', None, [], '\ud800'],
                             latitude=[None, '45', 91, -91, float('nan'), True],
                             longitude=[181, -181, float('inf')],
                             elevation=[-501, 9001], bortle_index=[7.8, 0, 10, True],
                             timezone=['Rome', '../Europe/Rome', 'Europe/Unknown', 'localtime',
                                       'right/Europe/Rome', None]).items():
            for value in bad:
                with self.subTest(field=key, value=repr(value)):
                    self.rejected('create', values={**EXAMPLE, key: value})
        for i, sign in enumerate((1, -1)):
            values = dict(EXAMPLE, name='Caffè '+str(i), latitude=90*sign, longitude=180*sign)
            got = self.manage('create', values=values)
            site = got['observatories'][got['location']]
            self.assertEqual([site[k] for k in observatories.LIMITS], [0, 90, 0, 360])
            self.rejected('create', values=dict(values, name=' cAffe\u0300  '+str(i)))
        self.rejected('duplicate', location='milano', values=dict(name='Milano'))
        self.rejected('edit', location='milano', values=dict(name='lozio'))

    def test_stale_writes_conflicts_and_read_only_storage(self):
        request = dict(action='create', kind='site', values=EXAMPLE, revision=0)
        with patch.object(session.os, 'replace', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                session.manage_observatory(request)
        self.assertEqual(list(session.STORE.parent.iterdir()), [])
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(session.manage_observatory, dict(request, values=dict(EXAMPLE, name=name)))
                    for name in ('North', 'South')]
        self.assertEqual(sum(isinstance(job.exception(), ValueError) for job in jobs), 1)
        self.assertEqual(session.read_store()['revision'], 1)
        for revision in (None, True, 0, 1.0, 2):
            with self.assertRaises(ValueError):
                session.manage_observatory(dict(request, revision=revision))
        self.assertEqual(session.read_store()['revision'], 1)

    def test_unmodified_141_logs_and_brightness_survive_renaming(self):
        old = dict(version=1, revision=13, sites={'milano': dict(bortle=8, sqm=19.1)},
                   setups={'milano/dwarf_mini/eq': dict(profile=ANGLES,
                       log=[dict(name='M45', seconds=900, date='2026-12-17')])})
        session.STORE.write_text(json.dumps(old))
        self.manage('edit', 'balcony', location='milano', balcony='main', values=dict(name='Est'))
        self.manage('edit', 'position', location='milano', balcony='main', position='main',
                    values=dict(name='Binario'))
        self.manage('edit', location='milano', values=dict(name='Milano casa', bortle_index=9))
        self.assertEqual(session.read_store()['setups'], old['setups'])
        with session.selection(RIG, active=True):
            self.assertEqual(settings.DEFAULT_LOCATION['name'], 'Milano casa · Est · Binario')
            self.assertEqual(settings.BALCONY.profile['limits'], ANGLES['limits'])
            self.assertEqual(settings.IMAGING['progress'], {'M45': 900})
            self.assertEqual(settings.IMAGING['exposure']['sqm'], 19.1)
            self.assertEqual(settings.BORTLE_INDEX, 9)

    def test_position_isolation_delete_main_and_stale_reference(self):
        self.save('profile', profile=ANGLES)
        spot = self.manage('create', 'position', location='milano', balcony='main', values=dict(name='Right'))
        rig = dict(RIG, position=spot['position'])
        self.save('profile', rig, profile=MEASURED)
        self.save('profile', dict(rig, mount='altaz'), profile=PHYSICAL)
        self.save('target', rig, name='M45', seconds=600, date='2026-12-17', priority=4)
        for params, mode, logged in ((RIG, 'rect', {}), (rig, 'mask', {'M45': 600}),
                                     (dict(rig, mount='altaz'), 'physical', {}),
                                     (dict(rig, mount='altaz', scope='vespera_passenger'), 'rect', {})):
            with session.selection(params, active=True):
                self.assertEqual(settings.BALCONY.mode, mode)
                self.assertEqual(settings.IMAGING['progress'], logged)
        self.rejected('edit', 'position', location='milano', balcony='main', position='main',
                      values=dict(name='right'))
        self.rejected('delete', 'position', location='lozio', balcony='main', position=spot['position'])
        self.manage('delete', 'position', location='milano', balcony='main', position='main')
        with session.selection(RIG, active=True):
            self.assertEqual(settings.BALCONY.mode, 'mask')
        self.assertNotIn('milano/dwarf_mini/eq', session.read_store()['setups'])
        with self.assertRaises(ValueError):
            self.save('profile', dict(RIG, position='main'), profile=ANGLES)
        self.rejected('delete', 'position', location='milano', balcony='main', position=spot['position'])

    def test_duplicate_and_delete_subtree_preserves_only_intended_history(self):
        self.save('profile', profile=PHYSICAL)
        self.save('target', name='M3', seconds=300, date='2026-12-17', priority=4)
        self.save('observation', name='M3', kind='clear', edge='top', ra=205, dec=28,
                  time='2026-12-17T17:30')
        spot = self.manage('duplicate', 'position', location='milano', balcony='main', position='main',
                           values=dict(name='Near wall'))
        self.save('profile', dict(RIG, position=spot['position']), profile=MEASURED)
        twin = self.manage('duplicate', 'balcony', location='milano', balcony='main',
                           values=dict(name='Ovest'))
        new = twin['observatories']['milano']['balconies'][-1]
        for pos, mode in zip(new['positions'], ('physical', 'mask')):
            with session.selection(dict(RIG, position=pos['id']), active=True) as (_, record):
                self.assertEqual(settings.BALCONY.mode, mode)
                self.assertFalse(set(record) & {'log', 'previous', 'observations'})
        self.rejected('delete', 'position', location='milano', balcony=new['id'], position='main')
        copy = self.manage('duplicate', location='milano', values=dict(name='My second site'))
        key = copy['location']
        self.assertFalse(copy['observatories'][key]['protected'])
        self.assertEqual(len(copy['observatories'][key]['balconies']), 2)
        transferred = self.manage('export', location=key)['profile']['setups']
        self.assertEqual(len(transferred), 4)
        self.assertTrue(all('log' not in row['data'] and 'observations' not in row['data']
                            for row in transferred))
        self.manage('delete', location=key)
        self.assertNotIn(key, session.site_directory())
        self.assertNotIn(key, session.read_store()['sites'])
        self.assertTrue(all(k.startswith('milano/') for k in session.read_store()['setups']))
        self.manage('delete', 'balcony', location='milano', balcony='main')
        self.assertEqual(len(session.read_store()['setups']), 2)
        with self.assertRaises(ValueError):
            self.save('profile', dict(RIG, position=spot['position']), profile=ANGLES)
        with session.selection(RIG, active=True):
            self.assertEqual(settings.DEFAULT_LOCATION['position'], twin['position'])

    def _backup(self):
        self.save('profile', profile=ANGLES)
        self.save('profile', profile=MEASURED)
        self.save('exposure', sites={'milano': dict(bortle=8, sqm=18.3)})
        self.save('target', name='M45', seconds=240, date='2026-10-24', priority=4, surface=21)
        self.save('observation', name='M45', kind='centre', edge='bottom', ra=56, dec=24,
                  time='2026-10-25T02:25:00+02:00', note='À vérifier')
        self.save('imaging', frame=90, overhead=37, weights=session.WEIGHTS)
        balcony = self.manage('create', 'balcony', location='milano', values=dict(name='Sud'))
        self.save('profile', dict(RIG, position=balcony['position'], mount='altaz'), profile=PHYSICAL)
        return self.manage('export', location='milano')['profile']

    def test_export_import_complete_as_new_without_overwriting(self):
        backup = self._backup()
        before = session.STORE.read_bytes()
        self.assertEqual(backup, self.manage('export', location='milano')['profile'])
        self.assertEqual(before, session.STORE.read_bytes())
        for n in (2, 3):
            result = self.manage('import', profile=json.loads(json.dumps(backup)))
            key = result['location']
            self.assertNotEqual(key, 'milano')
            copy = self.manage('export', location=key)['profile']
            self.assertEqual(copy['site']['name'], f'Milano ({n})')
            copy['site']['name'] = 'Milano'
            self.assertEqual(copy, backup)
            with session.selection(dict(RIG, location=key), active=True) as (_, record):
                self.assertEqual(settings.IMAGING['progress'], {'M45': 240})
                self.assertEqual(record['observations'][0]['note'], 'À vérifier')
            if n == 3:
                self.manage('delete', location=key)
        self.assertEqual(self.manage('export', location='milano')['profile'], backup)

    def test_invalid_import_never_partially_writes(self):
        original = self._backup()
        for change in (
                lambda p: p.update(format='other'), lambda p: p.update(version=True),
                lambda p: p.update(id='milano'), lambda p: p['site'].update(protected=False),
                lambda p: p['site'].update(timezone='No/Zone'), lambda p: p['sky'].update(sqm=11),
                lambda p: p['site'].update(balconies=[]),
                lambda p: p['site']['balconies'][0]['positions'][0].update(id='__proto__'),
                lambda p: p['site']['balconies'][1]['positions'][0].update(id='main'),
                lambda p: p['setups'].append(p['setups'][0]),
                lambda p: p['setups'][-1].update(position='missing'),
                lambda p: p['setups'][-1].update(scope='unknown'),
                lambda p: p['setups'][0].update(scope='vespera_passenger'),
                lambda p: p['setups'][0]['data'].update(weights=[0]*6),
                lambda p: p['setups'][0]['data']['log'][0].update(date='2026-02-29'),
                lambda p: p['setups'][0]['data']['observations'][0].update(edge='wrong'),
                lambda p: p['setups'][0]['data']['profile'].update(mask=[[0, 30, 20], [90, 10, 70]]),
                lambda p: p['setups'][0]['data']['previous'].update(roll=float('nan')),
                lambda p: p['setups'][-1]['data']['profile'].update(depth=0)):
            backup = deepcopy(original)
            change(backup)
            with self.subTest(case=change.__code__.co_firstlineno):
                self.rejected('import', profile=backup)
