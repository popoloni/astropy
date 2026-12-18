"""Loopback regression tests for changing observatory and instrument on iOS.

Use the same local HTTP interface as the WebView, with no outside connections,
personal data, test framework or browser required. See the browser suite for
cancellation, rendering and retry checks at the user-interface level.
"""
import json
from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlencode

from config import session, settings
from mobile_app import ios_app
from models import CelestialObject
from utilities import time_sim


class IOSRefreshTests(TestCase):
    passenger = dict(location='milano', scope='vespera_passenger', mount='altaz',
                     twilight='civil', date='', threshold='1', multi='1', dedup='1')
    mini = dict(passenger, location='lozio', scope='dwarf_mini', mount='eq')

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj, name, value in [
            (session, 'STORE', Path(tmp.name) / 'observatory.json'),
            # The screenshots show Auto at 18:54 CET in Milano.
            (time_sim, 'SIMULATED_DATETIME', datetime(2026, 12, 17, 17, 54, tzinfo=timezone.utc))
        ]:
            override = patch.object(obj, name, value)
            override.start()
            self.addCleanup(override.stop)
        self.server = ios_app.make_server()
        worker = Thread(target=self.server.serve_forever, args=(.03,), daemon=True)
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def request(self, params):
        conn = HTTPConnection(*self.server.server_address, timeout=60)
        conn.request('GET', self.server.base + 'plan?' + urlencode(params))
        return conn

    def get(self, params, expected=200):
        with closing(self.request(params)) as conn, conn.getresponse() as response:
            self.assertEqual(response.getheader('Cache-Control'), 'no-store')
            self.assertEqual(response.getheader('Content-Type').split(';')[0], 'application/json')
            raw = response.read()
            self.assertEqual(int(response.getheader('Content-Length')), len(raw))
            self.assertEqual(response.status, expected, raw[:200])
            return json.loads(raw)

    def assert_passenger(self, data):
        self.assertEqual((data['siteId'], data['scopeId'], data['mount']),
                         ('milano', 'vespera_passenger', 'altaz'))
        self.assertEqual((data['date'], data['start'], data['end']),
                         ('2026-12-17', '17:14 CET', '07:24 CET'))
        self.assertEqual(data['profile']['limits'], [15, 75, 65, 165])
        self.assertEqual(data['scopeFov'], [2.4, 1.8])
        self.assertEqual(data['mosaicFov'], [4.16, 4.16])
        self.assertTrue(data['mosaicEnabled'])
        self.assertEqual(data['imaging']['instrument']['sensor_model'], 'Sony IMX585')
        for label in ('Milano', 'Vespera Passenger', 'IMX585'):
            self.assertIn(label, data['report'])
        self.assertNotIn('IMX662', data['report'])

    def test_auto_passenger_after_invalid_mount_with_full_catalog(self):
        error = self.get(dict(self.passenger, mount='eq'), expected=400)
        self.assertIn('mount', error['error'])
        plan = self.get(self.passenger)
        self.assert_passenger(plan)
        self.assertGreater(plan['count'], 40)
        self.assertTrue(any(t['members'] for t in plan['targets']))
        self.assertTrue(plan['schedules']['best_imaging_window'])
        self.assertTrue(all(t['nightTrack'] for t in plan['targets']))
        self.assertFalse(session.STORE.exists())

    def test_disconnect_during_old_plan_does_not_mix_setups(self):
        # Wait until the old request holds the global configuration lock.
        # Disconnect its client, then let the new request enter the server.
        # Only then can the old request finish and release the lock.
        computing, new_request = Event(), Event()
        calculate = ios_app.calculate
        original = (settings.DEFAULT_LOCATION_ID, settings.DEFAULT_SCOPE_ID)
        session.update_setup(self.mini, dict(action='target', name='M42', priority=4,
                                            revision=0, seconds=250, date='2026-12-17'))
        backup = session.STORE.read_bytes()

        def catalog():
            if settings.DEFAULT_SCOPE_ID == 'dwarf_mini':
                computing.set()
                if not new_request.wait(10):
                    raise RuntimeError('Second client did not reach the server')
            return [CelestialObject('M42', 5.588, -5.391, magnitude=4)]

        def started(params):
            if params['scope'] == 'vespera_passenger':
                new_request.set()
            return calculate(params)

        with patch.object(ios_app, 'calculate', started), \
                patch.object(ios_app.night_plan, 'get_objects_from_catalog', catalog):
            with closing(self.request(self.mini)):
                self.assertTrue(computing.wait(10))
            passenger = self.get(self.passenger)
            self.assert_passenger(passenger)
            self.assertEqual(passenger['log'], [])
            self.assertEqual(passenger['imaging']['progress'], {})
            again = self.get(self.mini)
            self.assertEqual((again['siteId'], again['mount']), ('lozio', 'eq'))
            self.assertEqual(again['imaging']['progress'], {'M42': 250})
            self.assertIn('IMX662', again['report'])
        self.assertEqual(session.STORE.read_bytes(), backup)
        self.assertEqual((settings.DEFAULT_LOCATION_ID, settings.DEFAULT_SCOPE_ID), original)
