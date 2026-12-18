"""Desktop release tour for a first launch, relaunch and external links.

Each restart uses a fresh browser context and a fresh local server. Only a
temporary copy of the user's display settings survives between runs. Mock the
clock in both runtimes and intercept all outgoing navigation before networking.
"""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, os.environ.get('TEST_PROJECT', str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app import ios_app
from utilities import time_sim

TONIGHT = datetime(2026, 12, 17, 18, 45, tzinfo=timezone.utc)  # 19:45 CET
PORTRAIT = {'width': 430, 'height': 834}
GALAXY = 'M33 / NGC 598 (Triangulum Galaxy)'
MOSAIC = 'Mosaic: M45, NGC1435'


def run(browser, dest):
    errors, external, ports, shots = [], [], [], {}

    def intercept(route):
        req = route.request
        address = urlsplit(req.url)
        if address.hostname == '127.0.0.1':
            return route.continue_()
        # BrowserContext routing catches the first request of a new window.
        # Verify the real destination and privacy headers without contacting it.
        external.append([req.url, req.headers.get('referer')])
        return route.fulfill(status=200, content_type='text/html', body='<title>Intercepted</title>')

    @contextmanager
    def launch(now):
        with patch.object(time_sim, 'SIMULATED_DATETIME', now), ios_app.make_server() as server:
            ports.append(server.server_port)
            worker = threading.Thread(target=server.serve_forever, args=(.03,), daemon=True)
            worker.start()
            ctx = browser.new_context(viewport=PORTRAIT, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, timezone_id='Europe/Rome')
            try:
                ctx.route('**/*', intercept)
                page = ctx.new_page()
                page.clock.set_fixed_time(now)
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.set_default_timeout(45000)
                page.goto(server.url)
                ready(page)
                yield page
                assert not errors, errors
            finally:
                ctx.close()
                server.shutdown()
                worker.join()

    def ready(page):
        expect(page.locator('#results')).to_be_visible()
        expect(page.locator('#status')).to_be_hidden()
        expect(page.locator('#retry')).to_be_hidden()

    def capture(name, label, top=None):
        if top:
            loc(top).first.evaluate("""node => {
              const pane=document.getElementById('scrollPane');
              pane.scrollTop+=node.getBoundingClientRect().top-pane.getBoundingClientRect().top-6;
            }""")
        if name in ('launch-sky', 'sky-full'):
            expect(sk('notice')).to_have_text('')  # Wait for the on-device star catalogue.
        page.wait_for_timeout(350)  # Includes the map's high-resolution redraw.
        assert page.evaluate("""() => {
            const pane=document.getElementById('scrollPane');
            return pane.scrollWidth<=pane.clientWidth+1 && window.scrollY===0;
        }""")
        png = page.screenshot()
        assert Image.open(BytesIO(png)).size == (860, 1668)
        if dest:
            (dest / (name + '.png')).write_bytes(png)
        shots[name] = label
        print(name, label, flush=True)

    def visit(link, article):
        expected = 'https://en.wikipedia.org/wiki/' + article
        expect(link).to_have_attribute('href', expected)
        before = page.url
        with page.context.expect_page(timeout=8000) as popup:
            link.tap()
        child = popup.value
        try:
            child.wait_for_load_state('domcontentloaded')
            assert child.url == expected and child.evaluate('window.opener === null')
            assert external[-1] == [expected, None], external
        finally:
            child.close()
        assert page.url == before

    def stored(**wanted):
        # Wait for the last asynchronous preference write before killing both
        # the WebView and Python server. Never read or change the real store.
        deadline = time.monotonic() + 6
        while True:
            path = ios_app.display_file()
            prefs = json.loads(path.read_text(encoding='utf8')).get('preferences', {}) if path.exists() else {}
            if all(prefs.get(k) == v for k, v in wanted.items()):
                return
            assert time.monotonic() < deadline, (wanted, prefs)
            page.wait_for_timeout(50)

    def sk(k):
        return loc('[data-sk=' + k + ']')

    def check_tab(name):
        expect(loc('[data-tab='+name+']')).to_have_attribute('aria-pressed', 'true')
        expect(loc('#'+name)).to_be_visible()

    def change_tab(name):
        loc('[data-tab='+name+']').tap()
        check_tab(name)

    def full(opened):
        sk('full').tap()
        expect(sk('full')).to_have_attribute('aria-pressed', str(opened).lower())
        expect(loc('.sk-map.sk-full')).to_have_count(int(opened))
        if opened:
            expect(sk('full')).to_be_in_viewport()
            assert loc('.sk-map').evaluate("""el=>{
                const r=el.getBoundingClientRect();
                return r.top<=1 && r.left<=1 && r.width>=innerWidth-1 && r.height>=innerHeight-1;
            }""")

    def snapshot():
        return [sk(k).inner_text() for k in ('angle', 'clock', 'state')] + [
            sk('pick').input_value(), sk('time').input_value(),
            sk('lock').get_attribute('aria-pressed'), sk('frame').inner_text()]

    assert not ios_app.display_file().exists()
    with launch(TONIGHT) as page:
        loc = page.locator
        check_tab('sky')
        assert page.evaluate('[plan.siteId, plan.scopeId, plan.mount, plan.date]') == [
            'milano', 'vespera_passenger', 'altaz', '2026-12-17']
        expect(loc('#date')).to_have_value('')
        expect(sk('pick')).to_have_value('')
        expect(sk('state')).to_have_text('Sky overview')
        expect(sk('clock')).to_contain_text('19:45 CET')
        expect(sk('when')).to_have_text('Live')
        expect(sk('frame')).to_be_hidden()
        expect(sk('lock')).to_be_hidden()
        expect(sk('best')).to_be_disabled()
        expect(loc('#sky a[data-wiki]')).to_have_count(0)
        expect(sk('angle')).to_contain_text('194.0°')
        expect(sk('full')).to_be_in_viewport()
        expect(loc('#sky canvas')).to_be_in_viewport(ratio=.98)
        capture('launch-sky', 'First opening · Milano · Vespera Passenger · Alt/Az · 19:45 CET · no target')
        change_tab('targets')
        expect(loc('#sort')).to_have_value('opening')
        # Check actual row order, including targets visible at evening twilight.
        starts = page.evaluate("""() => {
          const times = new Map(plan.targets.map(t => [t.name,t.windows[0][0]]));
          return [...document.querySelectorAll('#list > .entry > summary .name')].map(
            node => times.get(node.lastChild.textContent.trim()));
        }""")
        assert len(set(starts)) > 1 and starts == sorted(starts)
        capture('launch-order', f'First visible · {len(starts)} rows in ascending opening time', '#targets')
        loc('#kind').select_option('groups')
        loc('#query').fill('M45')
        loc('#query').blur()
        group = loc('#list > .entry')
        expect(group).to_have_count(1)
        expect(group.locator('summary').first).to_contain_text(MOSAIC)
        group.locator('summary').first.tap()
        link = group.locator('.info a[data-wiki]').first
        expect(link).to_be_visible()
        capture('wiki-group', 'Mosaic M45, NGC1435 · Wikipedia opens Pleiades, the first member', '#list')
        assert not external, external
        visit(link, 'Pleiades')
        group.locator('[data-go=sky]').first.tap()
        expect(sk('pick')).to_have_value(MOSAIC)
        expect(loc('#sky a[data-wiki]')).to_have_attribute('href', 'https://en.wikipedia.org/wiki/Pleiades')
        sk('pick').select_option('')
        expect(sk('state')).to_have_text('Sky overview')
        expect(loc('#sky a[data-wiki]')).to_have_count(0)
        sk('pick').select_option(GALAXY)
        expect(sk('angle')).to_contain_text('97.0°')
        visit(loc('#sky a[data-wiki]'), 'Triangulum_Galaxy')
        sk('best').tap()
        expect(sk('when')).to_have_text('Night')
        sk('in').tap()
        expect(sk('angle')).to_contain_text('57.2°')
        before = snapshot()
        initial_height = loc('#sky canvas').bounding_box()['height']
        full(True)
        assert loc('#sky canvas').bounding_box()['height'] > initial_height
        capture('sky-full', 'M33 · ' + before[1] + ' · expanded view at 57.2°')
        full(False)
        assert snapshot() == before
        # A fitted field retains its original Restore point even after a
        # rotation, entering and leaving full screen, and red mode.
        sk('frame').tap()
        expect(sk('angle')).to_contain_text('4.8°')
        loc('#redLight').tap()
        expect(loc('#redLight')).to_be_enabled()
        fitted = snapshot()
        full(True)
        page.set_viewport_size({'width': 834, 'height': 430})
        expect(sk('full')).to_be_in_viewport()
        page.wait_for_timeout(250)
        red = Image.open(BytesIO(page.screenshot())).convert('RGB').getextrema()
        assert red[0][1] > 120 and max(red[1][1], red[2][1]) <= 72, red
        full(False)
        page.set_viewport_size(PORTRAIT)
        assert snapshot() == fitted
        sk('frame').tap()
        expect(sk('angle')).to_contain_text('57.2°')
        assert snapshot() == before
        loc('#redLight').tap()
        expect(loc('#redLight')).to_be_enabled()
        sk('lines').tap()
        expect(sk('lines')).to_have_attribute('aria-pressed', 'false')
        loc('#edit').tap()
        loc('#location').select_option('lozio')
        loc('#scope').select_option('dwarf_mini')
        loc('#mount').select_option('eq')
        loc('#settings [type=submit]').tap()
        ready(page)
        sk('pick').select_option(GALAXY)
        change_tab('tracks')
        loc('#chartModes [data-mode=both]').tap()
        change_tab('schedule')
        loc('#strategy').select_option('longest_duration')
        loc('#planModes [data-view=weights]').tap()
        change_tab('balcony')
        loc('#fieldTabs [data-tool=observed]').tap()
        change_tab('targets')
        loc('#kind').select_option('single')
        loc('#sort').select_option('name')
        loc('#query').fill('NGC')
        loc('#query').blur()
        tick = loc('#at option').filter(has_text='21:00').first.get_attribute('value')
        loc('#at').select_option(tick)
        stored(tab='targets', location='lozio', scope='dwarf_mini', mount='eq',
               sort='name', kind='single', query='NGC', at=tick)

    with launch(TONIGHT) as page:
        loc = page.locator
        check_tab('targets')
        expect(loc('#site')).to_have_text('Lozio · Dwarf Mini · EQ')
        expect(loc('#query')).to_have_value('NGC')
        expect(loc('#at')).to_have_value(tick)
        expect(loc('#sort')).to_have_value('name')
        expect(loc('#kind')).to_have_value('single')
        expect(loc('#list > .entry').first).to_be_visible()
        capture('resume', 'New server and browser · Lozio · Mini EQ · Individual · Name · NGC · 21:00 CET', 'header')
        change_tab('tracks')
        expect(loc('#chartModes [data-mode=both]')).to_have_attribute('aria-pressed', 'true')
        change_tab('schedule')
        expect(loc('#planModes [data-view=weights]')).to_have_attribute('aria-pressed', 'true')
        expect(loc('#strategy')).to_have_value('longest_duration')
        change_tab('balcony')
        expect(loc('#fieldTabs [data-tool=observed]')).to_have_attribute('aria-pressed', 'true')
        change_tab('sky')
        expect(sk('pick')).to_have_value(GALAXY)
        expect(sk('lines')).to_have_attribute('aria-pressed', 'false')
        stored(tab='sky')

    with launch(TONIGHT + timedelta(days=1)) as page:
        loc = page.locator
        check_tab('sky')
        assert page.evaluate('plan.date') == '2026-12-18'
        expect(sk('pick')).to_have_value('')
        expect(sk('lines')).to_have_attribute('aria-pressed', 'false')
        expect(loc('#query')).to_have_value('')
        expect(loc('#at')).to_have_value('')
        expect(loc('#sort')).to_have_value('name')
        loc('#edit').tap()
        loc('#date').fill('2026-12-17')
        loc('#date').blur()
        loc('#settings [type=submit]').tap()
        ready(page)
        stored(date='2026-12-17')

    with launch(TONIGHT + timedelta(days=2)) as page:
        loc = page.locator
        check_tab('sky')
        assert page.evaluate('plan.date') == '2026-12-17'
        expect(loc('#date')).to_have_value('2026-12-17')
        expect(sk('pick')).to_have_value('')
        expect(sk('when')).to_have_text('Midpoint')
        assert abs(float(sk('time').input_value()) - page.evaluate('plan.minutes / 2')) < .01

    assert len(set(ports)) > 1 and not session.STORE.exists()
    assert len(external) == 2, external
    return dict(screens=shots, starts=len(ports), fresh_origin=True, page_errors=errors,
                wikipedia_urls=[url[0] for url in external], external_requests_sent=0,
                auto_next_evening='2026-12-18', explicit_evening='2026-12-17')


def main():
    directory = os.getenv('CAPTURE_DIR')
    dest = Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
    expect.set_options(timeout=45000)
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp) / 'observatory.json'), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
        try:
            summary = dict(run(browser, dest), chromium=browser.version)
            if dest:
                (dest / 'preferences.json').write_text(
                    json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf8')
            print(json.dumps(summary, ensure_ascii=False))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
