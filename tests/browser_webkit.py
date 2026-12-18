"""Optional WebKitGTK test on a Linux desktop with WebKitWebDriver on PATH.

Run under Xvfb or an existing display. Set TEST_PROJECT to the extracted
AstroScope_Balcony folder to check a phone release, and CAPTURE_DIR for evidence.
The test sends WebDriver pointer clicks to MiniBrowser. iOS controls differ.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, os.environ.get('TEST_PROJECT', str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app import ios_app
from utilities import time_sim

TONIGHT = datetime(2026, 12, 17, 18, 45, tzinfo=timezone.utc)
M33 = 'M33 / NGC 598 (Triangulum Galaxy)'


@contextmanager
def site():
    with ios_app.make_server() as server:
        worker = threading.Thread(target=server.serve_forever, args=(.03,), daemon=True)
        worker.start()
        try:
            yield server.url
        finally:
            server.shutdown()
            worker.join()


def wait(check, timeout=10):
    deadline = time.monotonic() + timeout
    while not check():
        if time.monotonic() > deadline:
            raise TimeoutError(check)
        time.sleep(.025)


class Driver:
    def __init__(self, port):
        self.base = 'http://127.0.0.1:%s' % port
        wait(self.ready)
        driver = self.call('/session', {'capabilities': {'alwaysMatch': {'browserName': 'MiniBrowser'}}})
        self.version = driver['capabilities']['browserVersion']
        self.base += '/session/' + driver['sessionId']

    def ready(self):
        try:
            return self.call('/status')['ready']
        except URLError:
            return False

    def call(self, endpoint, data=None, method=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(self.base + endpoint, body, {'Content-Type': 'application/json'}, method=method)
        try:
            with urlopen(req, timeout=40) as response:
                return json.load(response)['value']
        except HTTPError as exc:
            raise AssertionError((endpoint, data, exc.read())) from exc

    def js(self, script, *args):
        return self.call('/execute/sync', {'script': 'return ' + script, 'args': list(args)})

    def click(self, selector):
        if ' option[' not in selector:
            self.js("document.querySelector(arguments[0]).scrollIntoView({block:'center'})", selector)
        item = self.call('/element', {'using': 'css selector', 'value': selector})
        self.call('/element/' + item['element-6066-11e4-a52e-4f735466cecf'] + '/click', {})

    def tap(self, x, y):
        self.call('/actions', {'actions': [{
            'type': 'pointer', 'id': 'pointer', 'parameters': {'pointerType': 'mouse'},
            'actions': [
                {'type': 'pointerMove', 'x': round(x), 'y': round(y), 'duration': 0},
                {'type': 'pointerDown', 'button': 0},
                {'type': 'pointerUp', 'button': 0},
            ],
        }]})

    def pick(self, selector, name):
        self.click(selector + ' option[value=' + json.dumps(name) + ']')
        assert self.js("document.querySelector(arguments[0]).value", selector) == name

    def loaded(self):
        wait(lambda: self.js("!document.querySelector('#results').hidden && "
                             "document.querySelector('#status').hidden"), timeout=55)

    def open(self, url):
        self.call('/window/rect', {'width': 430, 'height': 935})
        self.call('/url', {'url': url})
        self.js("window.testErrors=[]")
        self.js("window.addEventListener('error',e=>testErrors.push(e.message))")
        self.loaded()

    def snapshot(self, name):
        if os.getenv('CAPTURE_DIR'):
            file = Path(os.environ['CAPTURE_DIR']) / (name + '.png')
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(base64.b64decode(self.call('/screenshot')))


@contextmanager
def browser():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    with subprocess.Popen(['WebKitWebDriver', '--host=127.0.0.1', '--port=' + str(port)]) as process:
        try:
            d = Driver(port)
            try:
                yield d
            except Exception:
                print(d.js('document.body.innerText.slice(0,1000)'))
                print(d.js('window.testErrors'))
                d.snapshot('error')
                raise
            finally:
                d.call('', method='DELETE')
        finally:
            process.terminate()


def run():
    report = {}
    with site() as url, browser() as d:
        report['webkitgtk'] = d.version
        d.open(url)
        report['size'] = d.js('[innerWidth,innerHeight]')
        report['launch'] = d.js("[plan.siteId, plan.scopeId, plan.mount, plan.date, tab, selected]")
        assert report['launch'] == ['milano', 'vespera_passenger', 'altaz', '2026-12-17', 'sky', '']
        print('Ready', report, flush=True)
        wait(lambda: d.js("document.querySelector('[data-sk=notice]').innerText===''"))
        # Observe positions on the canvas without modifying the app's hit testing.
        d.js("""(() => {
            const canvas = document.querySelector('#sky canvas');
            const ctx = canvas.getContext('2d');
            const text = ctx.fillText;
            window.mapLabels = {};
            ctx.fillText = function(label,x,y,...rest) {
                const b = canvas.getBoundingClientRect();
                mapLabels[label] = [b.left+x+this.measureText(label).width/2,b.top+y-6];
                return text.call(this,label,x,y,...rest);
            };
            const t=document.querySelector('[data-sk=time]');
            t.value = 355;
            t.dispatchEvent(new Event('input'));
        })()""")
        # On 1.4 the centre of "NGC 2396" selected the nearer NGC 2539.
        # Alternate labels cover systems with different font widths.
        wait(lambda: d.js("Object.keys(mapLabels).length>5"))
        label = d.js("""['NGC 2396','NGC 1981','NGC 2232','NGC2264','NGC2281']
            .find(k=>mapLabels[k])""")
        assert label, d.js("Object.keys(mapLabels)")
        d.snapshot('start')
        d.tap(*d.js('mapLabels[arguments[0]]', label))
        report['label'] = label
        report['picked'] = d.js("document.querySelector('[data-sk=pick]').value")
        assert label.replace(' ', '') in report['picked'].replace(' ', ''), report
        wait(lambda: d.js("!document.querySelector('[data-sk=frame]').hidden"))
        d.snapshot('selected')
        # Independently project the 23:09 CET M44 position (alt 33.4°, az 95.1°)
        # onto the zenith-centred 194° all-sky view. Click its ring, not its name.
        d.pick('[data-sk=pick]', '')
        wait(lambda: d.js("document.querySelector('[data-sk=angle]').innerText.includes('194.0°')"))
        ring = d.js("""(() => {
            const b=document.querySelector('#sky canvas').getBoundingClientRect();
            const r=Math.PI/180;
            const radius=Math.min(b.width,b.height)/2 * Math.tan((90-33.4)*r/2)/Math.tan(194*r/4);
            return [b.left+b.width/2-radius*Math.sin(95.1*r), b.top+b.height/2-radius*Math.cos(95.1*r)];
        })()""")
        d.tap(*ring)
        report['ring'] = d.js("selected")
        assert report['ring'] == 'M44 / NGC 2632', report
        d.pick('[data-sk=pick]', M33)
        assert d.js("selected") == M33
        d.click('[data-tab=tracks]')
        assert d.js("document.querySelector('#pathChoice').value") == M33
        assert d.js("document.querySelector('#plots .info')!=null")
        d.snapshot('chart')
        d.click('[data-tab=targets]')
        assert d.js("document.querySelector('#sort').value") == 'opening'
        count = d.js("document.querySelectorAll('#list > .entry').length")
        assert count == 57, count
        for i in range(count):
            row = '#list > .entry:nth-child(%d)' % (i+1)
            summary = row + ' > summary'
            d.click(summary)
            wait(lambda: d.js('!!document.querySelector(arguments[0])', row + '[open] > .info'))
            assert d.js("""(() => {
                const s = document.querySelector(arguments[0]);
                const name = s.querySelector('.name').lastChild.textContent.trim();
                return s.getAttribute('aria-current') === 'true'
                    && selected === name && document.querySelector('#pathChoice').value === name;
            })()""", summary), (i, d.js("selected"))
            if not i:
                d.snapshot('detail')
            d.click(summary)
            assert not d.js('document.querySelector(arguments[0]).open', row)
        report['targets_selected'] = count
        print('Opened all', count, flush=True)
        last = d.js("selected")
        d.click('[data-tab=sky]')
        assert d.js("document.querySelector('[data-sk=pick]').value") == last
        d.click('[data-tab=targets]')
        d.click('#edit')
        d.pick('#location', 'lozio')
        d.pick('#scope', 'dwarf_mini')
        d.pick('#mount', 'eq')
        d.click('#settings [type=submit]')
        d.loaded()
        d.pick('#sort', 'name')
        expected = ['lozio', 'dwarf_mini', 'eq', 'targets', 'name']
        check = "[plan.siteId,plan.scopeId,plan.mount,tab,document.querySelector('#sort').value]"
        assert d.js(check) == expected
        assert d.js("window.testErrors") == []
        wait(lambda: json.loads(ios_app.display_file().read_text())['preferences']['sort'] == 'name')
    with site() as url, browser() as d:
        d.open(url)
        report['relaunch'] = d.js(check)
        assert report['relaunch'] == expected
        d.snapshot('resume')
        d.click('#edit')
        d.click('#homeRig')
        d.click('#settings [type=submit]')
        d.loaded()
        report['restored'] = d.js(check)
        assert report['restored'] == ['milano', 'vespera_passenger', 'altaz', 'targets', 'name']
        assert d.js("window.testErrors") == []
        d.snapshot('milano')
    print(json.dumps(report, ensure_ascii=False))
    if os.getenv('CAPTURE_DIR'):
        (Path(os.environ['CAPTURE_DIR']) / 'webkit.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp) / 'observatory.json'), patch.object(
            time_sim, 'SIMULATED_DATETIME', TONIGHT):
        run()
