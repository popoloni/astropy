"""Tap the real Sky drawing on a phone-sized viewport, with no internal pick calls."""
from datetime import datetime, timezone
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
from mobile_app import ios_app
from utilities import time_sim

TONIGHT = datetime(2026, 12, 17, 18, 45, tzinfo=timezone.utc)

# Observe the canvas draw calls. Labels can move when fonts, orientation,
# site, time or density change. The hit-testing logic is never consulted.
DRAWING = r"""
const sky = {labels: [], rings: []};
window.skyDrawing = sky;
const ctx = CanvasRenderingContext2D.prototype;
function watch(key, record) {
  const draw = ctx[key];
  ctx[key] = function(...args) {
    if (this.canvas.matches('#sky canvas')) record(this, ...args);
    return draw.apply(this, args);
  };
}
watch('fillRect', () => { sky.labels=[]; sky.rings=[]; });
watch('fillText', (c,t,x,y) => {
  if (/^(M|Melotte|NGC|IC) *[0-9]+$/.test(t)) sky.labels.push([t,x+c.measureText(t).width/2,y-5]);
});
watch('arc', (c,x,y,r) => { if (r===2.6) sky.rings.push([x,y]); });
"""

# Identify the rings in the initial zenith view by a separate radial
# projection. Avoid subpixel pairs that a finger cannot distinguish.
RINGS = """
canvas => {
  const w=canvas.clientWidth,h=canvas.clientHeight,rad=Math.PI/180;
  const scale=Math.min(w,h)/2/Math.tan(194*rad/4);
  const hits=[];
  for(const t of plan.catalog) {
    const [alt,az]=Sky.position(t.ra,t.dec,Date.now()/1000,plan.latitude,plan.longitude,plan.elevation);
    const r=scale*Math.tan((90-alt)*rad/2);
    const x=w/2-r*Math.sin(az*rad), y=h/2-r*Math.cos(az*rad);
    const distances=skyDrawing.rings.map(([a,b])=>Math.hypot(x-a,y-b)).sort((a,b)=>a-b);
    if(distances[0]<.05&&distances[1]>2) hits.push([t.name,x,y]);
  }
  return hits;
}
"""


def verify(page, url, dest):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.clock.set_fixed_time(TONIGHT)
    page.add_init_script(DRAWING)
    page.goto(url)
    canvas = page.locator('#sky canvas')
    picker = page.locator('[data-sk=pick]')
    full = page.locator('[data-sk=full]')
    canvas.wait_for(timeout=45000)
    expect(page.locator('[data-sk=notice]')).to_have_text('')
    names = picker.locator('option').all_text_contents()
    results = {}

    def reset():
        picker.select_option('')
        expect(page.locator('[data-sk=state]')).to_have_text('Sky overview')
        page.evaluate('() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve())))')

    def check(name):
        expect(picker).to_have_value(name, timeout=2500)
        expect(picker.locator('option:checked')).to_have_text(name)
        expect(page.locator('[data-sk=angle]')).to_contain_text('97.0°')
        assert page.evaluate('selected') == name

    def tap(name, x, y):
        box = canvas.bounding_box()
        page.touchscreen.tap(round(box['x'] + x), round(box['y'] + y))
        check(name)

    for mode in ('standard', 'full'):
        if mode == 'full':
            full.tap()
            expect(full).to_have_text('Exit')
        reset()
        labels = page.evaluate('skyDrawing.labels')
        assert len(labels) >= 3, labels
        if dest:
            page.screenshot(path=dest / (mode + '.png'))
        for label, x, y in labels:
            match = [n for n in names if n.split(' /')[0].split(' (')[0] == label]
            assert len(match) == 1, (label, match)
            tap(match[0], x, y)
            reset()
        rings = canvas.evaluate(RINGS)
        assert len(rings) >= 10, rings
        for name, x, y in rings:
            tap(name, x, y)
            reset()
        results[mode] = dict(labels=[row[0] for row in labels], rings=[row[0] for row in rings])
    full.tap()
    reset()
    # Test the native picker when the host only emits one of the two events.
    for event, name in [('input', 'IC405'), ('change', 'IC443 (Jellyfish Nebula)')]:
        picker.evaluate("""(node, [event, name])=> {
            node.value=name;
            node.dispatchEvent(new Event(event,{bubbles:true}));
        }""", [event, name])
        check(name)
    reset()
    # A tap with a little movement is still a tap. A pan, cancelled gesture
    # or pinch must never accidentally select an object on finger lift.
    name, x, y = canvas.evaluate(RINGS)[0]
    canvas.evaluate("""c=>{c.setPointerCapture=()=>{throw new Error('capture unavailable')}}""")
    tap(name, x, y)
    reset()
    gesture = """(c, [x, y, steps])=>{
      const rect=c.getBoundingClientRect();
      for(const [event,id,dx] of steps)c.dispatchEvent(new PointerEvent('pointer'+event,{
        pointerId:id,pointerType:'touch',clientX:rect.left+x+dx,clientY:rect.top+y
      }));
    }"""
    canvas.evaluate(gesture, [x, y, [('down', 1, 0), ('move', 1, 7), ('up', 1, 7)]])
    check(name)
    reset()
    for steps in [
        [('down', 1, 0), ('cancel', 1, 0), ('up', 1, 0)],
        [('down', 1, 0), ('move', 1, 25), ('up', 1, 0)],
        [('down', 1, 0), ('down', 2, 20), ('move', 2, 35), ('up', 2, 35), ('up', 1, 0)],
    ]:
        canvas.evaluate(gesture, [x, y, steps])
        expect(picker).to_have_value('')
        page.locator('[data-sk=dome]').tap()
        reset()
    assert not errors, errors
    return results


def main():
    directory = os.getenv('CAPTURE_DIR')
    dest = Path(directory) if directory else None
    if dest:
        dest.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp, patch.object(
            session, 'STORE', Path(tmp) / 'observatory.json'), patch.object(
                time_sim, 'SIMULATED_DATETIME', TONIGHT), ios_app.make_server() as server, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
        worker = threading.Thread(target=server.serve_forever, args=(.03,), daemon=True)
        worker.start()
        try:
            page = browser.new_page(viewport={'width': 430, 'height': 834}, device_scale_factor=3,
                                    is_mobile=True, has_touch=True, timezone_id='Europe/Rome')
            result = verify(page, server.url, dest)
            text = json.dumps(result, indent=2, ensure_ascii=False)
            if dest:
                (dest / 'touch.json').write_text(text, encoding='utf8')
            print(text)
        finally:
            browser.close()
            server.shutdown()
            worker.join()


if __name__ == '__main__':
    main()
