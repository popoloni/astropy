"""Keep local instructions usable in a checkout, a source ZIP and the portable build."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

from utilities import build_ios


ROOT = Path(__file__).resolve().parents[1]
GUIDE = 'documentation/guide/AstroScope_Guide.pdf'


def manuals():
    yield ROOT / 'README.md'
    for folder in ('documentation', 'legacy', 'mobile_app', 'plots', 'tests', 'utilities', 'wrappers'):
        yield from (ROOT / folder).rglob('*.md')


def local_links(markdown):
    # The guides use inline links. Ignore example code and network references.
    prose = re.sub(r'^```.*?^```', '', markdown, flags=re.MULTILINE | re.DOTALL)
    for url in re.findall(r'\]\(([^)\s]+)\)', prose):
        parts = urlsplit(url)
        if not parts.scheme and not parts.netloc and parts.path:
            yield unquote(parts.path)


class DocumentationTest(unittest.TestCase):
    def test_device_guides_ship_in_both_languages(self):
        portable = set(build_ios.files())
        for model in ('DWARF_Mini','Vespera_Passengers'):
            for language in ('IT','EN'):
                stem = f'documentation/guide/{model}_{language}'
                self.assertIn(stem+'.md',portable)
                self.assertIn(stem+'.pdf',portable)
                pdf = (ROOT/(stem+'.pdf')).read_bytes()
                self.assertTrue(pdf.startswith(b'%PDF-') and b'%%EOF' in pdf[-32:])
                self.assertIn(model+'_'+language+'.pdf', (ROOT/'mobile_app/README.md').read_text(encoding='utf-8'))

    def test_manual_is_present_and_linked(self):
        with (ROOT / GUIDE).open('rb') as pdf:
            self.assertEqual(pdf.read(5), b'%PDF-')
            pdf.seek(-32, 2)
            self.assertIn(b'%%EOF', pdf.read())
        self.assertIn(GUIDE, build_ios.files())
        for page in ('README.md', 'documentation/README.md', 'mobile_app/README.md'):
            source = ROOT / page
            destinations = [(source.parent / link).resolve()
                            for link in local_links(source.read_text(encoding='utf-8'))]
            self.assertIn(ROOT / GUIDE, destinations, page)

    def test_relative_links_in_source_and_phone(self):
        portable = set(build_ios.files())
        for source in manuals():
            page = source.relative_to(ROOT).as_posix()
            markdown = source.read_text(encoding='utf-8')
            for link in local_links(markdown):
                destination = (source.parent / link).resolve()
                self.assertTrue(destination.is_relative_to(ROOT) and destination.exists(),
                                f'{page} links to missing file {link}')
                if page in portable:
                    self.assertIn(destination.relative_to(ROOT).as_posix(), portable,
                                  f'{page} links outside the portable ZIP to {link}')
