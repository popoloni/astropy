"""Launch the actual phone entry point in a reused host interpreter."""
from http.client import HTTPConnection
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

from utilities import build_ios


class RelaunchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        package = Path(temp.name) / 'mobile.zip'
        build_ios.build(package)
        with ZipFile(package) as archive:
            archive.extractall(temp.name)
        self.root = package.parent / build_ios.PACKAGE
        self.script = self.root / 'mobile_app' / 'main.py'

    def test_mobile_settings_match_the_default_app_rig(self):
        config = json.loads((self.root / 'config.json').read_text(encoding='utf-8'))
        scopes = json.loads((self.root / 'scope_data.json').read_text(encoding='utf-8'))
        for rows, key, expected in ((config['locations'], 'default_location', 'milano'),
                                    (scopes, 'default_scope', 'vespera_passenger')):
            self.assertEqual(config['ios'][key], expected)
            self.assertEqual([k for k, v in rows.items() if v['default']], [expected])

    def launch(self, visit):
        test = self

        class View:
            def load_url(self, url):
                self.address = urlsplit(url)

            def present(self, *args, **kwargs):
                pass

            def request(self, route, values=None):
                connection = HTTPConnection(self.address.hostname, self.address.port, timeout=5)
                try:
                    body = None if values is None else json.dumps(values)
                    connection.request('GET' if body is None else 'POST',
                                       self.address.path + route, body,
                                       {'Content-Type': 'application/json'})
                    with connection.getresponse() as response:
                        test.assertEqual(response.status, 200, route)
                        return response.read()
                finally:
                    connection.close()

            def wait_modal(self):
                test.assertEqual(sys.modules['config.session'].ROOT, test.root.resolve())
                visit(self.request)

        original_path = sys.path.copy()
        with patch.dict(sys.modules, ui=SimpleNamespace(WebView=View)):
            try:
                runpy.run_path(str(self.script), run_name='__main__')
            finally:
                self.assertEqual(sys.path, original_path)

    def test_shortcut_utf8_config_with_ascii_default(self):
        # Shortcuts write UTF-8 bytes with literal symbols, unlike the ZIP's
        # ASCII-escaped JSON. Pythonista can default to ASCII for text files.
        config = self.root / 'config.json'
        data = json.loads(config.read_bytes())
        name = 'Città alta · 45°'
        data['locations']['milano']['name'] = name
        config.write_bytes(json.dumps(data, ensure_ascii=False).encode('utf-8'))

        original_open = open

        def host_open(file, mode='r', *args, **kwargs):
            if str(file) == str(config.resolve()) and 'b' not in mode:
                kwargs.setdefault('encoding', 'ascii')
            return original_open(file, mode, *args, **kwargs)

        def visit(request):
            options = json.loads(request('options'))
            self.assertEqual(options['locations']['milano'], name)

        with patch('builtins.open', host_open):
            self.launch(visit)

    def test_in_place_upgrade_and_second_launch(self):
        # A 1.3 install has only a red preference and no mobile defaults.
        config = self.root / 'config.json'
        data = json.loads(config.read_text(encoding='utf-8'))
        data.pop('ios', None)
        for key, site in data['locations'].items():
            site['default'] = key == 'cavriglia'
        config.write_text(json.dumps(data), encoding='utf-8')
        display = self.root / 'astroscope-display.json'
        display.write_text('{"red":true}', encoding='utf-8')
        saved = dict(location='lozio', scope='dwarf_mini', mount='eq', tab='targets',
                     sort='score', selected='M45')

        def first(request):
            options = json.loads(request('options'))
            self.assertEqual(options['location'], 'milano')
            self.assertEqual(options['scope'], 'vespera_passenger')
            self.assertEqual(options['preferences'], {})
            self.assertIn(b'data-red', request(''))
            self.assertIn(b'window.Wiki', request('wiki.js'))
            self.assertTrue(json.loads(request('preferences', saved))['saved'])

        # The cached app can have the same __file__ even after an upgrade.
        previous = ModuleType('mobile_app.ios_app')
        previous.__file__ = str(self.root / 'mobile_app' / 'ios_app.py')
        previous.run = lambda: self.fail('Launched the cached server')
        with patch.dict(sys.modules, {'mobile_app': SimpleNamespace(ios_app=previous),
                                      'mobile_app.ios_app': previous}):
            self.launch(first)
            self.launch(lambda get: self.assertEqual(json.loads(get('options'))['preferences'], saved))
        self.assertEqual(json.loads(display.read_text(encoding='utf-8')),
                         {'red': True, 'preferences': saved})
        self.assertFalse((self.root / 'observatory.json').exists())

    def test_restore_host_imports_even_on_interruption(self):
        host = {name: ModuleType(name) for name in ('config', 'config.settings', 'utilities',
                                                   'models', 'analysis', 'astronomy', 'catalogs')}

        def interrupted():
            raise KeyboardInterrupt

        # Check before the outer patch can restore the host's modules.
        original_path = sys.path.copy()
        with patch.dict(sys.modules, host, ui=SimpleNamespace(WebView=interrupted)):
            with self.assertRaises(KeyboardInterrupt):
                runpy.run_path(str(self.script), run_name='__main__')
            self.assertEqual(sys.path, original_path)
            for name, module in host.items():
                self.assertIs(sys.modules.get(name), module)


if __name__ == '__main__':
    unittest.main()
