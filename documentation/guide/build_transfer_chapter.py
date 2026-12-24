"""Refresh pp. 68–71 of the two published 72-page beta manuals, keeping page IDs."""
import argparse
import os
from pathlib import Path
import re

from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
import pymupdf as pdf

HERE = Path(__file__).resolve().parent
SITE = 'https://popoloni.github.io/astropy/'
MD = MarkdownIt()
NAVY = (0.05, 0.15, 0.24)
GREEN = (0.0, 0.4, 0.35)
STYLE = """
@page {size:595pt 842pt;margin:0}
*{box-sizing:border-box}
body{margin:0;font:12pt/1.39 Arial,sans-serif;color:#142c42}
section{width:595pt;height:842pt;position:relative;padding:0 32pt;break-after:page;
border-top:5pt solid #066555}
section:last-child{break-after:auto}
header,footer,nav{display:flex;justify-content:space-between;align-items:center;
font-size:9pt;font-weight:bold;color:#066555}
header{height:43pt;padding-top:9pt;border-bottom:1px solid #d5e0e5}
header span,footer span{color:#53677b}
h1{font-size:24pt;margin:12pt 0 7pt;line-height:1.13;color:#0c243b}
h3{font-size:1.12em;margin:1.05em 0 .25em;color:#066555;line-height:1.2}
p,ol{margin:.5em 0}ol{padding-left:1.35em}li{margin:.22em 0}
li::marker{font-weight:bold;color:#066555}
svg{width:87%;height:auto;display:block;margin:10pt auto 12pt}
nav,footer{position:absolute;left:32pt;right:32pt}
nav{bottom:64pt;background:#e5f6f2;border-radius:6pt;padding:11pt 12pt;font-size:10pt}
footer{bottom:16pt;height:32pt;border-top:1px solid #d5e0e5}
.faq p{margin:0}.faq h3{margin-top:1.25em}
"""


def chapter(browser, it):
    lang = 'IT' if it else 'EN'
    title = 'PIANI E TELESCOPI' if it else 'NIGHT FILE & TELESCOPE'
    pages = []
    for model, number, related in [('Vespera_Passengers', 68, 71), ('DWARF_Mini', 69, 70),
                                  ('DWARF_Mini', 70, 69), ('Vespera_Passengers', 71, 68)]:
        stem = f'{model}_{lang}'
        device = model.replace('_', ' ')
        faq = number >= 70
        heading = ('FAQ · ' if faq else '') + device
        md = (HERE / f'{stem}.md').read_text(encoding='utf-8')
        sections = re.split(r'^## \d+\. .+$', md, flags=re.M)
        if faq:
            # Section numbers refer to the linked field guide, not this volume.
            body = MD.render(sections[-1].replace('(sezione ', '(manuale Vespera, sezione ')
                             .replace('(section ', '(Vespera field guide, section '))
        else:
            intro = {
                ('DWARF_Mini', True): 'In **Plan → Tonight → Mini Sync** seleziona i campi. Per una verifica senza invio fermati a **Review plan → Check device**. Per programmare, controlla la coda e conferma **Invia al Mini** una sola volta.',
                ('DWARF_Mini', False): 'In **Plan → Tonight → Mini Sync**, select your fields. To check without sending, stop at **Review plan → Check device**. To schedule, check the queue and confirm **Invia al Mini** only once.',
                ('Vespera_Passengers', True): 'In **Plan → Tonight → Bozza in Singularity**, accedi al profilo Vaonis. Scegli A (generico), B (strumento e filtro) o B con nuove riprese multi-notte (C). Verifica **Anteprima Singularity** e conferma la creazione.',
                ('Vespera_Passengers', False): 'In **Plan → Tonight → Bozza in Singularity**, sign in to Vaonis. Choose A (generic), B (instrument and filter) or B with new multi-night captures (C). Review **Anteprima Singularity** and confirm draft creation.',
            }[model, it]
            body = MD.render(intro) + (HERE / f'{stem}.svg').read_text(encoding='utf-8')
            body += MD.render(sections[1].strip().split('\n\n', 1)[1])
        guide = 'Manuale completo' if it else 'Full field guide'
        jump = ('Schema' if it else 'Transfer diagram') if faq else 'FAQ'
        index = 'Indice' if it else 'Contents'
        pages.append((heading, stem, related, f"""
        <section><header>11　 /　 {title}<span>ASTROSCOPE　 /　 RC5</span></header>
          <h1>{heading}</h1><article class="{'faq' if faq else 'route'}">{body}</article>
          <nav><div>{guide} · {device} (PDF) ↗</div><div>{jump}　 {related} →</div></nav>
          <footer>AstroScope　 /　 1.5.0 beta 1<span>{index}</span><span>{title}</span>{number}　 /　 72</footer>
        </section>"""))
    page = browser.new_page()
    page.emulate_media(media='print')
    page.set_content(f'<meta charset="utf-8"><style>{STYLE}</style>' + ''.join(p[3] for p in pages))
    page.evaluate("""async () => {
      await document.fonts.ready;
      for (const s of document.querySelectorAll('section')) {
        const a=s.querySelector('article'), limit=s.querySelector('nav').getBoundingClientRect().top-10;
        for(let pt=13;pt>=10.5;pt-=.25) {
          a.style.fontSize=pt+'pt';
          if (a.getBoundingClientRect().bottom<=limit) break;
          if (pt===10.5) throw Error('Overflow: '+s.querySelector('h1').innerText);
        }
      }
    }""")
    raw = page.pdf(print_background=True, prefer_css_page_size=True)
    page.close()
    return pdf.open(stream=raw, filetype='pdf'), pages


def replace_text(page, box, text, size, colour=NAVY, bold=False):
    # Keep the original illustrations, panels and rules under the text.
    page.add_redact_annot(box, fill=False)
    page.apply_redactions(images=0, graphics=0)
    space = page.insert_textbox(box, text, fontsize=size, fontname='hebo' if bold else 'helv',
                                lineheight=1.22, color=colour)
    if space < 0:
        raise ValueError(f'Text does not fit on page {page.number+1}: {text}')


def jump(page, box, target):
    page.insert_link({'kind': pdf.LINK_GOTO, 'from': pdf.Rect(box), 'page': target-1})


def update(browser, source, output, it):
    prefix = 'Manuale' if it else 'Guide'
    filename = f'AstroScope_{prefix}_1_5_0_beta1.pdf'
    with pdf.open(source / filename) as doc:
        toc = doc.get_toc()
        assert len(doc) == 72 and [row[2] for row in toc[-5:]] == list(range(68, 73))
        overlay, pages = chapter(browser, it)
        with overlay:
            assert len(overlay) == len(pages)
            for i, (heading, stem, related, _) in enumerate(pages):
                number = 68+i
                page = doc[number-1]
                page.add_redact_annot(page.rect, fill=False)
                page.apply_redactions(images=1, graphics=2)
                page.show_pdf_page(page.rect, overlay, i, keep_proportion=False)
                page.insert_link({'kind':pdf.LINK_URI, 'from':pdf.Rect(32,740,355,781),
                                  'uri':f'{SITE}downloads/{stem}.pdf'})
                jump(page, (375,740,563,781), related)
                jump(page, (160,794,275,833), 2)
                jump(page, (508,794,566,833), number+1)
                toc[-5+i][1] = heading

        # The original index has a 13.55 pt grid and a separate number column.
        index = doc[1]
        replace_text(index, (305,632,532,687), '', 9)
        for i, (heading, *_) in enumerate(pages):
            top = 632.1+i*13.55
            index.insert_text((306,top+10.6),heading,fontsize=9.6,color=NAVY)
            jump(index, (306,top,560,top+13.4),68+i)
        for n in range(62,68):
            caption = 'ESEMPIO BETA INIZIALE    /    INVIO RC5: PAG. 68' if it else 'EARLY BETA EXAMPLE    /    RC5 TRANSFER: P. 68'
            replace_text(doc[n-1], (281,19,563,41), caption, 9.2, GREEN, True)
            jump(doc[n-1], (281,19,563,41),68)
        note = ('Il JSON si riapre in AstroScope. Per trasferire il piano non occorre ricrearlo a mano: usa il profilo Vaonis (pag. 68) o invia direttamente al DWARF Mini (pag. 69).' if it else
                'Reopen this JSON in AstroScope. No need to retype a plan: use the Vaonis profile (p. 68) or send directly to the DWARF Mini (p. 69).')
        replace_text(doc[64], (43,733,552,773), note, 10.4)
        final = doc[71]
        check = ('Verifica la bozza in Singularity senza premere Start plan. Sul Mini, Check device non programma nulla; Invia al Mini abilita la partenza automatica. Evita un secondo invio.' if it else
                 'Check the draft in Singularity without tapping Start plan. On the Mini, Check device does not schedule anything; Invia al Mini allows automatic start. Do not send twice.')
        replace_text(final, (57,302,563,343), check, 11)
        evidence = ('Le schermate iniziali illustrano la prima beta. Le pagine 68-71 descrivono RC5. Su iPhone le tre bozze Vaonis sono apparse dopo la pulizia del profilo: non significa che la pulizia sia necessaria. La prova non certifica le riprese.' if it else
                    'Earlier screenshots show the first beta. Pages 68-71 cover RC5. All three Vaonis drafts appeared on iPhone after profile cleanup. This does not make cleanup necessary or establish that the telescope took any images.')
        replace_text(final, (47,488,550,546), evidence, 10.5, (1,1,1))
        for link in final.get_links():
            if link.get('uri','').startswith('https://github.com/popoloni/astropy/tree/'):
                link['uri'] = 'https://github.com/popoloni/astropy/tree/feature/1.5.0-beta.1/documentation/night-plans'
                final.update_link(link)
        doc.set_toc(toc)
        doc.save(output / filename, garbage=4, deflate=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('originals', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('BROWSER_PATH'))
        try:
            for it in (True, False):
                update(browser, args.originals, args.output, it)
        finally:
            browser.close()
