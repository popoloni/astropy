"""Desktop verification of every illustrated lesson and internal guide link."""
import argparse
import json
from pathlib import Path

import fitz
from PIL import Image
from lessons import sections


def destinations(page):
    # PyMuPDF exposes ReportLab's Fit destinations as one-based strings on
    # some versions, and zero-based GOTO pages on others.
    result = []
    for link in page.get_links():
        page_id = link['page']
        result.append(int(page_id) if isinstance(page_id, str) else page_id + 1)
    return result


def verify(pdf, evidence):
    assert json.loads((evidence/'summary.json').read_text())['passed']
    images = {f.stem:f for name in ('setup_sky_night','observing','balcony','exposure','preferences')
              for f in (evidence/name).glob('*.png')}
    lessons = [row for topic, rows in sections for row in rows]
    by_name = {row[0]: page for page, row in enumerate(lessons, 3)}
    assert len(lessons) == len(by_name) == len(pdf) - 3
    expected_index = []
    n = 3
    for topic, rows in sections:
        expected_index.append(n)
        expected_index.extend(range(n, n+len(rows)))
        n += len(rows)
    expected_index.extend([len(pdf), 2, 3])
    assert destinations(pdf[0]) == [by_name[k] for k in ('setup','map','exposure-mini','angles')] + [2]
    assert destinations(pdf[1]) == expected_index
    assert [row for row in pdf.get_toc() if row[0]==2] == [
        [2, lesson[1], i] for i, lesson in enumerate(lessons,3)]
    def normal(s):
        return ''.join(s.split())
    for i, page in enumerate(pdf,1):
        content = page.get_text()
        assert '\ufffd' not in content and '\x00' not in content, i
        for block in page.get_text('blocks'):
            assert page.rect.contains(fitz.Rect(block[:4])), (i, block[:4])
        if i >= 3:
            assert destinations(page) == [2, i+1 if i < len(pdf) else 2], i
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
