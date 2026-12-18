"""Standard library checks for long-running requests and display persistence."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from threading import Event, Thread
from tempfile import TemporaryDirectory
from http.client import HTTPConnection
from contextlib import closing
from mobile_app import ios_app
from config import session


class NightRequests(TestCase):
    def test_slow_duplicate_newer_and_mismatched_queries(self):
        requests = ios_app._PlanRequests()
        ready = Event()

        def run(params):
            ready.wait(8)
            return params

        with patch.object(ios_app, 'calculate', side_effect=run) as fake:
            first, second = dict(scope='dwarf_mini'), dict(scope='vespera_passenger')
            self.assertIsNone(requests.poll('a', first, wait=0))
            self.assertIsNone(requests.poll('a', first, wait=0))
            self.assertIsNone(requests.poll('b', second, wait=0))
            with self.assertRaises(ValueError):
                requests.poll('a', second)
            ready.set()
            self.assertEqual(requests.poll('a', first), first)
            self.assertEqual(requests.poll('b', second), second)
            self.assertEqual(requests.poll('a', first), first)
            self.assertEqual(fake.call_count, 2)

    def test_new_action_retries_after_server_error_and_cache_is_bounded(self):
        requests = ios_app._PlanRequests()
        with patch.object(ios_app, 'calculate', side_effect=[ValueError('bad')] + [{'n': n} for n in range(6)]) as fake:
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, 'bad'):
                    requests.poll('bad', {})
            for n in range(6):
                self.assertEqual(requests.poll(str(n), {}), {'n': n})
            self.assertLessEqual(len(requests.jobs), 3)
            self.assertEqual(fake.call_count, 7)

    def test_red_mode_on_first_paint_after_relaunch(self):
        with TemporaryDirectory() as tmp, patch.object(session, 'STORE', Path(tmp)/'observatory.json'):
            session.STORE.write_bytes(b'{"revision":7,"setups":{},"version":1}')
            before = session.STORE.read_bytes()
            for red in (False, True):
                with ios_app.make_server() as server:
                    worker = Thread(target=server.serve_forever,args=(.02,),daemon=True)
                    worker.start()
                    try:
                        def call(value=None):
                            with closing(HTTPConnection(*server.server_address, timeout=5)) as client:
                                if value is None:
                                    client.request('GET',server.base)
                                else:
                                    client.request('POST', server.base+'display',json.dumps({'red':value}),
                                                   {'Content-Type':'application/json'})
                                with client.getresponse() as r:
                                    return r.status, r.read()
                        self.assertEqual(b'<html lang="en" data-red>' in call()[1], red)
                        self.assertEqual(call('true')[0],400)
                        self.assertEqual(call(not red)[0],200)
                        self.assertEqual(ios_app.red_enabled(),not red)
                        self.assertEqual(b'<html lang="en" data-red>' in call()[1],not red)
                        self.assertEqual(session.STORE.read_bytes(),before)
                    finally:
                        server.shutdown()
                        worker.join()
            ios_app.display_file().write_text('invalid')
            self.assertFalse(ios_app.red_enabled())
