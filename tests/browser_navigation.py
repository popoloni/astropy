"""Desktop Playwright regression for fixed navigation on the mobile site.

Run from the full source with 'python3 tests/browser_navigation.py'.
TEST_PROJECT may point at an extracted phone build. BROWSER_PATH can select a
local Chromium binary. No browser dependency is installed on the phone.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.environ.get('TEST_PROJECT',str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app.ios_app import make_server

# Test layout AND hit targeting. A composited menu that covers the content or
# scrolls with the window should fail even if it is still visible in the DOM.
MEASURE = """() => {
  const box=e=>e.getBoundingClientRect();
  const nav=document.querySelector('#tabs'), ruler=document.querySelector('#ruler');
  const pane=document.querySelector('#scrollPane');
  const labels=[...ruler.children].filter(e=>e.getClientRects().length).map(box);
  const buttons=[...nav.querySelectorAll('button')];
  const hit=buttons.every(b=>{
    const r=box(b);
    return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
  });
  const list=box(document.querySelector('#list'));
  const axis=box(ruler);
  return {
    active:buttons.find(b=>b.getAttribute('aria-pressed')==='true').dataset.tab,
    nav:box(nav).top,navEnd:box(nav).bottom,pane:box(pane).top,hit,
    ruler:ruler.hidden?null:axis.top,rulerEnd:axis.bottom,labels:labels.length,
    aligned:Math.abs(axis.left-list.left)<1 && Math.abs(axis.right-list.right)<1,
    legible:labels.every((l,i)=>l.left>=axis.left-1&&l.right<=axis.right+1&&
      (!i || l.left-labels[i-1].right>=8) && l.bottom<=axis.bottom),
    scroll:pane.scrollTop,range:pane.scrollHeight-pane.clientHeight,
    rootScroll:window.scrollY,rootHeight:document.documentElement.scrollHeight,
    fit:document.documentElement.scrollWidth<=innerWidth+1&&
        pane.scrollWidth<=pane.clientWidth+1&&box(pane).bottom<=innerHeight+1
  };
}"""


def exercise(page, capture=None):
    checks = 0

    def check(tab, baseline=None):
        nonlocal checks
        state=page.evaluate(MEASURE)
        checks+=1
        assert state['nav']==0 and state['active']==tab and state['hit'],state
        assert state['rootScroll']==0 and state['fit'],state
        if tab=='targets':
            assert state['ruler']==state['navEnd'] and state['pane']==state['rulerEnd'],state
            assert state['labels']>=2 and state['aligned'] and state['legible'],state
        else:
            assert state['ruler'] is None and state['pane']==state['navEnd'],state
        if baseline:
            for k in ['nav','navEnd','pane','ruler','rulerEnd']:
                assert state[k]==baseline[k],(k,baseline,state)
        return state

    def click_tab(tab):
        page.locator('[data-tab='+tab+']').tap()
        page.wait_for_timeout(65)
        return check(tab)

    def shot(name):
        if capture:
            page.screenshot(path=str(capture/(name+'.png')))

    def sweep(tab):
        original=check(tab)
        for frac in [0,.08,.23,.6,1,.75,.32,.01,0]:
            page.evaluate("f=>{const el=document.querySelector('#scrollPane');"
                          "el.scrollTop=f*(el.scrollHeight-el.clientHeight)}",frac)
            page.wait_for_timeout(32)
            item=check(tab,original)
            assert abs(item['range']*frac-item['scroll'])<=1,item

    page.set_default_timeout(25000)
    page.locator('#results').wait_for()
    # The same site, camera and date as the iPhone screenshots.
    page.locator('#edit').tap()
    page.select_option('#location','milano')
    page.select_option('#scope','dwarf_mini')
    page.select_option('#mount','altaz')
    page.fill('#date','2026-12-17')
    page.locator('#date').blur()
    page.wait_for_timeout(500)
    page.locator('#results').wait_for()
    assert page.evaluate("[plan.siteId,plan.scopeId,plan.mount,plan.date]")==[
        'milano','dwarf_mini','altaz','2026-12-17']
    page.locator('#edit').tap()
    page.locator('[data-tab=targets]').tap()
    page.select_option('#sort','score')
    page.locator('[data-tab=targets]').tap()
    page.locator('#list .entry').first.wait_for()
    assert page.locator('#list > .entry').count()>40
    base=check('targets')
    shot('start')

    # A real touch drag exercises the asynchronous scroller, not just scrollTop.
    client=page.context.new_cdp_session(page)
    for i in range(13):
        client.send('Input.dispatchTouchEvent',dict(type='touchStart' if i==0 else 'touchMove',
                     touchPoints=[dict(x=184,y=739-i*44)]))
        page.wait_for_timeout(16)
        check('targets',base)
    client.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
    for _ in range(12):
        page.wait_for_timeout(60)
        check('targets',base)
    assert check('targets')['scroll']>100
    shot('after-swipe')
    click_tab('targets')
    assert check('targets')['scroll']==0
    page.locator('#list > .entry > summary').first.tap()
    chart=page.locator('#list .alt-chart').first
    chart.wait_for()
    chart.evaluate("el=>el.scrollIntoView({block:'center'})")
    check('targets',base)
    shot('expanded')
    sizes=[(430,834),(834,365),(320,568),(390,760),(1024,768),(430,834)]
    for w,h in sizes:
        page.set_viewport_size(dict(width=w,height=h))
        page.wait_for_timeout(110)
        sweep('targets')
    page.evaluate("document.getElementById('scrollPane').scrollTop=2100")
    for tab in ('sky','balcony','tracks','schedule','report','targets'):
        click_tab(tab)
        shot(tab)
        sweep(tab)
        page.evaluate("document.getElementById('scrollPane').scrollTop=2000")
    click_tab('targets')
    page.locator('#edit').tap()
    page.fill('#date','2026-10-24')
    page.locator('#date').blur()
    page.wait_for_timeout(500)
    page.locator('#results').wait_for()
    assert page.evaluate("plan.date==='2026-10-24'&&!document.querySelector('#results').hidden")
    page.locator('#edit').tap()
    assert page.locator('#ruler b:visible').count()>=2
    assert page.evaluate("plan.ticks.filter(t=>t[1].startsWith('02:')).length")==2
    sweep('targets')
    shot('autumn')
    return dict(measurements=checks,viewport_sizes=sizes,clock_change=True,panels=6)


def main():
    save=os.environ.get('CAPTURE_DIR')
    dest=Path(save) if save else None
    if dest:
        dest.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, patch.object(session,'STORE',Path(tmp)/'profiles.json'), make_server() as server:
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
                try:
                    page=browser.new_page(viewport={'width':430,'height':834},is_mobile=True,has_touch=True)
                    errors=[]
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.goto(server.url)
                    results=exercise(page,dest)
                    assert not errors,errors
                    print(json.dumps(dict(**results,chromium=browser.version),indent=2))
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__=='__main__':
    main()
