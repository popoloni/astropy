"""Desktop verification of every illustrated lesson and internal guide link."""
import argparse
import json
from pathlib import Path

import fitz
from PIL import Image
from lessons import sections, related


def destinations(page):
    # PyMuPDF exposes ReportLab's Fit destinations as one-based strings on
    # some versions, and zero-based GOTO pages on others.
    result = []
    for link in page.get_links():
        assert page.rect.contains(link['from']), (page.number+1, link['from'])
        page_id = link['page']
        result.append(int(page_id) if isinstance(page_id, str) else page_id + 1)
    return result


def verify(pdf, evidence):
    summary=json.loads((evidence/'summary.json').read_text())
    assert summary['passed'] and summary['observatories']=='pass'
    assert '1.4.2' in pdf.metadata['title']
    images = {f.stem:f for name in ('setup_sky_night','observing','balcony','exposure','preferences','observatories')
              for f in (evidence/name).glob('*.png')}
    lessons = [row for topic, rows in sections for row in rows]
    by_name = {row[0]: page for page, row in enumerate(lessons, 3)}
    assert len(lessons) == len(by_name) == len(pdf) - 3
    # Printed cross-references in the upgrade, setup and measuring lessons.
    assert [by_name[k] for k in ('angles','guard','applied','obs-manager','obs-setup','obs-backup')] == [38,45,46,56,59,60]
    expected_index = []
    outline = [[1, 'AstroScope 1.4.2', 1], [1, 'Contents', 2]]
    n = 3
    for topic, rows in sections:
        outline.append([1, topic, n])
        outline.extend([2, lesson[1], i] for i, lesson in enumerate(rows,n))
        expected_index.append(n)
        expected_index.extend(range(n, n+len(rows)))
        n += len(rows)
    expected_index.extend([len(pdf), 2, 3])
    assert destinations(pdf[0]) == [by_name[k] for k in ('setup','obs-manager','angles','exposure-mini')] + [2]
    assert destinations(pdf[1]) == expected_index
    outline.append([1, 'Verification and device checklist', len(pdf)])
    assert pdf.get_toc() == outline
    def normal(s):
        return ''.join(s.split())
    for i, page in enumerate(pdf,1):
        content = page.get_text()
        assert '1.4.2' in content, i
        assert '\ufffd' not in content and '\x00' not in content, i
        for block in page.get_text('blocks'):
            assert page.rect.contains(fitz.Rect(block[:4])), (i, block[:4])
        if i >= 3:
            links = [2, i+1 if i < len(pdf) else 2]
            if i < len(pdf) and lessons[i-3][0] in related:
                links.insert(0, by_name[related[lessons[i-3][0]]])
            assert destinations(page) == links, i
        if 3 <= i < len(pdf):
            key,title,intro,steps,check = lessons[i-3]
            for text in [title, intro, *[part for step in steps for part in step], check]:
                assert normal(text) in normal(content), (i, text)
        elif i == 1:
            key = 'sky-full'
        else:
            continue
        embedded, = page.get_images()
        pix = fitz.Pixmap(pdf,embedded[0])
        with Image.open(images[key]) as capture:
            assert capture.size == (pix.width,pix.height)
            assert capture.convert('RGB').tobytes() == pix.samples, (i, key)
    return dict(pages=len(pdf), illustrated_lessons=len(lessons), matched_screenshots=len(lessons),
                internal_links=sum(len(page.get_links()) for page in pdf), bookmarks=len(pdf.get_toc()),
                passed=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf')
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    with fitz.open(args.pdf) as pdf:
        print(json.dumps(verify(pdf,args.evidence), indent=2))
