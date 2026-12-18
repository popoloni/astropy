"""Exercise the actual mobile URL builder offline. Node is desktop-only."""
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://en.wikipedia.org/wiki/'


def links(targets):
    js = """
        global.window = {};
        require('./mobile_app/wiki.js');
        const targets = JSON.parse(require('fs').readFileSync(0,'utf8'));
        const {url,link} = window.Wiki;
        console.log(JSON.stringify(targets.map(t => [url(t),link(t)])));
    """
    result = subprocess.run(['node', '-e', js], cwd=ROOT, check=True, timeout=15,
                            input=json.dumps(targets), encoding='utf-8', stdout=subprocess.PIPE)
    return json.loads(result.stdout)


@unittest.skipUnless(shutil.which('node'), 'Install Node for desktop link tests')
class WikipediaTests(unittest.TestCase):
    def test_designations(self):
        examples = {
            'M3 / NGC 5272': 'Messier_3',
            'Messier 031': 'Andromeda_Galaxy',
            'M33 / NGC 598 (Triangulum Galaxy)': 'Triangulum_Galaxy',
            'M45 (Pleiades - Seven Sisters)': 'Pleiades',
            'NGC 1435': 'NGC_1435',
            'NGC1499 (California Nebula)': 'California_Nebula',
            'NGC2237_44 / NGC 2237 (Rosette Nebula)': 'Rosette_Nebula',
            'NGC884_869 (Double Cluster - h and χ Persei)': 'Double_Cluster',
            'IC443 (Jellyfish Nebula)': 'IC_443',
            'NGC 6960/6992 Veil Nebula Complex': 'Veil_Nebula',
            'Rho_Oph / IC 4604': 'Rho_Ophiuchi_cloud_complex',
        }
        results = links([{'name': name} for name in examples])
        self.assertEqual([url for url, _ in results], [BASE + t for t in examples.values()])

    def test_first_member_and_empty_sky(self):
        a = {'name': 'NGC 1435', 'members': []}
        b = {'name': 'M45'}
        first, second, *empty = links([{'name': 'M45 + NGC 1435', 'members': [a,b]},
                                       {'members': [b,a]}, None, {}, {'name': '  '}])
        self.assertEqual(first[0], BASE + 'NGC_1435')
        self.assertIn('aria-label="Wikipedia · NGC 1435"', first[1])
        self.assertEqual(second[0], BASE + 'Pleiades')
        self.assertEqual(empty, [['', '']] * 3)

    def test_fallback_is_encoded_and_does_not_inject_markup(self):
        name = 'Deep field α " onmouseover="evil"><img src=x> & #test'
        (url, html), (query, _) = links([{'name': name}, {'name': 'IC1795'}])
        self.assertTrue(url.startswith(BASE + 'Special:Search?'))
        self.assertEqual(parse_qs(urlsplit(url).query), {'search': [name]})
        self.assertEqual(parse_qs(urlsplit(query).query), {'search': ['IC 1795']})
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append((tag, dict(attrs)))
        parser.feed(html)
        parser.close()
        self.assertEqual(len(tags), 1)
        tag, attrs = tags[0]
        self.assertEqual(tag, 'a')
        self.assertNotIn('onmouseover', attrs)
        self.assertEqual(attrs['href'], url)
        self.assertEqual(attrs['target'], '_blank')
        self.assertEqual(set(attrs['rel'].split()), {'noopener', 'noreferrer'})
        self.assertEqual(attrs['aria-label'], 'Wikipedia · ' + name)

    def test_catalogue_links_stay_on_wikipedia(self):
        from analysis.night_plan import get_objects_from_catalog
        objects = [{'name': obj.name} for obj in get_objects_from_catalog()]
        self.assertTrue(objects)
        for url, html in links(objects):
            self.assertTrue(url.startswith(BASE), url)
            self.assertIn('href="' + url + '"', html)
