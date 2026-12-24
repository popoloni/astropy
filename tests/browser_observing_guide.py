"""Record and verify the observing workflow for the field guide.

Run on a desktop with Playwright and Chromium. TEST_PROJECT may point at an
extracted iOS release, BROWSER_PATH selects a local Chromium executable and
CAPTURE_DIR enables phone screenshots. All saves use a throwaway profile.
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
M3 = 'M3 / NGC 5272'
SUBMIT = '#planTools button[type=submit]'


def exercise(page, dest):
    loc = page.locator
    js = page.evaluate
    page.set_default_timeout(60000)
    notes = {}

    def tap(selector):
        loc(selector).first.tap()

    def tab(name):
        tap('[data-tab=' + name + ']')
        expect(loc('#' + name)).to_be_visible()

    def align(selector):
        # Scroll only. No replacement content or UI changes for the screenshots.
        loc(selector).first.evaluate("""el=>{
            const pane=document.querySelector('#scrollPane');
            const gap=el.matches('.entry')?0:8;
            pane.scrollTop+=el.getBoundingClientRect().top-pane.getBoundingClientRect().top-gap;
        }""")
        page.wait_for_timeout(65)
        assert js("""()=>{const p=document.querySelector('#scrollPane');
            return !window.scrollY && p.scrollWidth <= p.clientWidth+1 &&
            document.querySelector('#tabs').getBoundingClientRect().top===0}""")

    def capture(name, note, anchor=None):
        if anchor:
            align(anchor)
        assert not loc('#retry').is_visible()
        assert loc('#results').is_visible() and not loc('#settings').is_visible()
        assert not loc('#status').is_visible()
        expect(loc('#toast')).to_be_hidden(timeout=8000)
        if dest:
            page.wait_for_timeout(300)  # let transient touch highlighting fade
            page.screenshot(path=str(dest / (name + '.png')))
        notes[name] = note
        print(name, note, flush=True)

    def setup(mount):
        tap('#edit')
        page.select_option('#location', 'milano')
        page.select_option('#scope', 'dwarf_mini')
        page.select_option('#mount', mount)
        page.fill('#date', EVENING)
        loc('#date').blur()
        tap('#settings button[type=submit]')
        expect(loc('#results')).to_be_visible(timeout=60000)
        assert js('[plan.siteId,plan.scopeId,plan.mount,plan.date,plan.twilight]') == [
            'milano', 'dwarf_mini', mount, EVENING, 'civil']

    def save(selector=SUBMIT):
        revision = js('plan.revision')
        with page.expect_response(lambda r: r.url.endswith('/edit')) as edit:
            with page.expect_response(lambda r: '/plan?' in r.url and r.status == 200) as refresh:
                tap(selector)
        assert edit.value.ok, edit.value.text()
        assert refresh.value.ok, refresh.value.text()
        expect(loc('#results')).to_be_visible(timeout=60000)
        expect(loc('#edit')).to_be_enabled(timeout=60000)
        assert js('plan.revision') != revision
        assert js('plan.revision') == json.loads(session.STORE.read_text())['revision']

    def row_names():
        return loc('#list > .entry > summary > .name').evaluate_all(
            'items=>items.map(x=>x.lastChild.textContent.trim())')

    loc('#results').wait_for()
    setup('altaz')
    tab('targets')
    targets = js('plan.targets')
    names = {t['name']: t for t in targets}
    # Exposure, Moon and camera settings can change the ranking without
    # changing the actual clear intervals of a native-size target.
    assert len(targets) == len(names) == js('plan.count') == 83
    assert M3 in names
    expect(loc('#sort')).to_have_value('opening')
    starts = [names[n]['windows'][0][0] for n in row_names()]
    assert len(starts) == len(targets) and starts == sorted(starts)
    # Show the alternative score view for the worked DWARF Mini example.
    page.select_option('#sort', 'score')
    tab('targets')
    assert row_names() == [t['name'] for t in sorted(
        targets, key=lambda t: -t['imaging']['score'])]
    assert '17:14' in loc('#times').inner_text() and '07:24' in loc('#times').inner_text()
    capture('targets', loc('#count').inner_text())
    tap('#facts summary')
    assert 'Sony IMX662' in loc('#facts').inner_text() and '2.135°' in loc('#facts').inner_text()
    capture('night-facts', loc('#facts').inner_text())
    tap('#facts summary')
    for kind, keep in [('single', lambda t: not t['members']), ('multi', lambda t: t['multi']),
                       ('moon', lambda t: t['moon']), ('groups', lambda t: t['members'])]:
        page.select_option('#kind', kind)
        assert set(row_names()) == {t['name'] for t in targets if keep(t)}
    assert 'No matches' in loc('#list').inner_text()
    page.select_option('#kind', 'all')
    for order, k in [('longest', lambda t: -max(w[1]-w[0] for w in t['windows'])),
                     ('opening', lambda t: t['windows'][0][0])]:
        page.select_option('#sort', order)
        values = [k(names[n]) for n in row_names()]
        assert values == sorted(values)
    page.select_option('#sort', 'name')
    assert js("""()=>{const a=[...document.querySelectorAll('#list>details>summary>.name')].map(
       el=>el.lastChild.textContent.trim()); return a.every((t,i)=>!i||
       a[i-1].localeCompare(t,'en',{numeric:true})<=0)}""")
    page.fill('#query', 'nGc 5272')
    assert row_names() == [M3]
    page.fill('#query', '')
    loc('#query').blur()
    page.select_option('#sort', 'longest')
    page.select_option('#kind', 'moon')
    page.select_option('#at', label='21:00 CET')
    minute = float(loc('#at').input_value())
    eligible = {t['name'] for t in targets if t['moon'] and any(
        w[0] <= minute < w[1] for w in t['windows'])}
    assert eligible and set(row_names()) == eligible
    assert loc('#list .cursor').count() == len(eligible)
    capture('filters', 'Near Moon, Longest block, 21:00 CET. ' + loc('#count').inner_text(), '#filters')
    page.select_option('#kind', 'all')
    page.select_option('#at', '')
    page.select_option('#sort', 'score')
    info = '#list > details[open] > .info'
    # Test the best block on an eligible field, then a short remaining goal on M3.
    floor = js('plan.deep.minMinutes')
    eligible = names['NGC 1746']
    loc('#list > details > summary').filter(has_text=eligible['name']).tap()
    best = eligible['imaging']['best']
    assert best[1] - best[0] >= floor - .001
    assert any(a-.001 <= best[0] < best[1] <= b+.001 for a,b,*_ in eligible['windows'])
    expect(loc(info)).to_contain_text(' – '.join(best[2:]))
    loc('#list > details > summary').filter(has_text=eligible['name']).tap()
    loc('#list > details > summary').filter(has_text=M3).tap()
    expect(loc(info)).to_contain_text('02:02 CET – 07:24 CET')
    m3 = names[M3]
    assert m3['frames'] > 0 and m3['panels'] == 1
    assert abs(m3['frames'] * js('plan.imaging.frame') - m3['exposure'] * 3600) < .001
    expect(loc(info)).to_contain_text(f"{m3['frames']} frames")
    assert floor == 90 and 0 < m3['imaging']['remaining'] < floor * 60
    assert m3['imaging']['best'] is None
    expect(loc(info)).to_contain_text(f'remaining integration below {floor} min')
    assert loc(info+' .alt-chart svg').count() == 1
    capture('target-detail', M3 + f" · 02:02–07:24 CET, {m3['frames']} frames, " + m3['imaging']['reason'],
            '#list > details[open]')
    coordinates = loc(info+' details').filter(has_text='Time, altitude and azimuth')
    coordinates.locator('summary').tap()
    assert coordinates.locator('p').count() == sum(len(r) for r in m3['tracks'])
    capture('coordinates', coordinates.locator('p').first.inner_text(), info+' .alt-chart')
    tap(info+' [data-go=tracks]')
    assert loc('#pathChoice').input_value() == M3
    for mode, alt, path in [('height', 1, 0), ('path', 0, 1), ('both', 1, 1)]:
        tap('#chartModes [data-mode='+mode+']')
        assert loc('#plots .alt-chart').count() == alt
        assert loc('#plots .path-chart').count() == path
        assert loc('#plots svg.chart').count() == alt+path
    capture('charts-both', M3 + ' · altitude over time and by azimuth', '#chartModes')
    page.select_option('#pathChoice', 'all')
    assert loc('#plots .alt-chart [data-focus]').count() >= len(targets)
    assert loc('#plots .path-chart [data-focus]').count() >= len(targets)
    capture('charts-all', f'Both · all {len(targets)} targets', '#chartModes')
    # Test the chart's actual touch path by finding a point on a rendered stroke.
    point = js("""()=>{for(const path of document.querySelectorAll('#plots .alt-chart [data-focus]')){
      const p=path.getPointAtLength(path.getTotalLength()/2).matrixTransform(path.getScreenCTM());
      const hit=document.elementFromPoint(p.x,p.y);
      if(hit?.dataset.focus)return [p.x,p.y,hit.dataset.focus];
    }}""")
    assert point
    page.touchscreen.tap(*point[:2])
    assert loc('#pathChoice').input_value() == point[2]
    page.select_option('#pathChoice', M3)
    tap('#plots [data-go=sky]')
    assert loc('[data-sk=pick]').input_value() == M3

    def strategies(mosaics):
        values = loc('#strategy option').evaluate_all('a=>a.map(x=>x.value)')
        assert len(values) == (7 if mosaics else 6)
        assert ('mosaic_groups' in values) == mosaics
        counts = {}
        for choice in values:
            page.select_option('#strategy', choice)
            slots = js('key=>plan.schedules[key]', choice)
            counts[choice] = len(slots)
            if not mosaics:
                assert len(slots) <= js('plan.deep.maxObjects') == 6
                assert all(slot[1] - slot[0] >= floor - .001 and slot[4] != M3 for slot in slots)
            assert loc('#slots article').count() == len(slots)
            assert loc('#slots article strong').all_text_contents() == [s[4] for s in slots]
            assert loc('#budget').inner_text().startswith(str(len(slots))+' blocks')
            overhead, frame = js('[plan.imaging.overhead,plan.imaging.frame]')
            last = 0
            for start, end, _, _, name, fraction in slots:
                assert (start-last)*60 >= overhead-.1 and end > start
                assert 0 < fraction <= 1
                frames = (end-start)*60/frame
                assert abs(frames-round(frames)) < .001
                windows, panels = js('n=>{const t=series.find(t=>t.name===n);return [t.windows,t.panels]}', name)
                assert round(frames) >= panels and round(frames) % panels == 0
                assert any(w[0]-.001 <= start < end <= w[1]+.001 for w in windows)
                last = end
        page.select_option('#strategy','best_imaging_window')
        return counts

    tab('schedule')
    counts = strategies(False)
    capture('tonight', {'counts':counts, 'budget':loc('#budget').inner_text(),
                        'first':loc('#slots article').first.inner_text()}, '#planModes')
    page.select_option('#strategy', 'max_objects')
    booking = js('plan.schedules.max_objects[0]')
    assert booking[4] in names and counts['max_objects'] > 0
    expect(loc('#slots article').first.locator('strong')).to_have_text(booking[4])
    capture('strategy', loc('#budget').inner_text()+' · '+booking[4], '#planModes')
    tap('[data-slot=sky]')
    assert loc('[data-sk=pick]').input_value() == booking[4]
    assert abs(float(loc('[data-sk=time]').input_value())-(booking[0]+booking[1])/2) < .001
    capture('booking', {'slot':booking, 'minute':loc('[data-sk=time]').input_value()}, '#sky')
    tab('schedule')
    tap('[data-slot=tracks]')
    assert loc('#pathChoice').input_value() == booking[4]
    tab('schedule')
    tap('[data-slot=ledger]')
    assert loc('#planTools option:checked').inner_text() == booking[4]
    tap('[data-view=weights]')
    assert loc('#planTools [name=frame]').input_value() == '10'
    frame = loc('#planTools [name=frame]')
    frame.fill(str(float(frame.get_attribute('max'))+1))
    assert not frame.evaluate('x=>x.checkValidity()')
    frame.fill('8')
    page.fill('#planTools [name=overhead]','90')
    page.fill('#planTools [name=w0]', '50')
    tap('#weightReset')
    assert loc('#planTools [name=w0]').input_value() == '30'
    page.fill('#planTools [name=w0]', '35')
    expected_weights = [35, 25, 15, 15, 10, 5]
    save()
    assert js('[plan.imaging.frame,plan.imaging.overhead,plan.imaging.weights]') == [8,90,expected_weights]
    assert 'Frames: 8s' in js('plan.report')
    capture('imaging', '8 s frames, 90 s setup, relative weights 35/25/15/15/10/5', '#planModes')
    tap('[data-view=run]')
    assert '90 s setup' in loc('#budget').inner_text()
    assert '× 8s' in loc('#slots article').first.inner_text()
    tap('[data-view=ledger]')
    page.select_option('#planTools [name=object]', label=M3)
    page.fill('#planTools [name=minutes]', '12')
    page.fill('#planTools [name=priority]', '5')
    assert loc('#planTools [name=evening]').input_value() == EVENING
    save()
    assert js('plan.log.map(({name,date,seconds})=>({name,date,seconds}))') == [
        dict(name=M3, date=EVENING, seconds=720)]
    assert js('n=>plan.imaging.priorities[n]', M3) == 5
    assert js('n=>series.find(t=>t.name===n).imaging.logged', M3) == 720
    assert loc('#planTools option:checked').inner_text() == M3
    assert '12m accepted' in loc('#logged').inner_text()
    capture('logbook', M3+' · '+loc('#logged').inner_text()+' · priority 5', '#planModes')
    assert loc('#planTools [name=minutes]').input_value() == '0'
    page.fill('#planTools [name=priority]', '4')
    save()
    assert js('n=>[plan.log.length,plan.imaging.priorities[n]]', M3) == [1,4]
    tab('report')
    tap('#copy')
    expect(loc('#copied')).to_have_text('Report copied.')
    clipboard = js('navigator.clipboard.readText()')
    assert clipboard == js('plan.report') == loc('#reportText').text_content()
    assert 'Location: Milano' in clipboard and 'Frames: 8s' in clipboard and '90s' in clipboard
    capture('report', 'Copied complete report, '+str(len(clipboard))+' characters.', '#report')
    # An embedded WebView may deny both programmatic clipboard methods.
    # The entire report must then remain selected for manual copying.
    js("""()=>{Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true});
        document.execCommand=()=>false}""")
    tap('#copy')
    expect(loc('#copied')).to_contain_text('Report selected.')
    # Selection.toString() can normalize trailing line breaks in rendered text.
    # Test the actual selected DOM contents, including the final newline.
    assert js('getSelection().getRangeAt(0).cloneContents().textContent') == clipboard
    js("""()=>{delete navigator.clipboard; delete document.execCommand;
        getSelection().removeAllRanges()}""")
    setup('eq')
    assert js('[plan.log.length,plan.imaging.frame,plan.mosaicEnabled]') == [0,10,True]
    tab('targets')
    page.select_option('#kind','groups')
    groups = js('plan.targets.filter(t=>t.members.length)')
    assert groups and len(groups) == len(row_names())
    page.fill('#query', 'ngc 1435')
    loc('#query').blur()
    assert row_names() == ['Mosaic: M45, NGC1435']
    tap('#list > details > summary')
    expect(loc(info)).to_contain_text('Shared visibility')
    expect(loc(info)).to_contain_text('Mosaic members · 2')
    capture('mosaic', loc(info).inner_text().split('Logged')[0], '#filters')
    page.fill('#query', '')
    loc('#query').blur()
    page.select_option('#kind','all')
    tab('tracks')
    page.select_option('#pathChoice','groups')
    assert loc('#plots .alt-chart [data-focus]').count() >= len(groups)
    page.select_option('#pathChoice','grid')
    assert loc('#plots article').count() == len(groups)
    capture('grid', f'{len(groups)} mosaic groups, plotted over shared windows', '#chartModes')
    tap('#plots [data-focus]:is(button)')
    assert loc('#pathChoice').input_value() == groups[0]['name']
    tab('schedule')
    tap('[data-view=run]')
    notes['eq-strategies'] = strategies(True)
    setup('altaz')
    assert js('[plan.log.length,plan.imaging.frame,plan.imaging.overhead]') == [1,8,90]
    tap('[data-view=ledger]')
    tap('#planTools [data-remove]')
    assert loc('#planTools [data-remove]').inner_text() == 'Tap again to remove'
    save('#planTools [data-remove]')
    assert js('plan.log.length') == 0
    assert js('n=>series.find(t=>t.name===n).imaging.logged', M3) == 0
    return notes


def main():
    directory = os.environ.get('CAPTURE_DIR')
    dest = Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp)/'profiles.json'), make_server() as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
                try:
                    page = browser.new_page(viewport={'width':430, 'height':834},
                                            is_mobile=True, has_touch=True, device_scale_factor=2,
                                            permissions=['clipboard-read', 'clipboard-write'])
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    page.goto(server.url)
                    results = exercise(page, dest)
                    assert not errors, errors
                    if dest:
                        (dest/'observing.json').write_text(json.dumps(results, ensure_ascii=False,
                                                                       indent=2), encoding='utf8')
                    print(f'PASS. {len(results)-1} captures verified on Chromium {browser.version}.')
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == '__main__':
    main()
