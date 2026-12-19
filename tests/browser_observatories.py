"""Desktop Playwright tour of observatory management in the portable app.

Run with TEST_PROJECT set to an extracted phone project and CAPTURE_DIR for
manual screenshots. Both server launches share only a temporary profile store.
The browser's location sensor and permissions are simulated, never the API.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
from unittest.mock import patch
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, os.environ.get('TEST_PROJECT', str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app import ios_app
from utilities import time_sim


EVENING = datetime(2026, 12, 17, 18, 45, tzinfo=timezone.utc)
TURIN = dict(latitude=45.070312, longitude=7.686923, accuracy=12)
NYC = dict(latitude=40.7128, longitude=-74.006, accuracy=8)
SITE = 'Turin observatory'


@contextmanager
def visit(browser, dest, shots):
    errors = []

    def offline(route):
        if urlsplit(route.request.url).hostname == '127.0.0.1':
            return route.continue_()
        errors.append(route.request.url)
        return route.abort()

    with ios_app.make_server() as server:
        worker = threading.Thread(target=server.serve_forever, args=(.03,), daemon=True)
        worker.start()
        context = browser.new_context(viewport={'width': 430, 'height': 834}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, timezone_id='Europe/Rome',
                                      geolocation=NYC, permissions=[])
        context.route('**/*', offline)
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(45000)
        ui = Tour(page, dest, shots)
        try:
            page.goto(server.url)
            ui.ready()
            yield ui
            assert not errors, errors
        except Exception:
            if dest:
                page.screenshot(path=str(dest / 'failure.png'))
            print(page.locator('body').inner_text()[:1000], errors, flush=True)
            raise
        finally:
            context.close()
            server.shutdown()
            worker.join()


class Tour:
    def __init__(self, page, dest, shots):
        self.page, self.dest, self.shots = page, dest, shots
        self.loc = page.locator

    def tap(self, selector):
        self.loc(selector).tap()

    def ready(self):
        expect(self.loc('#results')).to_be_visible()
        expect(self.loc('#status')).to_be_hidden()
        expect(self.loc('#retry')).to_be_hidden()
        expect(self.loc('#edit')).to_be_enabled()

    def setup(self):
        if self.loc('#settings').is_hidden():
            self.tap('#edit')
        expect(self.loc('#settings')).to_be_visible()

    def manager(self):
        self.setup()
        self.tap('#manageObservatories')
        expect(self.loc('#obsSite')).to_be_visible()

    def shot(self, name, caption, top='header'):
        expect(self.loc('#toast')).to_be_hidden(timeout=7000)
        self.loc(top).evaluate("""node => {
          document.activeElement.blur();
          const pane = document.getElementById('scrollPane');
          pane.scrollTop += node.getBoundingClientRect().top - pane.getBoundingClientRect().top - 6;
        }""")
        self.page.wait_for_timeout(200)
        self.fits()
        if self.dest:
            self.page.screenshot(path=str(self.dest / (name + '.png')))
        print(name, caption, flush=True)
        self.shots[name] = caption

    def fits(self):
        assert self.page.evaluate("""() => {
          const pane = document.getElementById('scrollPane');
          return pane.scrollWidth <= pane.clientWidth + 1 && window.scrollY === 0;
        }""")

    def current(self, kind):
        return self.loc('#obs' + kind).input_value()

    def choose(self, kind, value):
        self.loc('#obs' + kind).select_option(value=value)
        expect(self.loc('#obs' + kind)).to_have_value(value)

    def commit(self, selector='#obsSave'):
        before = session.read_store()['revision']
        with self.page.expect_response(lambda r: r.url.endswith('/observatories')) as response:
            self.tap(selector)
        assert response.value.status == 200, response.value.text()
        expect(self.loc('#obsSite')).to_be_visible()
        assert session.read_store()['revision'] == before + 1

    def named(self, operation, kind, name):
        self.tap('#obs' + operation + kind)
        self.loc('#obsName').fill(name)
        self.commit()
        expect(self.loc('#obs' + kind + ' option:checked')).to_have_text(name)
        return self.current(kind)

    def plan(self, location, balcony, position, scope='vespera_passenger', mount='altaz'):
        self.tap('#settings [type=submit]')
        self.ready()
        assert self.page.evaluate('[plan.siteId,plan.balcony,plan.position,plan.scopeId,plan.mount]') == [
            location, balcony, position, scope, mount]
        return self.page.evaluate('plan.profile.limits')

    def save(self, selector):
        before = self.page.evaluate('plan.revision')
        with self.page.expect_response(lambda r: r.url.endswith('/edit')) as response:
            self.tap(selector)
        assert response.value.status == 200, response.value.text()
        self.ready()
        assert self.page.evaluate('plan.revision') == before + 1

    def opening(self, lower):
        limits = [lower, 74, 225, 315]
        for index, value in enumerate(limits):
            self.loc(f'[data-val="limits.{index}"]').fill(str(value))
        self.save('[data-a=save]')
        assert self.page.evaluate('plan.profile.limits') == limits
        return limits


def protected(ui):
    ui.manager()
    ui.shot('obs-manager', 'Milano, a protected built-in location')
    before = session.read_store()
    for location in ('milano', 'lozio', 'cavriglia'):
        ui.choose('Site', location)
        for kind in ('Site', 'Balcony', 'Position'):
            expect(ui.loc('#obsDelete' + kind)).to_be_hidden()
        # A stale or hand-crafted client cannot bypass the UI's protection.
        reply = ui.page.request.post(ui.page.url + 'observatories',
                                     data=dict(action='delete', kind='site', location=location,
                                               revision=before['revision']))
        assert reply.status == 400 and 'default' in reply.text().lower(), reply.text()
        assert session.read_store() == before
    ui.choose('Site', 'milano')
    ui.tap('#obsEditSite')
    ui.loc('#obsName').fill('Unsaved name')
    ui.tap('#obsCancel')
    ui.tap('#obsKeep')
    expect(ui.loc('#obsName')).to_have_value('Unsaved name')
    ui.tap('#obsCancel')
    ui.tap('#obsDiscard')
    expect(ui.loc('#obsSite option:checked')).to_have_text('Milano')
    assert session.read_store() == before


def location_form(ui):
    loc, ctx = ui.loc, ui.page.context
    ui.tap('#obsAddSite')
    loc('#obsName').fill(SITE)
    ui.tap('#obsGPS')
    expect(loc('#obsError')).to_contain_text(re.compile('denied|manual', re.I))
    # Manual entry works with location permission denied, including decimal commas.
    loc('#obsLatitude').fill('95')
    loc('#obsLongitude').fill('7,6869')
    loc('#obsElevation').fill('239')
    loc('#obsBortle').select_option('8')
    ui.tap('#obsSave')
    expect(loc('#obsError')).to_contain_text('Latitude')
    loc('#obsLatitude').fill('45,0703')
    loc('#obsLongitude').blur()
    expect(loc('#obsTimezone')).to_have_value('Europe/Rome')
    ui.shot('obs-location', 'Manual draft in Turin, Italy, elevation 239 m and Bortle 8')
    # The simulated GPS fix is in a different time zone from the phone.
    ctx.grant_permissions(['geolocation'])
    ui.tap('#obsGPS')
    expect(loc('#obsTimezone')).to_have_value('America/New_York')
    assert float(loc('#obsLongitude').input_value()) < 0
    ctx.set_geolocation(TURIN)
    ui.tap('#obsGPS')
    expect(loc('#obsTimezone')).to_have_value('Europe/Rome')
    expect(loc('#obsGPSStatus')).to_be_visible()
    for field in ('latitude', 'longitude'):
        assert abs(float(loc('#obs' + field.title()).input_value()) - TURIN[field]) < .00001
    ui.shot('obs-gps', 'Simulated Turin GPS fix, accuracy 12 m. Review before saving.')
    ui.commit()
    expect(loc('#obsSite option:checked')).to_have_text(SITE)
    location = ui.current('Site')
    ui.tap('#obsEditSite')
    loc('#obsName').fill('  MILANO ')
    rev = session.read_store()['revision']
    ui.tap('#obsSave')
    expect(loc('#obsError')).to_be_visible()
    assert session.read_store()['revision'] == rev
    loc('#obsName').fill(SITE)
    loc('#obsLatitude').fill('45,0703')
    loc('#obsLongitude').fill('7,6869')
    loc('#obsTimezone').fill('Invalid/Nowhere')
    ui.tap('#obsSave')
    expect(loc('#obsError')).to_contain_text(re.compile('zone', re.I))
    assert session.read_store()['revision'] == rev
    loc('#obsTimezone').fill('Europe/Rome')
    ui.commit()
    assert ui.current('Site') == location
    return location


def viewpoints(ui):
    balcony = ui.named('Add', 'Balcony', 'West')
    assert ui.named('Edit', 'Balcony', 'West balcony') == balcony
    first = ui.current('Position')
    position = ui.named('Add', 'Position', 'Window')
    assert ui.named('Edit', 'Position', 'Window side') == position
    assert len({'main', first, position}) == 3
    ui.shot('obs-position', 'West balcony and Window side tripod position', '#observatories')
    ui.tap('#obsUse')
    expect(ui.loc('#settings')).to_be_visible()
    expect(ui.loc('#balconySelect')).to_have_value(balcony)
    expect(ui.loc('#position')).to_have_value(position)
    expect(ui.loc('#bortle')).to_have_value('8')
    ui.shot('obs-setup', 'The selected balcony and tripod position in Setup', '#settings')
    return balcony, first, position


def profiles(ui, location, balcony, first, position):
    # The site is shared. Each tripod position, scope and mount has its own opening.
    key = location, balcony, position
    untouched = ui.plan(*key)
    assert ui.page.evaluate('[plan.latitude,plan.longitude,plan.bortle,plan.elevation]') == [
        45.0703, 7.6869, 8, 239]
    expect(ui.loc('#site')).to_contain_text('Window side')
    ui.tap('[data-tab=balcony]')
    passenger = ui.opening(12)
    ui.setup()
    ui.loc('#scope').select_option('dwarf_mini')
    assert ui.plan(*key, 'dwarf_mini') == untouched
    mini = ui.opening(23)
    ui.setup()
    ui.loc('#mount').select_option('eq')
    assert ui.plan(*key, 'dwarf_mini', 'eq') == untouched
    polar = ui.opening(34)
    ui.tap('[data-tab=schedule]')
    ui.tap('#planModes [data-view=ledger]')
    ui.loc('#planTools [name=minutes]').fill('2')
    ui.save('#planTools [type=submit]')
    assert ui.page.evaluate('plan.log[0].seconds') == 120
    ui.setup()
    ui.loc('#position').select_option(first)
    assert ui.plan(location, balcony, first, 'dwarf_mini', 'eq') == untouched
    assert ui.page.evaluate('plan.log') == []
    ui.tap('[data-tab=balcony]')
    ui.opening(42)
    ui.setup()
    ui.loc('#balconySelect').select_option('main')
    assert ui.plan(location, 'main', 'main', 'dwarf_mini', 'eq') == untouched
    ui.setup()
    ui.loc('#balconySelect').select_option(balcony)
    ui.loc('#position').select_option(position)
    ui.loc('#mount').select_option('altaz')
    assert ui.plan(*key, 'dwarf_mini') == mini
    ui.setup()
    ui.loc('#scope').select_option('vespera_passenger')
    assert ui.plan(*key) == passenger
    ui.setup()
    ui.loc('#scope').select_option('dwarf_mini')
    ui.loc('#mount').select_option('eq')
    assert ui.plan(*key, 'dwarf_mini', 'eq') == polar
    assert ui.page.evaluate('plan.log[0].seconds') == 120
    ui.page.wait_for_function('!savingView && !queuedView')
    return polar


def transfer(ui, original, position, polar):
    ui.manager()
    assert ui.current('Site') == original and ui.current('Position') == position
    ui.tap('#obsExport')
    expect(ui.loc('#obsJSON')).to_be_visible()
    backup = ui.loc('#obsJSON').input_value()
    ui.shot('obs-backup', 'One location, both balconies, all positions and their saved records')
    with ui.page.expect_download() as downloaded:
        ui.tap('#obsDownload')
    raw = downloaded.value.path().read_bytes()
    assert json.loads(backup) == json.loads(raw)
    exported = json.loads(raw)
    assert exported['site']['name'] == SITE
    assert len(exported['site']['balconies']) == 2 and len(exported['setups']) == 4
    ui.tap('#obsCancel')

    # A bad text import must leave the backup and current selection intact.
    ui.tap('#obsImport')
    before = session.read_store()
    ui.loc('#obsJSON').fill('{')
    ui.tap('#obsSave')
    expect(ui.loc('#obsError')).to_contain_text('JSON')
    bad = json.loads(raw)
    bad['setups'][-1]['data']['profile']['limits'][0] = 95
    ui.loc('#obsJSON').fill(json.dumps(bad))
    ui.tap('#obsSave')
    expect(ui.loc('#obsError')).to_be_visible()
    assert session.read_store() == before

    # A file import must add a separate site even when its name already exists.
    ui.loc('#obsFile').set_input_files(dict(name='portable.json', mimeType='application/json', buffer=raw))
    expect(ui.loc('#obsJSON')).to_have_value(backup)
    ui.commit()
    restored = ui.current('Site')
    assert restored != original
    expect(ui.loc('#obsSite option:checked')).to_have_text(SITE + ' (2)')
    ui.choose('Balcony', exported['site']['balconies'][1]['id'])
    ui.choose('Position', position)
    ui.tap('#obsUse')
    assert ui.plan(restored, exported['site']['balconies'][1]['id'], position,
                   'dwarf_mini', 'eq') == polar
    assert ui.page.evaluate('plan.log[0].seconds') == 120
    ui.manager()
    ui.tap('#obsDeleteSite')
    ui.commit('#obsConfirm')
    expect(ui.loc('#obsSite')).to_have_value('milano')
    assert not any(key.startswith(restored + '/') for key in session.read_store()['setups'])
    ui.choose('Site', original)


def copies_and_deletion(ui, original, balcony, position):
    # Duplicate keeps the optics but never credits another setup's logbook.
    duplicate = ui.named('Duplicate', 'Site', 'Turin copy')
    assert duplicate != original
    ui.choose('Balcony', balcony)
    ui.choose('Position', position)
    ui.tap('#obsExport')
    expect(ui.loc('#obsJSON')).to_be_visible()
    rigs = json.loads(ui.loc('#obsJSON').input_value())['setups']
    assert len(rigs) == 4 and all('log' not in row['data'] for row in rigs)
    ui.tap('#obsCancel')
    for kind, name in [('Position', 'Tripod copy'), ('Balcony', 'Balcony copy')]:
        copy = ui.named('Duplicate', kind, name)
        ui.tap('#obsDelete' + kind)
        ui.commit('#obsConfirm')
        assert copy != ui.current(kind)
    ui.tap('#obsDeleteSite')
    expect(ui.loc('#obsTitle')).to_contain_text('Turin copy')
    ui.shot('obs-delete', 'Confirm or cancel permanent removal of the duplicate location')
    before = session.read_store()
    ui.tap('#obsCancel')
    assert session.read_store() == before and ui.current('Site') == duplicate
    ui.tap('#obsDeleteSite')
    ui.commit('#obsConfirm')
    expect(ui.loc('#obsSite')).to_have_value('milano')
    ui.tap('#obsUse')
    ui.loc('#scope').select_option('vespera_passenger')
    assert ui.plan('milano', 'main', 'main') == [19, 70, 75, 150]
    assert set(session.site_directory()) == {'milano', 'lozio', 'cavriglia', original}


def run(browser, dest):
    # Simulate upgrading from an old installation with a non-default opening.
    legacy = dict(version=1, revision=3, setups={
        'milano/vespera_passenger/altaz': {'profile': dict(mode='rect', limits=[19, 70, 75, 150])}})
    session.STORE.write_text(json.dumps(legacy), encoding='utf8')
    shots = {}
    with visit(browser, dest, shots) as ui:
        assert ui.page.evaluate('plan.profile.limits') == [19, 70, 75, 150]
        protected(ui)
        location = location_form(ui)
        balcony, first, position = viewpoints(ui)
        polar = profiles(ui, location, balcony, first, position)
    with visit(browser, dest, shots) as ui:
        assert ui.page.evaluate('[plan.siteId, plan.balcony, plan.position, plan.scopeId, plan.mount, '
                                'plan.profile.limits, plan.log[0].seconds]') == [
            location, balcony, position, 'dwarf_mini', 'eq', polar, 120]
        transfer(ui, location, position, polar)
        copies_and_deletion(ui, location, balcony, position)
        ui.manager()
        ui.page.set_viewport_size(dict(width=320, height=640))
        ui.fits()
        ui.tap('#obsAddSite')
        ui.fits()
    return dict(screens=shots, relaunch=True, protected=['milano', 'lozio', 'cavriglia'],
                legacy_opening=True, rigs=4, gps='simulated', external_requests_sent=0)


def main():
    directory = os.getenv('CAPTURE_DIR')
    dest = Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
    expect.set_options(timeout=60000)
    with tempfile.TemporaryDirectory() as tmp, patch.object(session, 'STORE', Path(tmp) / 'observatory.json'), \
            patch.object(time_sim, 'SIMULATED_DATETIME', EVENING), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
        try:
            result = dict(run(browser, dest), chromium=browser.version)
            if dest:
                (dest / 'observatories.json').write_text(json.dumps(result, indent=2), encoding='utf8')
            print(json.dumps(result), flush=True)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
