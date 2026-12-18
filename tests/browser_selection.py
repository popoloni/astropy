"""Reproduce the two reported upgrade failures in a reused Python interpreter.

Run with an extracted TEST_PROJECT (the release runner supplies this). An
optional PREVIOUS_PROJECT points to a trusted extracted 1.3 or 1.4 phone
project for an in-place upgrade rehearsal. Only temporary copies are run.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

NOW = datetime(2026, 12, 17, 18, 45, tzinfo=timezone.utc)
PASSENGER = 'Milano · Vespera Passenger · Alt/Az'
MINI = 'Lozio · Dwarf Mini · EQ'


def exercise(browser, root):
    errors, results = [], {}
    state = root / 'astroscope-display.json'
    store = root / 'observatory.json'
    original = b'{"version":1,"revision":42,"setups":{}}'
    script = root / 'mobile_app/main.py'

    class View:
        def load_url(self, url):
            self.url = url

        def present(self, mode, **kwargs):
            assert mode == 'fullscreen'

        def wait_modal(self):
            if stage == 'previous':
                return  # Keep the older imports cached as the iOS host can do.
            assert sys.modules['config.session'].ROOT == root
            ctx = browser.new_context(viewport={'width': 390, 'height': 750}, has_touch=True,
                                      is_mobile=True, timezone_id='Europe/Rome')
            try:
                page = ctx.new_page()
                page.clock.set_fixed_time(NOW)
                page.set_default_timeout(30000)
                page.on('pageerror', lambda e: errors.append(str(e)))
                if stage == 'offline':
                    page.route('**/wiki.js', lambda r: r.abort())
                with patch.object(sys.modules['utilities.time_sim'], 'SIMULATED_DATETIME', NOW):
                    visit(page, self.url)
                assert not errors, errors
            finally:
                ctx.close()

    def visit(page, url):
        loc = page.locator
        page.goto(url)
        expect(loc('#results')).to_be_visible(timeout=45000)
        pick = loc('[data-sk=pick]')

        def tab(name):
            loc('[data-tab='+name+']').tap()

        def saved(**wanted):
            for _ in range(120):
                prefs = json.loads(state.read_text()).get('preferences', {})
                if all(prefs.get(k) == v for k, v in wanted.items()):
                    return
                page.wait_for_timeout(50)
            raise AssertionError((wanted, prefs))

        if stage == 'upgrade':
            expect(loc('#site')).to_have_text(PASSENGER)
            expect(pick).to_have_value('')
            expect(loc('#redLight')).to_have_attribute('aria-pressed','true')
            loc('#redLight').tap()
            expect(loc('#redLight')).to_be_enabled()
            # All catalogue entries and mosaics, including objects with the
            # same sky position. Check both events a native picker can emit.
            results['picker_choices'] = pick.evaluate("""el => {
                const names = [...el.options].slice(1).map(o=>o.value);
                for (const name of [...names, '']) {
                    el.value=name;
                    for (const type of ['input','change'])
                        el.dispatchEvent(new Event(type,{bubbles:true}));
                    if (selected !== name || el.value !== name)
                        throw new Error('Wrong sky target for '+name);
                    const target=series.find(t=>t.name===name);
                    if (document.querySelector('#pathChoice').value !== (target ? name : 'all'))
                        throw new Error('Wrong chart selection for '+name);
                }
                return names.length;
            }""")
            assert results['picker_choices'] >= 280
            tab('targets')
            rows = loc('#list > .entry')
            count = rows.count()
            assert count == 57
            children = 0

            def check_row(row):
                summary = row.locator(':scope > summary')
                name = summary.locator('.name').evaluate('el=>el.lastChild.textContent.trim()')
                summary.tap()
                expect(row.locator(':scope > .info')).to_be_visible()
                expect(summary).to_have_attribute('aria-current', 'true')
                expect(loc('#pathChoice')).to_have_value(name)
                expect(row.locator(':scope > .info > .object-ref a[data-wiki]')).to_be_visible()
                assert page.evaluate('selected') == name
                return name

            for i in range(count):
                row = rows.nth(i)
                check_row(row)
                members = row.locator(':scope > .info > .entry')
                for j in range(members.count()):
                    child = members.nth(j)
                    check_row(child)
                    child.locator(':scope > summary').tap()
                    children += 1
                row.locator(':scope > summary').tap()
            assert children > 1
            results.update(rows=count, members=children)
            # Selecting a member, then immediately using the main tab, must
            # have the same effect as the Sky button in the expanded detail.
            group = rows.filter(has_text='Mosaic: M45').first
            check_row(group)
            member = check_row(group.locator(':scope > .info > .entry').last)
            tab('sky')
            expect(pick).to_have_value(member)
            tab('tracks')
            expect(loc('#pathChoice')).to_have_value(member)
            expect(loc('#plots .info')).to_be_visible()
            saved(tab='tracks', selected=member, location='milano', scope='vespera_passenger')
            results['selected_member'] = member

        elif stage == 'offline':
            # Wiki once failed to load from a stale local HTTP handler. A
            # missing enhancement must never block the local target details.
            assert page.evaluate("typeof window.Wiki") == 'undefined'
            expect(loc('#pathChoice')).to_have_value(results['selected_member'])
            expect(loc('#plots .info')).to_be_visible()
            tab('targets')
            summary = loc('#list > .entry > summary').first
            target = summary.locator('.name').evaluate('el=>el.lastChild.textContent.trim()')
            summary.tap()
            expect(loc('#list > .entry[open] > .info')).to_be_visible()
            tab('sky')
            expect(pick).to_have_value(target)
            tab('sky')
            loc('#edit').tap()
            loc('#location').select_option('lozio')
            loc('#scope').select_option('dwarf_mini')
            loc('#mount').select_option('eq')
            loc('#settings button[type=submit]').tap()
            expect(loc('#site')).to_have_text(MINI)
            expect(pick).to_have_value('')
            saved(location='lozio',scope='dwarf_mini',mount='eq',tab='sky')
            results['missing_wiki'] = 'details, charts and sky usable'

        elif stage == 'home':
            expect(loc('#site')).to_have_text(MINI)
            tab('sky')
            loc('#edit').tap()
            expect(loc('#homeRig')).to_contain_text('Milano · Vespera Passenger')
            loc('#homeRig').tap()
            loc('#settings button[type=submit]').tap()
            expect(loc('#site')).to_have_text(PASSENGER)
            expect(pick).to_have_value('')
            saved(location='milano',scope='vespera_passenger',mount='altaz',tab='sky')
        else:
            expect(loc('#site')).to_have_text(PASSENGER)
            expect(pick).to_have_value('')
            results['after_restart'] = loc('#site').inner_text()

    def install(source):
        shutil.copytree(source, root, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__', 'observatory.json',
                                                     'astroscope-display.json'))

    with patch.dict(sys.modules, ui=SimpleNamespace(WebView=View)):
        if os.getenv('PREVIOUS_PROJECT'):
            stage = 'previous'
            install(Path(os.environ['PREVIOUS_PROJECT']))
            runpy.run_path(str(script), run_name='__main__')
            results['cached_previous_project'] = True
        install(Path(os.environ['TEST_PROJECT']))
        store.write_bytes(original)
        state.write_text('{"red":true}')
        for stage in ['upgrade','offline','home','restart']:
            runpy.run_path(str(script), run_name='__main__')
            assert store.read_bytes() == original
            print(stage, 'passed', flush=True)
    return dict(results, page_errors=errors, observatory_unchanged=True)


if __name__ == '__main__':
    expect.set_options(timeout=30000)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
        try:
            result = exercise(browser, Path(tmp).resolve() / 'phone')
        finally:
            browser.close()
    report = json.dumps(result, indent=2, ensure_ascii=False)
    if os.getenv('CAPTURE_DIR'):
        dest = Path(os.environ['CAPTURE_DIR'])
        dest.mkdir(exist_ok=True, parents=True)
        (dest / 'selection.json').write_text(report, encoding='utf-8')
    print(report)
