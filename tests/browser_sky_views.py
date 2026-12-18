"""Reproduce the mobile Fit FOV workflow using the real offline sky atlas.

Desktop only. Run python3 tests/browser_sky_views.py with Playwright and
Chromium. BROWSER_PATH can point to Chromium and TEST_PROJECT to an extracted
phone build. The local server uses a temporary observatory file.
"""
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, os.environ.get('TEST_PROJECT', str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app.ios_app import make_server


def exercise(page):
    page.set_default_timeout(45000)
    page.locator('#results').wait_for()
    checks = []

    def sky(key):
        return page.locator(f'[data-sk={key}]')

    def check_view(span, follow):
        # A pan or target change can move the pointing without changing the
        # zoom text. Wait for the queued paint before sampling the readout.
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")
        expect(sky('angle')).to_contain_text(f'· {span:.1f}° view')
        expect(sky('lock')).to_have_attribute('aria-pressed', str(follow).lower())
        return sky('angle').inner_text()

    def setup(location, scope, mount):
        page.locator('#edit').tap()
        page.select_option('#location', location)
        page.select_option('#scope', scope)
        page.select_option('#mount', mount)
        page.fill('#date', '2026-12-17')
        page.locator('#date').blur()
        page.locator('#settings button[type=submit]').tap()
        page.locator('#results').wait_for()
        assert page.evaluate('[plan.siteId,plan.scopeId,plan.mount,plan.date]') == [
            location, scope, mount, '2026-12-17']
        if not sky('pick').is_visible():
            page.locator('[data-tab=sky]').tap()
        # A changed setup reopens the dome. The previous instrument's
        # frame and tracked target must not leak into this overview.
        expect(sky('pick')).to_have_value('')
        check_view(194, False)
        expect(sky('frame')).to_be_hidden()
        expect(sky('info')).to_contain_text(page.evaluate('plan.scope'))
        return math.hypot(*page.evaluate('plan.scopeFov')) * 1.6

    def choose(sweep):
        name, field = page.evaluate("""wanted => {
            const t = plan.targets.find(obj =>
              obj.imaging.field.some((v,i)=>v>plan.scopeFov[i]+1e-4)===wanted);
            return [t.name,t.imaging.field];
        }""", sweep)
        sky('pick').select_option(name)
        expect(sky('pick')).to_have_value(name)
        assert sky('sweep').is_visible() == sweep
        return math.hypot(*field) * 1.6

    def fits_width():
        assert page.locator('.sk-views').evaluate("""group => {
            const buttons = [...group.querySelectorAll('button:not([hidden])')];
            const boxes = buttons.map(b => b.getBoundingClientRect());
            return boxes.every((r,i) => r.width>=44 && r.height>=44 &&
               r.left>=0 && r.right<=innerWidth &&
               buttons[i].scrollWidth<=buttons[i].clientWidth+1 &&
               (!i || boxes[i-1].right<r.left));
        }""")

    for site, scope, mount in [('milano', 'dwarf_mini', 'altaz'),
                               ('milano', 'vespera_passenger', 'altaz'),
                               ('lozio', 'dwarf_mini', 'eq')]:
        native = setup(site, scope, mount)
        choose(False)
        expect(sky('frame')).to_have_text('Fit FOV')
        sky('best').tap()
        full = check_view(97, True)
        minute = sky('time').input_value()
        sky('frame').tap()
        check_view(native, True)
        expect(sky('frame')).to_have_text('Restore')
        fits_width()
        sky('frame').tap()
        assert check_view(97, True) == full
        assert sky('time').input_value() == minute
        checks.append(f'{site} {scope} {mount} • native fit and restore')

        # Following a moving target during a close inspection must not rewind
        # the simulation. The restored view centres the new position.
        sky('in').tap()
        before = check_view(97 * .59, True)
        sky('frame').tap()
        check_view(native, True)
        sky('time').press('Home')
        sky('time').press('PageUp')
        new_time = sky('time').input_value()
        sky('frame').tap()
        assert check_view(97 * .59, True) != before
        assert sky('time').input_value() == new_time
        checks.append(f'{scope} {mount} • tracked zoom and time')

        # Keyboard arrows exercise the same pan handler as a touch drag.
        page.locator('.sk-map canvas').press('ArrowRight')
        custom = check_view(97 * .59, False)
        sky('frame').tap()
        check_view(native, True)
        sky('time').press('End')
        sky('frame').tap()
        assert check_view(97 * .59, False) == custom
        checks.append(f'{scope} {mount} • unlocked camera and advancing time')

        sky('dome').tap()
        dome = check_view(194, False)
        sky('frame').tap()
        check_view(native, True)
        sky('frame').tap()
        assert check_view(194, False) == dome
        sky('default').tap()
        check_view(97, True)
        sky('frame').tap()
        sky('dome').tap()
        assert check_view(194, False) == dome
        sky('default').tap()
        check_view(97, True)
        expect(sky('frame')).to_have_text('Fit FOV')
        checks.append(f'{scope} {mount} • All sky and Default')

        if mount == 'eq' or scope == 'vespera_passenger':
            mosaic = choose(True)
            sky('best').tap()
            sky('in').tap()
            tracked = check_view(97 * .59, True)
            sky('frame').tap()
            check_view(native, True)
            sky('sweep').tap()
            check_view(mosaic, True)
            expect(sky('frame')).to_have_text('Fit FOV')
            expect(sky('sweep')).to_have_text('Restore')
            for width, height in [(320, 568), (834, 365), (430, 834)]:
                page.set_viewport_size(dict(width=width, height=height))
                fits_width()
            sky('sweep').tap()
            assert check_view(97 * .59, True) == tracked
            sky('sweep').tap()
            check_view(mosaic, True)
            choose(False)
            check_view(native, True)
            expect(sky('frame')).to_have_text('Restore')
            sky('frame').tap()
            check_view(97 * .59, True)
            checks.append(f'{scope} {mount} • sweep, rotation and selection')

        # Force a redraw with Fit active. No camera state from a different
        # telescope or balcony should leak into the next setup.
        sky('default').tap()
        sky('frame').tap()
        check_view(native, True)

    sky('live').tap()
    expect(sky('when')).to_have_text('Live')
    sky('frame').tap()
    check_view(97, True)
    expect(sky('when')).to_have_text('Live')
    sky('play').tap()
    sky('frame').tap()
    check_view(native, True)
    expect(sky('when')).to_have_text('Playing')
    sky('frame').tap()
    check_view(97, True)
    expect(sky('when')).to_have_text('Playing')
    sky('best').tap()
    expect(sky('when')).to_have_text('Night')
    checks.append('Live and Play state preserved')

    sky('frame').tap()
    page.locator('[data-tab=targets]').tap()
    page.locator('[data-tab=sky]').tap()
    check_view(97, True)
    expect(sky('frame')).to_have_text('Fit FOV')
    checks.append('Reopen with a fresh view')
    return checks


def main():
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp) / 'observatory.json'), make_server() as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
                try:
                    page = browser.new_page(viewport={'width': 430, 'height': 834},
                                            is_mobile=True, has_touch=True)
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    page.goto(server.url)
                    checks = exercise(page)
                    assert not errors, errors
                    print(json.dumps(dict(chromium=browser.version, passed=checks), indent=2))
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == '__main__':
    main()
