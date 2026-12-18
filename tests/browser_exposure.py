"""Desktop Playwright checks for the exposure controls in the real phone app.

Run with BROWSER_PATH pointing to Chromium. TEST_PROJECT can be a freshly
extracted iOS release. Set CAPTURE_DIR for screenshots and numerical evidence.
All writes go to a temporary observatory, never to the user's logbook.
"""
import json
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

EVENING = '2026-12-17'
NAME = 'NGC1499 (California Nebula)'
EQ = ('milano', 'dwarf_mini', 'eq')


def exercise(page, dest):
    loc, js = page.locator, page.evaluate
    page.set_default_timeout(60000)
    expect.set_options(timeout=60000)
    captures = {}

    def capture(name, anchor, evidence):
        expect(loc('#toast')).to_be_hidden(timeout=8000)
        expect(loc('#retry')).to_be_hidden()
        expect(loc('#status')).to_be_hidden()
        # Try several phone heights so the shorter single-line camera
        # description and the longer calibration form both fit cleanly.
        height = {'exposure-mini': 852, 'exposure-passenger': 832, 'exposure-custom': 855}
        page.set_viewport_size({'width':430, 'height':height.get(name, 870)})
        loc(anchor).first.evaluate("""el=>{
          const p=document.getElementById('scrollPane');
          const gap=el.matches('.entry')?0:10;
          p.scrollTop+=el.getBoundingClientRect().top-p.getBoundingClientRect().top-gap
        }""")
        page.wait_for_timeout(300)
        assert js("""()=>{
            const p=document.getElementById('scrollPane');
            return p.scrollWidth<=p.clientWidth+1&&window.scrollY===0&&
                   document.getElementById('tabs').getBoundingClientRect().top===0
        }""")
        if dest:
            page.screenshot(path=str(dest / (name+'.png')))
        captures[name] = evidence
        print(name, evidence, flush=True)

    def setup(site, scope, mount):
        loc('#edit').tap()
        loc('#location').select_option(site)
        loc('#scope').select_option(scope)
        loc('#mount').select_option(mount)
        loc('#date').fill(EVENING)
        loc('#date').blur()

    def apply(rig, save=False):
        revision = session.read_store()['revision']
        button = loc('#settings button[type=submit]')
        if save:
            with page.expect_response(lambda r:r.url.endswith('/edit')) as edit:
                button.tap()
            assert edit.value.ok, edit.value.text()
        else:
            button.tap()
        expect(loc('#settings')).to_be_hidden()
        expect(loc('#results')).to_be_visible()
        expect(loc('#edit')).to_be_enabled()
        assert js('[plan.siteId,plan.scopeId,plan.mount,plan.date]') == [*rig, EVENING]
        assert js('plan.revision') == session.read_store()['revision'] == revision + int(save)
        prefs = js('plan.imaging.exposure')
        assert prefs['bortle'] == js('plan.bortle')
        return prefs

    def fill(control, value):
        loc(control).fill(str(value))
        loc(control).blur()

    def valid(control):
        return loc(control).evaluate('x=>x.checkValidity()')

    def target():
        return js('name=>series.find(t=>t.name===name)', NAME)

    def details(shot):
        loc('[data-tab=targets]').tap()
        loc('#query').fill('NGC1499')
        loc('#query').blur()
        loc('#list > .entry > summary').filter(has_text=NAME).tap()
        panel = '#list > details[open] > .info details.explain'
        loc(panel+' > summary').tap()
        t = target()
        grid, model = t['imaging']['grid'], t['imaging']['exposure']
        assert grid['columns'] == grid['rows'] == 2 and t['panels'] == grid['panels'] == 4
        assert t['frames'] == 4 * model['framesPerPanel']
        assert abs(3600*t['exposure'] - 4*model['perPanel']) < .001
        assert model['moonFactor'] > 1 and model['spectrum'] == 'Emission lines'
        text = loc(panel).inner_text()
        assert 'Planned grid 2 × 2' in text and f"Moon ×{model['moonFactor']:.3f}" in text, text
        assert f"{model['framesPerPanel']} ×" in text and model['method'] in text, text
        capture(shot, '#list > details[open]', dict(name=t['name'], frames=t['frames'], seconds=t['imaging']['goal'],
                                  logged=t['imaging']['logged'], grid=grid, exposure=model))
        return t

    expect(loc('#results')).to_be_visible()
    setup(*EQ)
    assert js('[secText(90),secText(3600.000002),secText(1.5)]') == ['1m 30 s','1h','1.5 s']
    assert loc('#bortle').input_value() == '9'
    assert loc('#filter').input_value() == 'astro' and loc('#gain').input_value() == ''
    assert loc('#filter option').evaluate_all('os=>os.map(o=>o.value)') == ['astro', 'dual']
    loc('#bortle').select_option('8')
    fill('#sqm', 18.4)
    loc('#filter').select_option('dual')
    for bad in (39, 241):
        fill('#gain', bad)
        assert not valid('#gain')
    assert not session.STORE.exists()
    fill('#gain', 60)
    assert valid('#gain')
    capture('exposure-mini', '#optics', 'Milano · B8 · 18.4 mag/arcsec² · Mini EQ · dual · 60')
    loc('#calibration > summary').tap()
    fill('#snr', 6)
    loc('#spectrum').select_option('line')
    fill('#throughput', 28)
    fill('#dark', .2)
    fill('#readNoise', 1.8)
    loc('#resetSensor').tap()
    assert loc('#throughput').input_value() == '32' and loc('#dark').input_value() == '0.05'
    assert loc('#readNoise').input_value() == '' and loc('#spectrum').input_value() == 'line'
    loc('#spectrum').select_option('auto')
    fill('#readNoise', 1.4)
    assert valid('#readNoise')
    capture('exposure-calibration', '#fields label:has(#filter)', 'SNR 6 · auto spectrum · read noise 1.4 e⁻')
    prefs = apply(EQ, save=True)
    assert prefs['filter'] == 'dual' and prefs['gain'] == 60 and prefs['bandNm'] == 45
    assert prefs['bortle'] == 8 and prefs['measured'] and prefs['sqm'] == 18.4
    assert prefs['snr'] == 6 and prefs['spectrum'] == 'auto'
    assert prefs['calibrated'] and prefs['readNoise'] == 1.4
    assert prefs['throughput'] == .32 and prefs['dark'] == .05
    original = details('exposure-diagnostics')

    loc('#list > details[open] [data-go=ledger]').first.tap()
    assert loc('#planTools [name=object] option:checked').inner_text() == NAME
    fill('#planTools [name=surface]', 22.5)
    fill('#planTools [name=minutes]', 12)
    capture('exposure-logbook', '#planModes', NAME+' · 22.5 mag/arcsec² · 12 min')
    with page.expect_response(lambda r:r.url.endswith('/edit')) as edit:
        loc('#planTools button[type=submit]').tap()
    assert edit.value.ok, edit.value.text()
    expect(loc('#edit')).to_be_enabled()
    expect(loc('#results')).to_be_visible()
    assert js('plan.revision') == 2
    assert js('plan.log.length===1 && plan.log[0].filter==="dual"')
    updated = details('exposure-custom')
    assert updated['imaging']['logged'] == 720 and updated['frames'] < original['frames']
    assert updated['imaging']['exposure']['surface'] == 22.5

    # Changing mount keeps the camera but changes allowed coverage and progress.
    altaz = ('milano', 'dwarf_mini', 'altaz')
    setup(*altaz)
    assert apply(altaz) == prefs
    crop = target()
    assert crop['panels'] == 1 and crop['imaging']['grid']['requiredPanels'] == 4
    assert crop['imaging']['logged'] == 0 and crop['imaging']['crop']

    # Site brightness follows the observatory. A calibrated camera is portable.
    other = ('lozio', 'dwarf_mini', 'eq')
    setup(*other)
    assert loc('#bortle').input_value() == '6' and loc('#sqm').input_value() == ''
    loc('#bortle').select_option('4')
    other_prefs = apply(other, save=True)
    assert other_prefs['bortle'] == 4 and not other_prefs['measured']
    assert other_prefs['sqm'] > prefs['sqm']
    assert other_prefs['filter'] == 'dual' and other_prefs['gain'] == 60
    assert other_prefs['snr'] == 6 and other_prefs['readNoise'] == 1.4
    passenger = ('milano', 'vespera_passenger', 'altaz')
    setup(*passenger)
    assert loc('#filter').input_value() == 'astro' and loc('#gain').input_value() == ''
    assert loc('#bortle').input_value() == '8' and loc('#sqm').input_value() == '18.4'
    loc('#filter').select_option('cls')
    if loc('#calibration').evaluate('el=>el.open'):
        loc('#calibration > summary').tap()
    capture('exposure-passenger', '#optics', 'Milano · Passenger · CLS · gain default')
    vaonis = apply(passenger, save=True)
    assert vaonis['filter'] == 'cls' and vaonis['gain'] is None and vaonis['reference'] == 20
    assert vaonis['snr'] == 6 and not vaonis['calibrated']
    assert vaonis['sqm'] == prefs['sqm'] and vaonis['bortle'] == prefs['bortle']

    page.reload()
    expect(loc('#results')).to_be_visible()
    expect(loc('[data-tab=targets]')).to_have_attribute('aria-pressed', 'true')
    assert js('[plan.siteId,plan.scopeId,plan.mount,plan.date]') == [*passenger, EVENING]
    assert js('plan.imaging.exposure') == vaonis
    setup('lozio', 'seestar_s50', 'altaz')
    expect(loc('#gain')).to_be_disabled()
    assert loc('#bortle').input_value() == '4'
    assert loc('#filter option[value=cls]').count() == 0
    loc('#location').select_option('milano')
    loc('#scope').select_option('vespera_passenger')
    assert loc('#filter').input_value() == 'cls'
    loc('#scope').select_option('dwarf_mini')
    loc('#mount').select_option('eq')
    expect(loc('#gain')).to_be_enabled()
    assert loc('#filter').input_value() == 'dual' and loc('#gain').input_value() == '60'
    assert apply(EQ) == prefs
    assert target()['imaging']['logged'] == 720 and target()['frames'] == updated['frames']

    # A gain change invalidates only the old read-noise calibration. The
    # alternate filter cannot spend accepted hours recorded in Duo-Band.
    setup(*EQ)
    fill('#gain', 80)
    assert loc('#readNoise').input_value() == ''
    loc('#filter').select_option('astro')
    broadband = apply(EQ, save=True)
    assert broadband['gain'] == 80 and not broadband['calibrated']
    assert broadband['filter'] == 'astro' and target()['imaging']['logged'] == 0
    assert target()['frames'] > updated['frames']
    assert not js('plan.imaging.progress')
    # Cancel an unsaved site change. The display and file must stay in sync.
    before = session.read_store()
    loc('#edit').tap()
    loc('#bortle').select_option('5')
    expect(loc('#edit')).to_have_text('Cancel')
    loc('#edit').tap()
    expect(loc('#results')).to_be_visible()
    assert js('plan.imaging.exposure') == broadband
    assert session.read_store() == before
    return captures


def main():
    directory = os.environ.get('CAPTURE_DIR')
    dest = Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp)/'observatory.json'), make_server() as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
                try:
                    page = browser.new_page(viewport={'width':430, 'height':870},
                                            is_mobile=True, has_touch=True, device_scale_factor=2)
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    page.goto(server.url)
                    captures = exercise(page, dest)
                    assert not errors, errors
                    if dest:
                        (dest/'exposure.json').write_text(json.dumps(captures, ensure_ascii=False,
                                                                   indent=2), encoding='utf8')
                    print(f'PASS. {len(captures)} exposure screens verified on Chromium {browser.version}.')
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == '__main__':
    main()
