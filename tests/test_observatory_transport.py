"""Regression checks spanning the local server, preferences and planner."""
from contextlib import closing
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlencode

from config import session
from mobile_app import ios_app


class ObservatoryTransport(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = patch.object(session, 'STORE', Path(folder.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)
        self.server = ios_app.make_server()
        worker = Thread(target=self.server.serve_forever, args=(.02,), daemon=True)
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def call(self, endpoint, data=None, status=200):
        if data is not None and not isinstance(data, bytes):
            data = json.dumps(data).encode()
        with closing(HTTPConnection(*self.server.server_address, timeout=60)) as conn:
            conn.request('GET' if data is None else 'POST', self.server.base + endpoint, data,
                         {'Content-Type': 'application/json'})
            with conn.getresponse() as response:
                result = json.loads(response.read())
                self.assertEqual(response.status, status, result.get('error'))
                if status != 200:
                    self.assertTrue(result['error'])
                return result

    def test_duplicate_keys_and_invalid_import_never_touch_the_store(self):
        self.call('observatories', dict(revision=0, kind='site', action='duplicate',
                                       location='milano', values=dict(name='Other')))
        before = session.STORE.read_bytes()
        for bad in (b'{"revision":1,"revision":0}', b'{"a":NaN}', b'\xff', b'[]',
                    b'{"s":' + b'['*2000 + b'0' + b']'*2000 + b'}'):
            self.call('observatories', bad, 400)
        profile = self.call('observatories', dict(revision=1, action='export', location='milano'))['profile']
        encoded = json.dumps(profile)
        for text in ('{"version":1,' + encoded[1:], encoded[:-1], 'null'):
            self.call('observatories', dict(revision=1, kind='site', action='import', profile=text), 400)
        self.assertEqual(session.STORE.read_bytes(), before)

    def test_removed_position_cannot_receive_a_late_save_or_reopen_its_filters(self):
        new = self.call('observatories', dict(revision=0, kind='position', action='create',
                        location='milano', balcony='main', values=dict(name='Left')))
        rig = dict(location='milano', scope='dwarf_mini', mount='eq', position=new['position'])
        self.call('preferences', dict(**rig, tab='tracks', evening='2026-12-17',
                                     selected='M45', query='Pleiades', at='12'))
        self.call('observatories', dict(revision=1, kind='position', action='delete',
                                       balcony='main', **rig))
        before = session.STORE.read_bytes()
        for revision in (1, 2):
            self.call('edit', dict(action='profile', setup=rig, revision=revision,
                                   profile=dict(mode='rect', limits=[10, 70, 90, 260])), 400)
        self.call('plan?' + urlencode(rig), status=400)
        self.assertEqual(session.STORE.read_bytes(), before)
        prefs = self.call('options')['preferences']
        self.assertEqual(prefs, dict(location='milano', scope='dwarf_mini', mount='eq', tab='tracks'))

    def test_new_site_uses_its_own_daylight_saving_transition_and_pointing(self):
        site = dict(name='Brooklyn', latitude=40.68, longitude=-73.95,
                    timezone='America/New_York', elevation=30, bortle_index=8)
        row = self.call('observatories', dict(revision=0, kind='site', action='create', values=site))
        rig = dict(location=row['location'], scope='vespera_passenger', mount='altaz', position='main')
        plan = self.call('plan?' + urlencode(dict(**rig, date='2026-10-31', twilight='civil')))
        self.assertEqual(plan['timezone'], site['timezone'])
        self.assertEqual(plan['longitude'], site['longitude'])
        self.assertEqual([tick for _, tick in plan['ticks'] if tick.startswith('01:00')],
                         ['01:00 EDT', '01:00 EST'])
        self.assertAlmostEqual(plan['minutes'], (plan['endUTC'] - plan['startUTC']) / 60, delta=1e-6)
        query = dict(ra=56.75, dec=24.116, time=int(plan['startUTC']))
        east = self.call('position?' + urlencode(dict(rig, location='milano', **query)))
        west = self.call('position?' + urlencode(dict(rig, **query)))
        self.assertGreater(abs(west['alt'] - east['alt']), 10)
        self.assertEqual(self.call('options')['location'], 'milano')
