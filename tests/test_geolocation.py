"""Simulate Pythonista's GPS manager and the browser paths without using device data."""
from contextlib import closing
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import Mock, patch

from config import session
from mobile_app import geolocation, ios_app


class LocationTests(unittest.TestCase):
    def setUp(self):
        self.provider = Mock()
        self.provider.is_authorized.return_value = True
        self.sample = dict(latitude=0, longitude=-180, horizontal_accuracy=10,
                           altitude=-5, vertical_accuracy=4, timestamp=123)
        clock = Mock()
        clock.time.return_value = 123
        clock.monotonic.side_effect = range(120)
        for override in (patch.dict(sys.modules, location=self.provider),
                         patch.object(geolocation, 'time', clock)):
            override.start()
            self.addCleanup(override.stop)

    def test_waits_for_recent_fix_then_stops(self):
        self.provider.get_location.side_effect = [
            None, {}, dict(self.sample, timestamp=0), dict(self.sample, timestamp=999),
            dict(self.sample, horizontal_accuracy=-1), dict(self.sample, latitude=float('nan')),
            dict(self.sample, longitude=181), self.sample]
        self.assertEqual(geolocation.current_position(),
                         dict(latitude=0, longitude=-180, accuracy=10, elevation=-5))
        self.provider.start_updates.assert_called_once_with()
        self.provider.stop_updates.assert_called_once_with()

    def test_no_vertical_accuracy_keeps_height_manual(self):
        self.provider.get_location.return_value = dict(self.sample, vertical_accuracy=-1)
        self.assertNotIn('elevation', geolocation.current_position())

    def test_timeout_and_permission_denied(self):
        self.provider.get_location.return_value = None
        for authorized, reason in ((True, 'recent GPS'), (False, 'Allow location')):
            self.provider.is_authorized.return_value = authorized
            with self.assertRaisesRegex(ValueError, reason):
                geolocation.current_position()
        self.assertEqual(self.provider.stop_updates.call_count, 2)

    def test_failure_releases_location_manager(self):
        self.provider.get_location.side_effect = [OSError('unavailable'), self.sample]
        with self.assertRaisesRegex(ValueError, 'manually'):
            geolocation.current_position()
        self.provider.stop_updates.assert_called_once_with()
        self.assertEqual(geolocation.current_position()['longitude'], -180)

    def test_concurrent_request_does_not_stop_another(self):
        with geolocation._sampling, self.assertRaisesRegex(ValueError, 'already'):
            geolocation.current_position()
        self.provider.stop_updates.assert_not_called()
        self.provider.start_updates.assert_not_called()

    def test_no_location_module_signals_browser_fallback(self):
        with patch.dict(sys.modules, location=None):
            self.assertEqual(geolocation.current_position(), {'native': False})

    def test_native_location_only_on_explicit_post_without_saving(self):
        self.provider.get_location.return_value = self.sample
        with TemporaryDirectory() as folder, ios_app.make_server() as server, \
                patch.object(session, 'STORE', Path(folder) / 'observatory.json'), \
                patch.object(ios_app, '_pythonista', return_value=True) as native:
            worker = Thread(target=server.serve_forever, args=(.02,), daemon=True)
            worker.start()

            def call(method, route):
                with closing(HTTPConnection(*server.server_address, timeout=5)) as http:
                    http.request(method, server.base + route, '{}' if method == 'POST' else None,
                                 {'Content-Type': 'application/json'})
                    with http.getresponse() as response:
                        return response.status, json.loads(response.read())

            try:
                self.assertTrue(call('GET', 'options')[1]['pythonista'])
                self.assertEqual(call('GET', 'geolocation')[0], 404)
                self.provider.start_updates.assert_not_called()
                self.assertEqual(call('POST', 'geolocation')[1]['latitude'], 0)
                native.return_value = False
                self.assertEqual(call('POST', 'geolocation'), (200, {'native': False}))
                self.provider.start_updates.assert_called_once_with()
                self.assertEqual(list(Path(folder).iterdir()), [])
            finally:
                server.shutdown()
                worker.join()

    @unittest.skipUnless(shutil.which('node'), 'Install Node for desktop geolocation tests')
    def test_offline_zone_lookup(self):
        js = """
          const assert = require('node:assert/strict');
          global.window = {};
          global.options = {pythonista:true};
          global.request = async () => ({latitude:27.7172,longitude:85.3240});
          global.tzlookup = require('./mobile_app/tz.js');
          require('./mobile_app/geolocation.js');
          const {zoneFor, fill} = window.GeoLocation;
          for(const location of Object.values(require('./config.json').locations)) {
            if (['Milano','Cavriglia','Lozio'].includes(location.name)) {
              assert.equal(zoneFor(location.latitude,location.longitude),'Europe/Rome');
            }
          }
          for(const [lat,lon,zone] of [
            [0,0,'Etc/GMT'], [40.71,-74,'America/New_York'], [35.68,139.76,'Asia/Tokyo'],
            [-31.55,159.08,'Australia/Lord_Howe'], [-43.95,-176.55,'Pacific/Chatham'],
            [1.87,-157.4,'Pacific/Kiritimati'], [21.3,-157.85,'Pacific/Honolulu'],
            [91,0,''], [-90,-181,''], ['',0,''], [null,null,''], [0,Infinity,'']
          ]) assert.equal(zoneFor(lat,lon),zone);
          (async () => {
            process.env.TZ = 'Europe/Rome';
            assert.equal((await fill()).timezone,'Asia/Kathmandu');
            global.tzlookup = () => { throw Error('unavailable'); };
            assert.equal(zoneFor(45,9),'');
            assert.equal((await fill()).timezone,'Europe/Rome');
          })().catch(error => {console.error(error);process.exit(1)});
        """
        subprocess.run(['node', '-e', js], cwd=Path(__file__).resolve().parents[1],
                       check=True, timeout=10)

    @unittest.skipUnless(shutil.which('node'), 'Install Node for desktop geolocation tests')
    def test_webview_position_and_device_zone(self):
        js = """
          const assert = require('node:assert/strict');
          global.window = {};
          global.options = {pythonista:false};
          const coords = {latitude:-45,longitude:0,accuracy:3,altitude:300};
          const success = (ok,fail,opts) => {
            assert.equal(opts.maximumAge,0);
            ok({coords, timestamp:Date.now()});
          };
          const gps = {getCurrentPosition:success};
          Object.defineProperty(global,'navigator',{value:{geolocation:gps}});
          process.env.TZ = 'Asia/Kathmandu';
          require('./mobile_app/geolocation.js');
          const {fill, deviceZone} = window.GeoLocation;
          (async () => {
            assert.match(deviceZone(),/^Asia\\/Kat(h)?mandu$/);
            assert.deepEqual(await fill(),{latitude:-45,longitude:0,accuracy:3,timezone:deviceZone()});
            gps.getCurrentPosition = ok => ok({coords,timestamp:Date.now()-40000});
            await assert.rejects(fill(), /timed out/);
            for(const code of [1,2,3]){
              gps.getCurrentPosition = (ok, fail) => fail({code});
              await assert.rejects(fill(), /manually/);
            }
            delete gps.getCurrentPosition;
            await assert.rejects(fill(), /unavailable/);
            options.pythonista = true;
            global.request = async (path, body) => {
              assert.equal(path,'geolocation');
              assert.deepEqual(body,{});
              return {latitude:90,longitude:180,elevation:302};
            };
            assert.equal((await fill()).elevation,302);
            global.request = async () => ({latitude:1,longitude:NaN});
            await assert.rejects(fill(), /Invalid GPS/);
            global.request = async () => ({native:false});
            gps.getCurrentPosition = success;
            global.Intl = null;
            assert.equal((await fill()).timezone,'');
          })().catch(error => {console.error(error);process.exit(1)});
        """
        subprocess.run(['node', '-e', js], cwd=Path(__file__).resolve().parents[1],
                       check=True, timeout=10)
