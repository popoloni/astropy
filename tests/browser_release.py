"""Exercise the actual phone build and capture Setup, Sky and night display.

Desktop only. Run after installing Playwright, Chromium and Pillow. Use
TEST_PROJECT for an extracted mobile project, CAPTURE_DIR for evidence.
"""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import json
import os
import sys
import tempfile
import threading
from unittest.mock import patch

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, os.environ.get('TEST_PROJECT',str(Path(__file__).resolve().parents[1])))
from config import session
from utilities import time_sim
from mobile_app import ios_app


def verify(page, url, dest):
    loc=page.locator
    page.set_default_timeout(45000)
    expect.set_options(timeout=45000)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    shots={}
    ids=[]
    drops=[]
    def route(r):
        ids.append(r.request.headers['x-night-request'])
        if drops:
            return r.abort(drops.pop())
        return r.continue_()
    page.route('**/plan?*',route)
    def tap(selector):
        loc(selector).tap()
    def sk(k):
        return loc('[data-sk='+k+']')
    def tab(k):
        tap('[data-tab='+k+']')
        expect(loc('[data-tab='+k+']')).to_have_attribute('aria-pressed','true')
    def top(selector=None):
        page.evaluate("document.getElementById('scrollPane').scrollTop=0")
        if selector:
            loc(selector).first.evaluate("""e=>{
              const a=document.getElementById('scrollPane');
              a.scrollTop+=e.getBoundingClientRect().top-a.getBoundingClientRect().top-6
            }""")
    def shot(name,caption,red=False):
        page.wait_for_timeout(240)
        assert not errors,errors
        assert page.evaluate("""()=>{
          const p=document.getElementById('scrollPane');
          return p.scrollWidth <= p.clientWidth + 1 &&
            document.getElementById('tabs').getBoundingClientRect().top===0;
        }"""),name
        png=page.screenshot()
        im=Image.open(BytesIO(png)).convert('RGB')
        if red:
            # Includes painted canvases, SVG, photos area and dynamic controls.
            peaks=im.getextrema()
            assert peaks[0][1]>155 and max(peaks[1][1],peaks[2][1])<=72, (name,peaks)
            r,g,b=im.split()
            assert ImageChops.subtract(ImageChops.lighter(g,b),r).getextrema()[1]<=3,name
        else:
            assert im.getextrema()[2][1]>140,name
        if dest:
            (dest/(name+'.png')).write_bytes(png)
        shots[name]=caption
        print(name,caption,flush=True)
    def setup():
        top()
        if not loc('#settings').is_visible():
            tap('#edit')
    def ready():
        expect(loc('#results')).to_be_visible()
        expect(loc('#retry')).to_be_hidden()
        expect(loc('#status')).to_be_hidden()
    def passenger():
        ready()
        assert page.evaluate('[plan.siteId,plan.scopeId,plan.mount,plan.date,plan.scopeFov,plan.profile.limits]')==[
            'milano','vespera_passenger','altaz','2026-12-17',[2.4,1.8],[15,75,65,165]]
        expect(loc('#site')).to_have_text('Milano · Vespera Passenger · Alt/Az')
        expect(loc('#reportText')).to_contain_text('IMX585')
        assert page.evaluate("""()=>{
          const names=plan.targets.flatMap(t=>(t.members.length?t.members:[t]).map(x=>x.name));
          return plan.count===83 && names.length===plan.count &&
              new Set(names).size===plan.count && plan.targets.some(t=>t.members.length);
        }""")
        expect(loc('#fieldBody')).to_contain_text('Vespera Passenger')
    submit='#settings [type=submit]'
    page.goto(url)
    ready()
    assert page.evaluate('[plan.siteId,plan.scopeId,plan.mount,plan.date]')==[
        'milano','vespera_passenger','altaz','2026-12-17']
    expect(loc('[data-tab=sky]')).to_have_attribute('aria-pressed','true')
    expect(sk('pick')).to_have_value('')
    tab('balcony')
    setup()
    # Start on a different balcony and rig so recovery must actually update
    # the plan even though the destination is also the first-launch default.
    loc('#location').select_option('lozio')
    loc('#scope').select_option('dwarf_mini')
    loc('#mount').select_option('eq')
    tap(submit)
    ready()
    assert page.evaluate('[plan.siteId,plan.scopeId,plan.mount]')==['lozio','dwarf_mini','eq']
    setup()
    before_drop=len(set(ids))
    # User's exact interaction: allow automatic preview to fail before submit.
    drops.extend(['connectionreset']*3)
    loc('#location').select_option('milano')
    loc('#scope').select_option('vespera_passenger')
    expect(loc('#retry')).to_be_visible()
    assert len(set(ids[-3:]))==1 and not drops
    expect(loc('#status')).to_contain_text('local planner')
    expect(loc('#results')).to_be_hidden()
    assert page.locator('#tabs button:disabled').count()==6
    top('#settings')
    shot('reconnect','Simulated local connection loss. Choices are still editable.')
    tap(submit)
    passenger()
    assert len(set(ids))==before_drop+2,ids
    top()
    shot('updated','Milano Passenger after recovery, Balcony still selected.')
    setup()
    top('#settings')
    shot('setup','Automatic evening, Milano, Passenger, one hour minimum, civil twilight.')
    n=len(ids)
    tap(submit);passenger()
    assert len(ids)==n
    # Change during an active calculation. Intermediate results must never appear.
    setup()
    with page.expect_request(lambda r:'/plan?' in r.url):
        loc('#location').select_option('lozio')
    loc('#scope').select_option('dwarf_mini')
    loc('#mount').select_option('eq')
    tap(submit)
    ready()
    assert page.evaluate('[plan.siteId,plan.mount,plan.scopeId]')==['lozio','eq','dwarf_mini']
    expect(loc('#site')).to_contain_text('Lozio · Dwarf Mini · EQ')
    expect(loc('#fieldBody')).to_contain_text('Dwarf Mini')
    expect(loc('#reportText')).to_contain_text('IMX662')
    setup()
    # One transient network loss automatically resumes the same operation.
    drops.append('connectionreset')
    loc('#location').select_option('milano')
    loc('#scope').select_option('vespera_passenger')
    assert loc('#mount option').count()==1 and loc('#mount').input_value()=='altaz'
    with page.expect_request(lambda r:'/plan?' in r.url):
        tap(submit)
    passenger()
    assert ids[-1]==ids[-2] and not drops
    tab('targets')
    expect(loc('#count')).to_contain_text('83 targets')
    tab('tracks')
    expect(loc('#plots .alt-chart').first).to_be_visible()
    tab('schedule')
    expect(loc('#slots .slot').first).to_be_visible()
    tab('report')
    expect(loc('#reportText')).to_contain_text('Vespera Passenger')
    tab('sky')
    def pick(text):
        name=next(x for x in sk('pick').locator('option').all_text_contents() if text in x)
        sk('pick').select_option(name)
        expect(sk('pick')).to_have_value(name)
        sk('best').tap()
        top('#sky')
        return name
    m33=pick('M33 / NGC 598')
    expect(sk('info')).to_contain_text('2.4°')
    expect(sk('angle')).to_contain_text('97.0°')
    page.wait_for_timeout(420)
    stamp=sk('clock').inner_text()
    shot('map',m33+' · '+stamp+' at default scale')
    sk('frame').tap()
    expect(sk('angle')).to_contain_text('4.8°')
    expect(sk('frame')).to_have_text('Restore')
    top('#sky')
    shot('frame',m33+' · '+sk('info').inner_text())
    sk('frame').tap()
    expect(sk('angle')).to_contain_text('97.0°')
    assert sk('clock').inner_text()==stamp
    sk('dome').tap()
    expect(sk('angle')).to_contain_text('194.0°')
    top('#sky')
    shot('dome','All sky at '+stamp)
    sk('default').tap()
    expect(sk('angle')).to_contain_text('97.0°')
    for key in ('lines','labels','mask'):
        previous=sk(key).get_attribute('aria-pressed')
        sk(key).tap()
        assert sk(key).get_attribute('aria-pressed')!=previous
        sk(key).tap()
    sk('live').tap()
    expect(sk('when')).to_have_text('Live')
    sk('play').tap()
    expect(sk('when')).to_have_text('Playing')
    before=sk('time').input_value()
    page.wait_for_timeout(520)
    assert sk('time').input_value()!=before
    sk('play').tap()
    # Nearby members may fit in one native field. Exercise Sweep on a
    # genuinely extended footprint instead of assuming every group needs it.
    sweep=page.evaluate("""()=>plan.targets.find(t=>t.panels>1&&
        t.imaging.field.some((v,i)=>v>plan.scopeFov[i]+1e-4))""")
    assert sweep and sweep['panels'] > 1
    name=pick(sweep['name'])
    assert name==sweep['name'] and sk('sweep').is_visible()
    sk('sweep').tap()
    expect(sk('sweep')).to_have_text('Restore')
    expect(sk('info')).to_contain_text('Dashed sweep')
    top('#sky')
    shot('sweep',name+' · '+sk('info').inner_text()+' · '+sk('angle').inner_text())
    sk('default').tap()
    pick('M33 / NGC 598')
    top()
    tap('#redLight')
    expect(loc('#redLight')).to_be_enabled()
    expect(loc('#redLight')).to_have_attribute('aria-pressed','true')
    assert ios_app.red_enabled() and not session.STORE.exists()
    shot('red-header','Colour turns the red filter off.',True)
    top('#sky')
    shot('red-sky','Red mode covers canvas stars and the selected field.',True)
    for k in ('targets','tracks','schedule','balcony','report'):
        tab(k)
        top('#'+k)
        shot('red-'+k,'Red mode in '+k,True)
    setup()
    shot('red-setup','Red mode in Setup',True)
    page.reload()
    ready()
    expect(loc('#redLight')).to_have_attribute('aria-pressed','true')
    expect(loc('[data-tab=report]')).to_have_attribute('aria-pressed','true')
    tab('targets')
    top()
    tap('#redLight')
    expect(loc('#redLight')).to_be_enabled()
    assert not ios_app.red_enabled()
    shot('colour','Colour restored after reload.')
    setup()
    # Separate Try again path after the user submitted immediately.
    drops.extend(['connectionreset']*3)
    loc('#date').fill('2026-12-17')
    loc('#date').blur()
    tap(submit)
    expect(loc('#retry')).to_be_visible()
    top()
    shot('retry','Simulated outage after leaving Setup.')
    tap('#retry')
    ready()
    assert page.evaluate("plan.siteId==='milano'")
    tap('#next');ready()
    assert page.evaluate('plan.date')=='2026-12-18'
    tap('#prev');ready()
    assert page.evaluate('plan.date')=='2026-12-17'
    setup()
    loc('#date').fill('2026-10-24')
    loc('#date').blur()
    tap(submit)
    ready()
    assert page.evaluate("plan.ticks.filter(t=>t[1].startsWith('02:')).map(t=>t[1])")==['02:00 CEST','02:00 CET']
    top()
    shot('clock','Both 02:00 entries have independent offsets during the October clock change.')
    setup()
    loc('#date').fill('2026-03-28')
    loc('#twilight').select_option('nautical')
    loc('#threshold').fill('24')
    loc('#multi').uncheck()
    loc('#dedup').uncheck()
    tap(submit)
    ready()
    assert page.evaluate("!plan.ticks.some(t=>t[1].startsWith('02:'))&&!plan.imaging.multi_night"
                         "&&plan.twilight==='nautical'&&!plan.targets.length")
    assert loc('#list > .entry').count()==0
    # Even when the planning threshold excludes everything, Sky must still
    # draw the catalogue and allow a free, untracked time preview.
    tab('sky')
    assert sk('pick').locator('option').count()>1
    sk('pick').select_option('')
    expect(sk('angle')).to_contain_text('194.0°')
    expect(sk('lock')).to_have_attribute('aria-pressed','false')
    expect(sk('wiki')).to_be_hidden()
    sk('time').press('Home')
    expect(sk('clock')).to_contain_text(page.evaluate("plan.start.split(' ')[0]"))
    sk('time').press('End')
    expect(sk('clock')).to_contain_text(page.evaluate("plan.end.split(' ')[0]"))
    expect(sk('pick')).to_have_value('')
    tab('targets')
    setup()
    tap('#auto')
    loc('#twilight').select_option('astronomical')
    loc('#threshold').fill('0')
    loc('#multi').check()
    loc('#dedup').check()
    tap(submit)
    ready()
    assert page.evaluate("plan.date==='2026-12-17'&&plan.twilight==='astronomical'&&plan.imaging.multi_night"
                         "&&plan.targets.length>0")
    assert not errors,errors
    result=dict(screens=shots,unique_requests=len(set(ids)),http_attempts=len(ids),
                simulated_disconnects=7,page_errors=errors)
    if dest:
        (dest/'checks.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    return result


def main():
    directory=os.getenv('CAPTURE_DIR')
    dest=Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True,parents=True)
    now=datetime(2026,12,17,17,54,tzinfo=timezone.utc)
    with tempfile.TemporaryDirectory() as tmp, patch.object(session,'STORE',Path(tmp)/'observatory.json'), \
            patch.object(time_sim,'SIMULATED_DATETIME',now), ios_app.make_server() as server:
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
                try:
                    page=browser.new_page(viewport={'width':430,'height':834},is_mobile=True,
                                          has_touch=True,device_scale_factor=2)
                    page.clock.set_fixed_time(now)
                    summary=verify(page,server.url,dest)
                    print(json.dumps({**summary,'chromium':browser.version},ensure_ascii=False))
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__=='__main__':
    main()
