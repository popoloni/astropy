"""Profile removal safety tests. All seven records are synthetic, no Internet."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from config import session
from mobile_app import orion, night_files
from tests.test_orion import Library


class Seven(Library):
    def __init__(self):
        super().__init__()
        self.deletes = []
        for n in range(7):
            pid = str(uuid4())
            name = 'AstroScope test '+str(n) if n < 6 else 'My plan'
            self.items.append(dict(id=pid,version=str(uuid4()),name=name,profile=42,
                                   observatory=self.obs['id'],observatory_name=self.obs['name'],
                                   night_date='2026-12-24T16:44:00Z',
                                   targets=[dict(object='M44',plan=pid,resumable=False,
                                                 start_date='2026-12-24T23:44:00Z',
                                                 end_date='2026-12-25T01:14:00Z')]))

    def request(self, method, path, **kwargs):
        if method!='DELETE':
            return super().request(method,path,**kwargs)
        assert kwargs['token']=='mock-orion-secret' and kwargs.get('data') is None
        match,=[r for r in self.items if path==f"/profiles/42/plans/{r['id']}/"]
        self.deletes.append(match['id'])
        if self.mode!='noop':
            self.items.remove(match)
        if self.mode=='lost':
            raise orion.OrionError('Timeout')
        if self.mode=='concurrent':
            self.items[-1]['version']=str(uuid4())


class Cleanup(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.lib=Seven()
        self.original=deepcopy(self.lib.items)
        self.server=night_files.Transfers()
        self.addCleanup(self.server.orion.close)
        for obj in (patch.object(orion,'_http',self.lib.request),
                    patch.object(session,'STORE',self.root/'observatory.json'),
                    patch('socket.create_connection',side_effect=AssertionError('network disabled'))):
            obj.start()
            self.addCleanup(obj.stop)
        self.key=self.call('login',email='user@example.invalid',password='mock-pass')['connection']
        self.report=self.call('audit')
        self.rows=[r['tag'] for r in self.report['rows']]

    def call(self,verb,**params):
        body=dict(action='orion-'+verb,connection=getattr(self,'key',None))
        return self.server.handle(dict(body,**params),None,None)

    def prepare(self, rows=None):
        data=self.call('prepare-removal',snapshot=self.report['snapshot'],selection=rows if rows is not None else self.rows)
        self.assertEqual(self.lib.deletes,[])
        backup=json.loads((self.root/data['backup']).read_bytes())
        self.assertEqual(backup['plans'],self.original)
        self.assertNotIn('mock-orion-secret',str(backup))
        return data

    def execute(self, data, **changes):
        body=dict(ticket=data['ticket'],phrase='ELIMINA '+str(len(data['names'])),confirm=True)
        return self.call('remove',**dict(body,**changes))

    def test_only_explicitly_selected_records(self):
        selection=[r['tag'] for r in self.report['rows'] if r['name'].startswith('AstroScope ')]
        review=self.prepare(selection)
        self.assertEqual(review['remaining'],1)
        self.assertNotIn('My plan',review['names'])
        result=self.execute(review)
        self.assertTrue(result['verified'])
        self.assertEqual(result['removed'],6)
        self.assertEqual(self.lib.items,self.original[-1:])
        self.assertEqual(self.lib.writes+self.lib.manual_writes+len(self.lib.patches),0)

    def test_seven_and_no_bucket_delete(self):
        review=self.prepare()
        result=self.execute(review)
        self.assertTrue(result['verified'])
        self.assertEqual(result['removed'],7)
        self.assertEqual(self.call('audit')['count'],0)
        with self.assertRaises(ValueError):
            self.execute(review)
        self.assertEqual(len(set(self.lib.deletes)),7)

    def test_confirmation_disambiguates_identical_titles(self):
        for item in self.lib.items:
            item['name']='My plan'
        report=self.call('audit')
        selected=[r['tag'] for r in report['rows'][:2]]
        data=self.call('prepare-removal',snapshot=report['snapshot'],selection=selected)
        self.assertEqual(data['names'],['My plan','My plan'])
        for tag,label in zip(selected,data['labels']):
            self.assertIn(tag,label)
            self.assertIn('2026-12-24',label)
        self.assertFalse(self.lib.deletes)

    def test_no_backup_no_deletes(self):
        with patch('mobile_app.orion_library.backup',side_effect=OSError('full')):
            with self.assertRaises(OSError):
                self.prepare()
        with self.assertRaises(ValueError):
            self.call('remove',confirm=True,phrase='ELIMINA 7')
        self.assertFalse(self.lib.deletes)

    def test_bad_selection_or_stale_snapshot(self):
        for ids in ([],['fake'],self.rows+self.rows):
            with self.assertRaises(ValueError):
                self.prepare(ids)
        self.lib.items[0]['version']=str(uuid4())
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertFalse(self.lib.deletes)

    def test_changed_record_even_without_new_version(self):
        review=self.prepare()
        self.lib.items[-1]['name']='Changed'
        self.assertFalse(self.execute(review)['verified'])
        self.assertFalse(self.lib.deletes)

    def test_expired_wrong_phrase_or_no_confirmation(self):
        for wrong in (dict(confirm=False),dict(phrase='ELIMINA 6'),dict(ticket='wrong')):
            review=self.prepare()
            with self.assertRaises(ValueError):
                self.execute(review,**wrong)
        review=self.prepare()
        with patch('time.monotonic',return_value=self.server.orion.until-1):
            with self.assertRaises(ValueError):
                self.execute(review)
        self.assertFalse(self.lib.deletes)

    def test_abort_on_lost_reply_and_verify_without_retry(self):
        review=self.prepare()
        self.lib.mode='lost'
        result=self.execute(review)
        self.assertFalse(result['verified'])
        self.assertEqual(result['removed'],1)
        self.assertEqual(len(self.lib.deletes),1)
        self.assertEqual(self.call('audit')['count'],6)

    def test_noop_or_concurrent_writer_stops_batch(self):
        for mode in ('noop','concurrent'):
            self.lib.deletes.clear()
            self.report=self.call('audit')
            review=self.prepare()
            self.lib.mode=mode
            self.assertFalse(self.execute(review)['verified'])
            self.assertEqual(len(self.lib.deletes),1)

    def test_backup_changed_before_confirmation(self):
        review=self.prepare()
        (self.root/review['backup']).write_text('{"plans":[]}')
        self.assertFalse(self.execute(review)['verified'])
        self.assertFalse(self.lib.deletes)
