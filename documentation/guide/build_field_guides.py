"""Desktop-only illustrated manuals. All accounts, telescopes and locations are fixtures."""
import base64
from contextlib import contextmanager
from datetime import datetime
import html
import os
from pathlib import Path
import random
import re
import sys
import tempfile
from threading import Thread
from unittest.mock import patch
from uuid import uuid4

import pymupdf
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from config import session
from mobile_app import ios_app, orion
from tests.test_orion import Library
from utilities import time_sim

BASE = 'https://github.com/popoloni/astropy/blob/feature/1.5.0-beta.1/'
WEB = 'https://popoloni.github.io/astropy/'
MD = MarkdownIt().enable('table')
NOW = datetime.fromisoformat('2026-12-24T18:38:00+01:00')


def data_uri(raw):
    return 'data:image/png;base64,' + base64.b64encode(raw).decode('ascii')


@contextmanager
def mock_server():
    library = Library()
    library.obs['name'] = 'Milano · Demo'
    library.items.append(dict(id=str(uuid4()), version=str(uuid4()), name='Demo', profile=42,
                              instrument='vespera-abc123', filter='NONE',
                              observatory=library.obs['id'], observatory_name=library.obs['name'],
                              night_date='2026-12-24T16:44:00Z', targets=[]))
    with tempfile.TemporaryDirectory() as tmp, \
            patch.object(session,'STORE',Path(tmp)/'observatory.json'), \
            patch.object(orion,'_http',library.request), \
            patch.object(time_sim,'SIMULATED_DATETIME',NOW), \
            patch('time.time',return_value=NOW.timestamp()), \
            patch('socket.create_connection',side_effect=AssertionError('External network disabled')), \
            ios_app.make_server() as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.url
        finally:
            server.shutdown()
            thread.join()


def passenger_screens(browser):
    """Capture only the relevant controls, never a live profile or password field."""
    images = {}
    with mock_server() as url:
        page = browser.new_page(viewport={'width': 430,'height': 980},device_scale_factor=2,
                                timezone_id='Europe/Rome',is_mobile=True,has_touch=True)
        page.set_default_timeout(12000)
        page.goto(url+'#singularity')
        def capture(n, first, last=None):
            a = page.locator(first)
            a.evaluate("e=>e.scrollIntoView({block:'start'})")
            page.wait_for_timeout(120)
            b = page.locator(last or first)
            one,two = a.bounding_box(),b.bounding_box()
            clip = dict(x=one['x'], y=one['y'], width=one['width'],
                        height=two['y']+two['height']-one['y'])
            assert clip['y'] >= 0 and clip['y']+clip['height'] < 980
            images[n] = data_uri(page.screenshot(clip=clip))
        expect(page.locator('#orionSelect')).to_be_visible()
        capture(1,'#nightChoices','#bookings')
        capture(2,'#deepSummary')
        page.locator('#orionFields details').first.locator('summary').click()
        page.click('#orionTest')
        page.fill('#orionEmail','user@example.invalid')
        page.fill('#orionPassword','mock-pass')
        page.click('#orionConnect')
        expect(page.locator('#orionReview')).to_be_visible()
        page.check('#orionAdvanced')
        capture(3,'#orionDevice','#orionBinding')
        page.click('#orionReview')
        expect(page.locator('#orionApproval')).to_be_visible()
        capture(4,'#orionApproval')
        page.check('#orionConsent')
        page.click('#orionCreate')
        expect(page.locator('#orionMessage')).to_have_attribute('data-result','verified')
        capture(5,'#orionMessage')
        page.click('#orionAudit')
        expect(page.locator('#orionBackupStatus')).to_be_visible()
        capture(6,'#orionReport > button','#orionBackupStatus')
        capture(7,'#deviceTools')
        page.close()
    return images


def mini_screens(lang):
    with pymupdf.open(HERE/f'AstroScope_Mini_Sync_RC4_{lang}.pdf') as pdf:
        return {p.number+1:data_uri(pdf.extract_image(p.get_images()[0][0])['image'])
                for p in pdf if p.get_images()}


# Shared line art for the offline Markdown diagrams and the printed vector pages.
ICONS = {
    'planner': '<rect x="-16" y="-14" width="32" height="29" rx="4"/>'
               '<path d="M-16-5H16M-8-17v6M8-17v6M-10 8l7-7 6 6 7-6"/><circle cx="10" cy="1" r="2"/>',
    'mini': '<rect x="-19" y="-12" width="38" height="20" rx="6"/>'
            '<circle cx="8" cy="-2" r="7"/><circle cx="-10" cy="-2" r="3"/>'
            '<path d="M-11 9v4h22V9M-14 16h28"/>',
    'cloud': '<path d="M-8 12h-2a9 9 0 0 1-1-18 12 12 0 0 1 23 2 8 8 0 0 1 0 16H8"/>'
             '<path d="M0 16V-3M-6 3l6-6 6 6"/>',
    'phone': '<rect x="-11" y="-18" width="22" height="36" rx="4"/>'
             '<path d="M-3-14h6M-2 14h4M-6 0l4 4 8-9"/>',
    'vespera': '<rect x="-10" y="-18" width="20" height="28" rx="8"/>'
               '<path d="M0-18V2a5 5 0 0 1-10 0M-6 9l-7 9M6 9l7 9M0 10v8"/>'
               '<circle cx="5" cy="-10" r="2.5"/>',
}


def transfer_diagram(mini, it):
    """The arrows represent transfers, not additional commands to run."""
    def tr(italian, english):
        return italian if it else english

    if mini:
        title = 'AstroScope → DWARF Mini ↔ DWARFLAB'
        steps = [
            ('planner', 'AstroScope', tr('Calcola la notte e scegli i campi.', 'Plan the night and select the fields.')),
            ('mini', 'DWARF Mini', tr('Piano in coda • partenza automatica', 'Queued schedule • automatic start')),
            ('phone', 'DWARFLAB', tr('Ripeti Sync solo se modifichi il piano.', 'Sync again only if you edit the schedule.')),
        ]
        arrows = [tr('Wi-Fi • Invia al Mini al massimo 12 ore prima', 'Wi-Fi • Invia al Mini up to 12 hours ahead'),
                  tr('Sincronizzazione con il Mini • Wi-Fi', 'Two-way sync with the Mini • Wi-Fi')]
    else:
        title = tr('AstroScope → Profilo Vaonis → Singularity → Vespera',
                   'AstroScope → Vaonis profile → Singularity → Vespera')
        steps = [
            ('planner', 'AstroScope', tr('Controlla la notte in anteprima.', 'Review the night in the preview.')),
            ('cloud', tr('Profilo remoto Vaonis', 'Remote Vaonis profile'),
             tr('Bozza salvata sul server, non sul telescopio.', 'Draft saved on the server, not the telescope.')),
            ('phone', 'Singularity', tr('Plan My Night • fermati qui per la sola bozza.', 'Plan My Night • stop here for a draft only.')),
            ('vespera', 'Vespera Passengers', tr('Piano attivato • attesa o esecuzione', 'Active plan • waiting or running')),
        ]
        arrows = [tr('Internet • Crea bozza in Singularity', 'Internet • Crea bozza in Singularity'),
                  tr('Internet • sincronizza con lo stesso account', 'Internet • sync with the same account'),
                  tr('Solo sul campo • Wi-Fi del Vespera + Start plan', 'In the field only • Vespera Wi-Fi + Start plan')]

    height = 136 * len(steps) - 18
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 {height}" width="560" height="{height}" '
           'role="img" aria-labelledby="route-title" font-family="Arial, sans-serif">',
           f'<title id="route-title">{html.escape(title)}</title>',
           f'<rect width="560" height="{height}" rx="16" fill="#0b192c"/>']
    for i, (icon, name, detail) in enumerate(steps):
        active = icon == 'vespera'
        accent = '#ffc476' if active else '#78ead5'
        y = 16 + 136*i
        if i:
            reverse = mini and i == 2
            dash = ' stroke-dasharray="4 5"' if active else ''
            svg.append(f'<g transform="translate(0 {y-50})">'
                       f'<g stroke="{accent}" fill="none" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
                       f'<path d="M59 6v38"{dash}/><path d="M52 37l7 7 7-7"/>')
            if reverse:
                svg.append('<path d="M52 13l7-7 7 7"/>')
            svg.append(f'</g><text x="104" y="31" font-size="17" font-weight="bold" fill="{accent}">'
                       f'{html.escape(arrows[i-1])}</text></g>')
        svg.append(f'<g transform="translate(0 {y})">'
                   f'<rect x="16" width="528" height="86" rx="11" fill="#152e48" stroke="{accent if active else "#284662"}"/>'
                   f'<circle cx="59" cy="43" r="29" fill="#0b192c"/>'
                   f'<g transform="translate(59 43)" stroke="{accent}" fill="none" stroke-width="2" '
                   f'stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>'
                   f'<text x="104" y="36" font-size="23" font-weight="bold" fill="#ffffff">{html.escape(name)}</text>'
                   f'<text x="104" y="64" font-size="17.5" fill="#d0dfed">{html.escape(detail)}</text>'
                   f'<text x="524" y="34" text-anchor="end" font-size="16" font-weight="bold" fill="{accent}">{i+1:02}</text></g>')
    return '\n'.join(svg + ['</svg>']) + '\n'


def sky(colour, seed):
    rand = random.Random(seed)
    stars = ''.join(f'<circle cx="{rand.randrange(640)}" cy="{rand.randrange(330)}" r="{rand.random()**3*1.7+.3:.1f}" fill="white" opacity="{rand.uniform(.25,.95):.2f}"/>' for _ in range(255))
    grid = ''.join(f'<circle cx="465" cy="130" r="{r}" fill="none" stroke="#88accc" stroke-opacity=".18"/>' for r in range(48,550,48))
    return f"""<svg viewBox="0 0 640 330" width="100%" aria-hidden="true">
      {grid}{stars}
      <path d="M -5 237 Q 194 83 399 135 T 660 119" stroke="{colour}" stroke-width="1.7" fill="none" stroke-dasharray="6 6"/>
      <g transform="translate(465,130) rotate(12)" stroke="{colour}" fill="none">
      <rect x="-68" y="-51" width="136" height="102" stroke-width="1.7"/>
      <circle r="13"/><path d="M-21 0h42 M0 -21v42"/></g>
      <path d="M0 271l94 -42 56 21 135 -55 83 68 148 -40 124 48v60H0Z" fill="#152e48"/>
      <path d="M0 251l118 30 88 -26 81 20 85 -18 66 16 117 -30 85 23v65H0Z" fill="#0c1c30"/>
      <path d="M0 301H640M62 301v29M189 301v29M316 301v29M443 301v29M570 301v29" stroke="#68859e" stroke-width="3"/></svg>"""


CSS = """
@page {size:640px 1060px; margin:0}
* {box-sizing:border-box} body{margin:0;font:18px/1.42 Arial,sans-serif;color:#142c42}
section {position:relative;width:640px;height:1060px;padding:35px 40px;page-break-after:always}
section:last-child{page-break-after:auto}
header,footer{display:flex;align-items:center;justify-content:space-between;font-size:13px;
letter-spacing:1.2px;text-transform:uppercase;font-weight:bold}
header{height:30px;border-bottom:1px solid #cbd9df;padding-bottom:15px;color:var(--ink)}
footer{position:absolute;bottom:26px;left:40px;right:40px;border-top:1px solid #cbd9df;
padding-top:12px;letter-spacing:.3px;text-transform:none;color:#52677b}
h1,h2,h3,p,ul,ol{margin:0}h2{font-size:1.78em;line-height:1.08;letter-spacing:-.7px;
color:#0a1c30;margin:17px 0 15px} h2 span{color:var(--ink);font-weight:500}
h3{font-size:1.13em;margin:12px 0 4px;color:var(--ink)}
p{margin:9px 0}li{margin:6px 0}ol,ul{padding-left:1.4em}li::marker{font-weight:bold;color:var(--ink)}
table{font:inherit;font-size:.95em;width:100%;border-collapse:collapse;line-height:1.32;margin:12px 0}
th,td{text-align:left;vertical-align:top;padding:6px 9px;border-bottom:1px solid #ccdce2}
th{background:#122b42;color:#fff}td:first-child{width:31%;font-weight:600}
a{color:var(--ink);text-decoration:underline}code{font: .92em monospace;overflow-wrap:anywhere}
article{line-height:1.42}article>p:has(>strong:first-child):last-child{background:var(--tint);
border-left:3px solid var(--ink);padding:10px 12px}
figure{margin:14px 0 0;text-align:center}img{max-width:100%;max-height:var(--shot);border-radius:8px;
background:#091729}figcaption{font-size:12px;color:#52677b;line-height:1.3;margin-top:3px}
.cover {background:#0b192c;color:#f5faff;padding:40px}
.cover header,.cover footer{border-color:#35516b;color:var(--light)}
.cover footer a,.cover a{color:var(--light)}.cover svg{display:block;width:640px;margin:12px -40px 15px}
.cover h1{font-size:52px;letter-spacing:-1.9px;line-height:1.1;margin:13px 0}
.cover .kicker{color:var(--light);font-weight:bold;letter-spacing:2px;font-size:16px;margin-top:23px}
.cover .subtitle{font-size:21px;color:#c7d7e5}
.cover .lead{font-size:17px;line-height:1.38;color:#e5f1fc;margin:14px auto 0}
nav{display:grid;grid-template-columns:1fr 1fr;gap:7px 21px;margin-top:23px}
nav a{font-size:14px;line-height:1.3;text-decoration:none}
article svg{display:block;width:100%;height:auto;margin:18px auto}
.faq h3{margin:14px 0 4px;font-size:1.07em;line-height:1.2}
.faq p{margin:0}
"""


def render(browser, model, lang, images):
    it = lang=='IT'
    mini = model=='DWARF_Mini'
    title = 'DWARF Mini' if mini else 'Vespera Passengers'
    product = 'DWARFLAB  /  MINI SYNC RC4' if mini else 'VAONIS  /  SINGULARITY V2.6'
    edition = '1.5.0 beta 1 · RC5'
    label = 'Manuale operativo' if it else 'Field guide'
    caption = 'Esempio simulato · dati dimostrativi' if it else 'Simulated example · demo data'
    colour,ink,tint = ('#78ead5','#066555','#e5f6f2') if mini else ('#ffc476','#984308','#fff2dd')
    text = (HERE / f'{model}_{lang}.md').read_text(encoding='utf-8')
    parts = re.split(r'^## (\d+)\. (.+)$',text,flags=re.M)
    numbers = [int(n) for n in parts[1::3]]
    assert numbers == list(range(1, len(numbers)+1))
    pages = len(numbers)+1
    diagram = transfer_diagram(mini, it)
    svg_file = HERE/f'{model}_{lang}.svg'
    assert f']({svg_file.name})' in parts[3]
    svg_file.write_text(diagram, encoding='utf-8')
    def md(source):
        def link(match):
            href=match[1]
            if href.startswith('https:'):
                return match[0]
            filename,_,fragment=href.partition('#')
            relative=(HERE/filename).resolve().relative_to(ROOT)
            return 'href="'+html.escape(BASE+relative.as_posix()+('#'+fragment if fragment else ''))+'"'
        return re.sub('href="([^"]+)"',link,MD.render(source))
    toc=''.join(f'<a href="#s{i:02}">{i:02}　{html.escape(parts[3*i-1])}</a>' for i in numbers)
    def foot(i):
        return f'<footer><a href="{WEB}#beta">popoloni.github.io/astropy</a><span>AstroScope  /  {edition}</span><b>{i:02} / {pages:02}</b></footer>'
    lead='\n\n'.join(p for p in parts[0].strip().split('\n\n')[2:] if not p.startswith('['))
    sections=[f"""<section class="cover"><header>ASTROSCOPE &nbsp; / &nbsp; BALCONY EDITION <span>{lang} ・ {edition}</span></header>
    <div class="kicker">{product}</div><h1>{title}</h1>
    <div class="subtitle">{label} &nbsp; / &nbsp; Pythonista 3.4 + Juno 5</div>
    {sky(colour,1 if mini else 2)}
    <div class="lead">{md(lead)}</div><nav>{toc}</nav>{foot(1)}</section>"""]
    for i in numbers:
        heading,body=parts[3*i-1:3*i+1]
        # Screenshots still correspond to the seven walkthroughs after the new map.
        image = images.get(i-1)
        shot = f'<figure><img src="{image}"><figcaption>{caption}</figcaption></figure>' if image else ''
        content = md(body)
        if i == 1:  # Inline the vector artwork to keep diagram labels selectable in the PDF.
            content, replaced = re.subn(r'<p><img src="' + re.escape(svg_file.name) + r'" [^>]+></p>', diagram, content)
            assert replaced == 1
        kind = 'faq' if heading.startswith('FAQ') else 'chapter'
        sections.append(f"""<section id="s{i:02}"><header>AstroScope &nbsp; / &nbsp; {title}<span>{label} &nbsp; {lang}</span></header>
            <article class="{kind}"><h2><span>{i:02} / </span>{html.escape(heading)}</h2>{content}</article>{shot}{foot(i+1)}</section>""")
    page=browser.new_page(viewport={'width':640,'height':1000})
    page.set_content(f'<html lang="{lang.lower()}"><meta charset="utf-8"><title>{title} — {label}</title><style>{CSS}</style><body style="--light:{colour};--ink:{ink};--tint:{tint}">'+''.join(sections)+'</body></html>')
    page.emulate_media(media='print')
    sizes=page.evaluate("""async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()));
      return [...document.querySelectorAll('section')].map(s=>{
        const top=s.getBoundingClientRect().top, foot=s.querySelector('footer').getBoundingClientRect().top;
        const el=s.querySelector('article')||s.querySelector('.lead'), last=s.querySelector('figure,nav')||el;
        let size= s.className==='cover'?17:18.5;
        for(;size>=13;size-=.25){
          el.style.fontSize=size+'px';
          s.style.setProperty('--shot',Math.max(122,foot-el.getBoundingClientRect().bottom-63)+'px');
          if(last.getBoundingClientRect().bottom<=foot-12 && s.scrollWidth<=640) return size;
        }
        throw Error('Overflow '+s.id+' '+(last.getBoundingClientRect().bottom-top));
      })}""")
    pdf=page.pdf(print_background=True,prefer_css_page_size=True)
    page.close()
    out=HERE/f'{model}_{lang}.pdf'
    with pymupdf.open(stream=pdf,filetype='pdf') as doc:
        assert len(doc)==pages
        doc.set_toc([[1,title,1]]+[[1,parts[i*3-1],i+1] for i in numbers])
        doc.set_metadata({'title':f'{title} — {label} · {edition}', 'author':'AstroScope Balcony Edition'})
        for i,p in enumerate(doc):
            assert f'{i+1:02} / {pages:02}' in p.get_text()
        doc.save(out,garbage=4,deflate=True)
    print(out.name,sizes,out.stat().st_size)


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
        try:
            photos=passenger_screens(browser)
            for lang in ('IT','EN'):
                render(browser,'DWARF_Mini',lang,mini_screens(lang))
                render(browser,'Vespera_Passengers',lang,photos)
        finally:
            browser.close()
