"""Simulate Pythonista and Juno entry points without installing iOS-only libraries."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import threading
from urllib.parse import urlsplit
from unittest import TestCase
from unittest.mock import patch
from config import session
from mobile_app import ios_app


def fetch(url, suffix=''):
    address = urlsplit(url)
    assert address.hostname == '127.0.0.1'
    with closing(HTTPConnection(address.hostname, address.port, timeout=5)) as http:
        http.request('GET', address.path + suffix)
        with http.getresponse() as response:
            assert response.status == 200
            return response.read()


class HostTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        store = patch.object(session, 'STORE', Path(temp.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)

    def test_pythonista_native_title_and_first_load(self):
        class View:
            def load_url(self, url):
                self.page = fetch(url)

            def present(self, mode, **kwargs):
                self.mode, self.options = mode, kwargs

            def wait_modal(self):
                self.waited = True

        view = View()
        ios_app.set_display(True)
        with patch.dict(sys.modules, ui=SimpleNamespace(WebView=lambda: view)):
            ios_app.run()
        self.assertIn(b'<html lang="en" data-red>', view.page)
        self.assertEqual(view.background_color, '#000000')
        self.assertEqual(view.options['title_bar_color'], '#050405')
        self.assertEqual(view.mode, 'fullscreen')
        self.assertTrue(view.waited)

    def test_pythonista_present_without_title_options(self):
        class OldView:
            def load_url(self, url):
                self.script = fetch(url, 'planner.js')

            def present(self, mode):
                self.mode = mode

            def wait_modal(self):
                pass

        view = OldView()
        with patch.dict(sys.modules, ui=SimpleNamespace(WebView=lambda: view)):
            ios_app.run()
        self.assertIn(b'function redLight(', view.script)
        self.assertEqual(view.mode, 'fullscreen')

    def test_juno_browser_handoff(self):
        server = ios_app.make_server()
        result = []
        def visit(url):
            try:
                result.append(fetch(url))
            finally:
                server.shutdown()

        threads = []
        def launch(url):
            worker = threading.Thread(target=visit, args=(url,), daemon=True)
            threads.append(worker)
            worker.start()

        with patch.dict(sys.modules, ui=None), patch.object(ios_app, 'make_server', return_value=server), \
                patch.object(ios_app, '_juno', return_value=True), patch('webbrowser.open', side_effect=launch), \
                patch('webbrowser.open_new') as external:
            ios_app.run()
        external.assert_not_called()
        threads[0].join()
        self.assertIn(b'View updated night', result[0])
        self.assertIn(b'id="redLight"', result[0])
