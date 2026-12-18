"""Portable persistence and native external-link checks. No browser or user data."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from config import session
from mobile_app import ios_app, preferences


class MobilePreferences(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        store = patch.object(session, 'STORE', Path(root.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)

    def test_out_of_box_setup_and_old_red_file(self):
        self.assertEqual(ios_app.OPTIONS['location'], 'milano')
        self.assertEqual(ios_app.OPTIONS['scope'], 'vespera_passenger')
        self.assertEqual(session.setup_key(ios_app.OPTIONS), ('milano', 'vespera_passenger', 'altaz'))
        self.assertEqual(preferences.read(), {'red': False, 'preferences': {}})
        ios_app.display_file().write_text('{"red": true}')
        self.assertEqual(preferences.read(), {'red': True, 'preferences': {}})
        self.assertFalse(session.STORE.exists())

    def test_damaged_preferences_do_not_block_startup(self):
        for bad in (b'\xff', b'{', b'null', b'[]', b'{"preferences":42}'):
            ios_app.display_file().write_bytes(bad)
            self.assertEqual(preferences.read()['preferences'], {})
        values = dict(tab='sky', scope='vespera_passenger', mount='eq', location='missing',
                      selected=[], threshold=-3, date='2026-02-29', kind='groups',
                      lines=True, mask=2, sort='sideways', strategy=[], multi=1,
                      query='m31', extra='ignored', at='x'*1200)
        self.assertEqual(preferences.clean(values),
                         dict(tab='sky', scope='vespera_passenger', kind='groups',
                              lines=True, query='m31'))
        self.assertEqual(preferences.clean(dict(threshold=0, date='2028-02-29')),
                         dict(threshold=0, date='2028-02-29'))

    def test_navigation_and_night_filter_writes_do_not_clobber_each_other(self):
        original = b'{"version":1,"revision":11,"setups":{}}'
        session.STORE.write_bytes(original)
        view = dict(tab='balcony', scope='dwarf_mini', mount='eq', location='lozio',
                    sort='opening', multi=False, threshold=0, fieldTab='photo')
        with ThreadPoolExecutor(2) as threads:
            a = threads.submit(ios_app.set_display, True)
            b = threads.submit(preferences.update, preferences=view)
            a.result()
            b.result()
        self.assertEqual(preferences.read(), {'red': True, 'preferences': view})
        with patch.object(preferences.os, 'replace', side_effect=OSError('full')):
            with self.assertRaises(OSError):
                ios_app.set_display(False)
        self.assertTrue(ios_app.red_enabled())
        self.assertEqual(session.STORE.read_bytes(), original)
        self.assertEqual(len(list(session.STORE.parent.iterdir())), 2)

    def test_relaunch_with_a_new_server(self):
        view = dict(tab='tracks', location='lozio', scope='dwarf_mini', mount='eq',
                    date='2026-12-17', evening='2026-12-17', selected='M45', labels=False,
                    sort='longest', chartMode='both', multi=False, dedup=True, threshold=0.25)
        def request(action, payload=None):
            with ios_app.make_server() as server:
                worker = Thread(target=server.serve_forever, args=(.02,), daemon=True)
                worker.start()
                try:
                    with closing(HTTPConnection(*server.server_address, timeout=5)) as http:
                        http.request('GET' if payload is None else 'POST', server.base + action,
                                     None if payload is None else json.dumps(payload),
                                     {'Content-Type': 'application/json'})
                        with http.getresponse() as r:
                            return r.status, json.loads(r.read())
                finally:
                    server.shutdown()
                    worker.join()
        self.assertEqual(request('preferences', view)[0], 200)
        self.assertEqual(request('display', {'red': True})[0], 200)
        self.assertEqual(request('options')[1]['preferences'], view)
        self.assertTrue(ios_app.red_enabled())
        self.assertFalse(session.STORE.exists())
        self.assertEqual(request('wikipedia', {'url': 'https://other.invalid'})[0], 400)


class WikipediaHandoff(unittest.TestCase):
    def test_pythonista_and_juno_external_article(self):
        url = 'https://en.wikipedia.org/wiki/Pleiades'
        with patch.dict(sys.modules, ui=SimpleNamespace(WebView=object)), \
                patch('webbrowser.get') as get:
            ios_app.open_article(url)
            get.assert_called_once_with('safari')
            get.return_value.open.assert_called_once_with(url)
        with patch.dict(sys.modules, ui=None), patch.object(sys, 'platform', 'ios'), \
                patch('webbrowser.open_new') as browser:
            ios_app.open_article(url)
            browser.assert_called_once_with(url)
            browser.return_value = False
            with self.assertRaises(ValueError):
                ios_app.open_article(url)

    def test_only_wikipedia_articles_can_leave_an_ios_host(self):
        with patch.dict(sys.modules, ui=SimpleNamespace(WebView=object)), patch('webbrowser.get') as get:
            for url in (None, '', 'file:///tmp/x', 'http://en.wikipedia.org/wiki/Orion',
                        'https://en.wikipedia.org@example.org/wiki/Orion',
                        'https://en.wikipedia.org.example.org/wiki/Orion',
                        'https://en.wikipedia.org/wiki/Orion\n', 'https://en.wikipedia.org/'):
                with self.assertRaises(ValueError):
                    ios_app.open_article(url)
            get.assert_not_called()


if __name__ == '__main__':
    unittest.main()
