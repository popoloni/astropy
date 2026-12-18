"""Desktop Playwright tour of the balcony tools, including real local saves.

Set CAPTURE_DIR for screenshots and a validation log. The guide data comes
from a temporary profile store and synthetic camera frames, never user files.
BROWSER_PATH selects a Chromium executable. TEST_PROJECT selects a phone build.
"""
import base64
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, os.environ.get('TEST_PROJECT', str(Path(__file__).resolve().parents[1])))
from config import session
from mobile_app.ios_app import make_server


def exercise(page, dest):
    page.set_default_timeout(45000)
    expect.set_options(timeout=60000)
    loc = page.locator
    def val(k):
        return loc(f'[data-val="{k}"]')

    def at(element, dy=12):
        """Scroll the content pane. Never change app CSS to stage a screenshot."""
        if isinstance(element, str):
            element = loc(element).first
        element.evaluate("""(e,dy)=>{
          const pane=document.querySelector('#scrollPane');
          pane.scrollTop+=e.getBoundingClientRect().top-pane.getBoundingClientRect().top-dy;
        }""", dy)
        page.wait_for_timeout(120)

    evidence = {}
    def shot(name, message):
        print(name, message, flush=True)
        expect(loc('#toast')).to_be_hidden(timeout=7000)
        expect(loc('#results')).to_be_visible()
        assert page.evaluate("""()=>{
          const p=document.getElementById('scrollPane');
          return p.scrollWidth <= p.clientWidth + 1 &&
            document.getElementById('tabs').getBoundingClientRect().top===0 &&
            document.querySelector('[data-tab=balcony]').getAttribute('aria-pressed')==='true';
        }""")
        evidence[name] = message
        if dest:
            page.screenshot(path=str(dest/(name+'.png')))

    def persist(button):
        old = page.evaluate('plan.revision')
        with page.expect_response(lambda r:r.url.endswith('/edit')) as res:
            button.tap()
        assert res.value.status == 200, res.value.text()
        expect(loc('#results')).to_be_visible()
        expect(loc('#edit')).to_be_enabled()
        assert page.evaluate('plan.revision') > old

    def profile():
        return page.evaluate('plan.profile')

    expect(loc('#results')).to_be_visible()
    loc('#edit').tap()
    loc('#location').select_option('milano')
    loc('#scope').select_option('dwarf_mini')
    loc('#mount').select_option('altaz')
    loc('#date').fill('2026-12-17')
    loc('#settings button[type=submit]').tap()
    expect(loc('#results')).to_be_visible()
    assert page.evaluate('[plan.siteId,plan.scopeId,plan.mount,plan.date]')==[
        'milano','dwarf_mini','altaz','2026-12-17']
    loc('[data-tab=balcony]').tap()
    expect(loc('[data-a=save]')).to_be_enabled()
    assert profile()['limits']==[15,75,65,165]
    at('#fieldTabs')
    shot('angles','Milano site defaults, 15–75° altitude, 65–165° azimuth')
    at('[data-az]',62)
    shot('bearings',loc('[data-span]').inner_text())

    # A full turn must be represented unambiguously, and invalid input cannot save.
    loc('[data-a=turn]').tap()
    assert val('limits.2').input_value()=='0' and val('limits.3').input_value()=='360'
    val('limits.0').fill('85')
    expect(loc('[data-a=save]')).to_be_disabled()
    loc('[data-a=cancel]').tap()
    assert val('limits.0').input_value()=='15'
    for k in ['lower','from']:
        handle = loc(f'[data-handle={k}]')
        at(handle,160)
        box = handle.bounding_box()
        x,y = box['x']+box['width']/2,box['y']+box['height']/2
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x,y-25,steps=6)
        page.mouse.up()
    assert float(val('limits.0').input_value())>15 and float(val('limits.2').input_value())<65
    loc('[data-a=reset]').tap()
    assert val('limits.0').input_value()=='15'
    loc('.be-mode [data-mode=physical]').tap()
    expect(loc('[data-a=save]')).to_be_disabled()
    tape=loc('.be summary').filter(has_text='Where to place the tape')
    tape.tap()
    at(tape)
    assert loc('.be-box svg:visible').count()==2
    shot('tape','Both guides opened, plan and side elevation')
    tape.tap()
    dims=dict(heading=160,depth=65,left=140,right=190,top=145,bottom=-12,movement=2)
    for k,v in dims.items():
        val(k).fill(str(v))
    loc('[data-depth]').check()
    val('topDepth').fill('1')
    expect(loc('[data-a=save]')).to_be_disabled()
    val('topDepth').fill('72')
    expect(loc('[data-a=save]')).to_be_enabled()
    loc('[data-depth]').uncheck()
    assert val('topDepth').input_value()=='65'
    at('.be-mode')
    shot('dimensions',str(dims)+' · '+loc('[data-physical]').inner_text())
    persist(loc('[data-a=save]'))
    assert profile()['mode']=='physical' and all(profile()[k]==v for k,v in dims.items())
    at('[data-physical]',18)
    shot('physical',loc('[data-span]').inner_text()+' · '+loc('[data-physical]').inner_text())
    loc('[data-a=trace]').tap()
    expect(loc('.be-mode [data-mode=mask]')).to_have_attribute('aria-pressed','true')
    assert loc('.be-values .be-r').count()>=25
    loc('[data-a=cancel]').tap()
    persist(page.get_by_role('button',name='Restore previous opening'))
    assert profile()['mode']=='rect'
    loc('.be-mode [data-mode=mask]').tap()
    loc('[data-a=add]').tap()
    assert loc('.be-values .be-r').count()==6
    loc('[data-a=del][data-i="1"]').tap()
    rows=[[65,20,43],[90,15,54],[115,15,66],[140,12,63],[165,16,38]]
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            val(f'mask.{i}.{j}').fill(str(v))
    val('mask.2.2').blur()
    expect(loc('[data-a=save]')).to_be_enabled()
    at('.be-mode')
    shot('measured','Five clockwise samples '+str(rows))
    loc('[data-a=draw]').tap()
    chart=loc('[data-chart]')
    at(chart,80)
    box=chart.bounding_box()
    for x,y in [(0.66,0.83),(0.66,0.44),(0.73,0.44),(0.73,0.83)]:
        page.touchscreen.tap(box['x']+box['width']*x,box['y']+box['height']*y)
    loc('[data-a=undo]').tap()
    assert loc('[data-handle^="draft."]').count()==3
    page.touchscreen.tap(box['x']+box['width']*.73,box['y']+box['height']*.83)
    loc('[data-a=finish]').tap()
    val('margin').fill('1.25')
    val('roll').fill('5')
    val('roll').blur()
    draft=json.loads(loc('[data-json]').input_value())
    assert draft['mask']==rows and len(draft['blocks'][0])==4
    at(chart,56)
    shot('exclusion','Four corners '+str(draft['blocks'][0])+' · 1.25° buffer · 5° rotation')
    loc('[data-tab=report]').tap()
    expect(loc('#changes')).to_be_visible()
    shot('guard','Unsaved profile protected on leaving Balcony')
    loc('#stay').tap()
    assert val('margin').input_value()=='1.25'
    loc('.be summary').filter(has_text='Import or copy this profile').tap()
    loc('[data-a=copy]').tap()
    expect(loc('[data-import]')).to_have_text(re.compile('copied|selected'),timeout=3500)
    loc('[data-json]').fill('{')
    loc('[data-a=load]').tap()
    expect(loc('[data-import]')).to_contain_text('not valid JSON')
    loc('[data-json]').fill(json.dumps(draft))
    loc('[data-a=load]').tap()
    expect(loc('[data-badge]')).to_have_text('Imported draft')
    persist(loc('[data-a=save]'))
    saved=profile()
    assert saved['mode']=='mask' and saved['mask']==rows and saved['blocks']==draft['blocks']
    assert saved['margin']==1.25 and saved['roll']==5
    assert page.evaluate('plan.targets.length')>0
    at('[data-chart]',64)
    shot('applied',str(page.evaluate('plan.targets.length'))+' targets, new mask saved and reloaded')
    loc('[data-tool=observed]').tap()
    form=loc('#fieldBody form')
    obj=form.locator('select[name=object]')
    obj.select_option('-1')
    expect(loc('#custom')).to_be_visible()
    target=obj.locator('option').filter(has_text=re.compile(r'^M42\b')).first
    obj.select_option(target.get_attribute('value'))
    form.locator('[name=time]').fill('2026-12-17T20:00')
    form.locator('[name=edge]').select_option('bottom')
    form.locator('[name=kind]').select_option('centre')
    form.locator('[name=note]').fill('Example only · centre at the rail')
    form.locator('[name=note]').blur()
    at('#fieldTabs')
    assert obj.locator('option:checked').inner_text().startswith('M42')
    shot('edge','M42, lower edge, centre, 17 Dec 2026 at 20:00 CET, illustrative example')
    persist(form.locator('[type=submit]'))
    entry=page.evaluate('plan.observations[0]')
    assert 113<entry['az']<114 and 14<entry['alt']<15 and entry['predicted']==15
    loc('#review').tap()
    expect(loc('#preview button')).to_be_visible()
    at('#review',100)
    shot('refine',str(entry)+' · '+loc('#preview p').inner_text())
    loc('#preview summary').tap()
    expect(loc('#preview pre')).to_contain_text('Azimuth')
    loc('#preview summary').tap()
    persist(loc('#preview button'))
    assert len(profile()['mask'])>50 and profile()['blocks']==saved['blocks']
    assert any(abs(r[1]-entry['alt'])<.01 for r in profile()['mask'])
    persist(page.get_by_role('button',name='Restore previous opening'))
    assert profile()==saved
    loc('[data-tool=observed]').tap()
    remove=loc('[data-remove="0"]')
    remove.tap()
    expect(remove).to_have_text('Tap again to remove')
    persist(remove)
    assert page.evaluate('plan.observations.length')==0
    loc('[data-tool=photo]').tap()
    expect(loc('[data-pc=file]')).to_be_visible()
    at('#fieldTabs')
    shot('photo','Photo fit opened for Milano · Dwarf Mini · Alt/Az')
    photographs(page,at,shot,persist,profile,saved)
    return evidence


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
                    page=browser.new_page(viewport={'width':430,'height':834},device_scale_factor=2,
                                          is_mobile=True,has_touch=True)
                    errors=[]
                    page.on('pageerror',lambda e: errors.append(str(e)))
                    page.goto(server.url)
                    results=exercise(page,dest)
                    assert not errors,errors
                    if dest:
                        (dest/'checks.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
                    print(len(results),'screens checked',browser.version,flush=True)
                except Exception:
                    if dest:
                        page.screenshot(path=str(dest/'failure.png'))
                    print(page.locator('body').inner_text()[-850:],errors,flush=True)
                    raise
                finally:
                    browser.close()
        finally:
            server.shutdown()
            worker.join()


def photographs(page,at,shot,persist,profile,saved):
    """Render a known pinhole field using the local catalog, not real equipment."""
    def pc(name):
        return page.locator(f'[data-pc="{name}"]')

    def upload(photo):
        pc('file').set_input_files(photo)
        expect(pc('work')).to_be_visible()

    def touch(x,y):
        board=pc('board')
        at(board,260)
        box=board.bounding_box()
        scale=min(box['width']/800,box['height']/500)
        page.touchscreen.tap(box['x']+box['width']/2+(x-400)*scale,
                             box['y']+box['height']/2+(y-250)*scale)

    # Construct an 800 x 500 gnomonic test card centred on (RA=84, Dec=0)
    # with a 50.59 degree diagonal, in the orientation of a standard TAN WCS.
    # A ceiling and rail obscure part of the frame. Only the synthetic stars
    # inside the opening are present. No screenshot is altered.
    focal=math.hypot(800,500)/2/math.tan(math.radians(50.59/2))
    scale=math.degrees(1/focal)
    stamp='2026-12-17T22:00'
    field=page.evaluate("""async f=>{
      const c=document.createElement('canvas'), d=c.getContext('2d');
      c.width=800;c.height=500;
      d.fillStyle='#192532';d.fillRect(0,0,800,500);
      d.fillStyle='#386182';d.fillRect(0,40,800,406);
      const points=[];
      for(const s of await Sky.stars()){
        const a=(s.ra-84)*Math.PI/180,b=s.dec*Math.PI/180;
        if(Math.cos(a)<=0||s.mag>5.5)continue;
        const x=400-f*Math.tan(a),y=250-f*Math.tan(b)/Math.cos(a);
        if(x<8||x>792||y<48||y>437)continue;
        const r=Math.max(1.3,3-s.mag*.3);
        d.fillStyle='rgba(255,255,255,'+Math.max(.5,1.02-.09*s.mag)+')';
        d.beginPath();d.arc(x,y,r,0,Math.PI*2);d.fill();
        points.push({x,y,name:s.name});
      }
      return {raw:c.toDataURL('image/png').split(',')[1],points};
    }""",focal)
    assert len(field['points'])>=8
    photo={'name':'Orion-test.png','mimeType':'image/png','buffer':base64.b64decode(field['raw'])}
    upload(photo)
    expect(pc('stage')).to_be_disabled()
    for x,y in [(97,83),(140,394),(676,387),(661,79)]:
        xi,eta=(400-x)/focal,(250-y)/focal
        ra=84+math.degrees(math.atan(xi))
        dec=math.degrees(math.atan2(eta,math.hypot(1,xi)))
        alt,az=page.evaluate("""([ra,dec,t])=>Sky.position(ra,dec,Date.parse(t+'Z')/1000,
            plan.latitude,plan.longitude,plan.elevation||0)""",[ra,dec,stamp])
        pc("az").fill(f'{az:.5f}')
        pc("alt").fill(f'{alt:.5f}')
        touch(x,y)
    assert pc('stage').is_enabled(),pc('fit').inner_text()
    assert abs(float(re.search(r'Diagonal ([\d.]+)',pc('fit').inner_text())[1])-50.59)<.5
    at(pc('refs'),15)
    shot('manual',pc('points').inner_text()+' · '+pc('fit').inner_text())
    pc('undo').tap()
    pc('clear').tap()
    assert pc('stage').is_disabled()
    pc('source').select_option('star')
    pc('time').fill(stamp)
    expected={s['name'] for s in field['points']}
    named=next(pt for pt in field['points'] if pt['name']=='Betelgeuse')
    star=pc('star').locator('option').filter(has_text='Betelgeuse').first
    pc('star').select_option(star.get_attribute('value'))
    touch(named['x'],named['y'])
    assert 'Betelgeuse' in pc('points').inner_text()
    pc('starbox').locator('summary').tap()
    pc('match').tap()
    msg=pc('matchMsg').inner_text()
    assert 'candidate stars' in msg,msg
    names=pc('points').inner_text()
    assert sum(name in names for name in expected)>=6 and 'Betelgeuse' in names
    assert pc('stage').is_enabled()
    at(pc('time'),38)
    shot('starsetup','Named stars · 22:00 UTC · 50.59° diagonal · '+msg)
    at(pc('points'),12)
    shot('stars',msg+' · '+pc('fit').inner_text()+' · '+names)
    pc('source').select_option('wcs')
    header=f"""CTYPE1 = 'RA---TAN'
CTYPE2 = 'DEC--TAN'
IMAGEW = 800
IMAGEH = 500
CRVAL1 = 84
CRVAL2 = 0
CRPIX1 = 400.5
CRPIX2 = 250.5
CD1_1 = {-scale}
CD1_2 = 0
CD2_1 = 0
CD2_2 = {scale}
END"""
    pc('wcs').set_input_files({'name':'Orion-test.wcs','mimeType':'text/plain','buffer':header.encode()})
    expect(pc('fit')).to_contain_text('WCS centre')
    before=pc('fit').inner_text()
    pc('flip').uncheck()
    assert pc('fit').inner_text()!=before
    pc('flip').check()
    touch(400,250)
    assert 'Here' in pc('touch').inner_text()
    at(pc('time'),28)
    shot('wcs',before+' · '+pc('touch').inner_text())
    # Isolate a dark background, then edit individual pixels via the visible tools.
    def pixel():
        return pc('board').evaluate("e=>[...e.getContext('2d').getImageData(400,250,1,1).data]")
    auto=pixel()
    pc('blank').tap()
    dark=pixel()
    assert dark!=auto
    touch(400,250)
    assert pixel()==auto
    page.locator('.pc [data-tool=wall]').tap()
    touch(400,250)
    assert pixel()==dark
    pc('unpaint').tap()
    assert pixel()==auto
    pc('auto').tap()
    assert pixel()==auto
    pc('stage').tap()
    assert pc('review').is_visible(),pc('stageMsg').inner_text()
    summary=pc('summary').inner_text()
    assert '1 view' in summary and pc('save').is_disabled()
    # Independently solve the same frame and merge its matching sky strip.
    upload(photo)
    pc('source').select_option('star')
    pc('time').fill(stamp)
    pc('match').tap()
    assert pc('stage').is_enabled(),pc('matchMsg').inner_text()
    pc('stage').tap()
    assert '2 views' in pc('summary').inner_text()
    pc('remove').tap()
    assert pc('summary').inner_text()==summary
    pc('confirm').check()
    assert pc('save').is_enabled()
    at(pc('review'),15)
    assert float(pc('margin').input_value())==1.25
    shot('mask',summary+' · 1.25° inward allowance inherited from profile')
    persist(pc('save'))
    mapped=profile()
    assert mapped['mode']=='mask' and len(mapped['mask'])>45
    assert mapped['blocks']==saved['blocks'] and mapped['margin']==1.25
    persist(page.get_by_role('button',name='Restore previous opening'))
    assert profile()==saved


if __name__=='__main__':
    main()
