"""Singularity bridge tests: no real account, telescope or external transport."""
from contextlib import closing
from copy import deepcopy
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from analysis import plan_export
from config import session
from mobile_app import ios_app, night_files, orion
from tests.test_night_files import example, START


class Library:
    def __init__(self):
        self.items = []
        self.visits = []
        self.mode = 'ok'
        self.obs = dict(name='Milano', id=str(uuid4()), profile=42, latitude=45.46, longitude=9.19)
        self.writes = 0
        self.manuals = []
        self.manual_writes = 0
        self.patches = []

    def request(self, method, path, *, token=None, data=None, ignore_body=False):
        self.visits.append((method, path))
        if (method, path) == ('POST', '/auth/login/'):
            assert token is None and data == {'email': 'user@example.invalid', 'password': 'mock-pass'}
            return dict(token='mock-orion-secret', user=dict(id=42))
        assert token == 'mock-orion-secret'
        if (method, path) == ('GET', '/profiles/42/observatories/'):
            return dict(observatories=[deepcopy(self.obs)])
        if method == 'PATCH':
            assert ignore_body and set(data) == {'filter','version'}
            match, = [p for p in self.items if path == f"/profiles/42/plans/{p['id']}/"]
            self.patches.append(deepcopy(data))
            if self.mode != 'no-ack':
                match.update(data)
            if self.mode in ('lost','no-ack'):
                raise orion.OrionError('Timeout')
            if self.mode == 'wrong-body':
                match['targets'][0]['object']='M45'
            return None
        if path == '/profiles/42/manualTargets/':
            if method == 'GET':
                return {'manual_targets': deepcopy(self.manuals)}
            assert method == 'POST' and ignore_body and data['profile'] == 42
            self.manual_writes += 1
            if self.mode != 'no-manual':
                self.manuals.append(deepcopy(data))
            if self.mode in ('lost-manual', 'no-manual'):
                raise orion.OrionError('Timeout')
            return None
        assert path == '/profiles/42/plans/'
        if method == 'GET':
            return dict(plans=deepcopy(self.items))
        assert method == 'POST' and ignore_body and data['profile'] == 42
        self.writes += 1
        if self.mode != 'no-ack':
            self.items.append(deepcopy(data))
        if self.mode == 'lost' or self.mode == 'no-ack':
            raise orion.OrionError('Timeout')
        if self.mode == 'wrong-version':
            self.items[-1]['version'] = str(uuid4())
        if self.mode == 'uppercase':
            self.items[-1]['id'] = data['id'].upper()


class Bridge(TestCase):
    def setUp(self):
        self.server = night_files.Transfers()
        self.addCleanup(self.server.orion._clear)
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.library = Library()
        for change in (patch.object(session, 'STORE', Path(self.tmp.name)/'observatory.json'),
                       patch.object(orion, '_http', self.library.request),
                       patch('time.time', return_value=START-7200),
                       patch('socket.create_connection', side_effect=AssertionError('Network disabled'))):
            change.start()
            self.addCleanup(change.stop)
        self.jobs = ios_app._PlanRequests()
        ready = Event()
        ready.set()
        self.result = ios_app.NightResult()
        self.result.site = (45.46, 9.19, 'Milano')
        self.result.snapshots = {'longest_duration': example(scope=plan_export.PASSENGER)}
        self.result.vaonis_refs = {'longest_duration': {1: dict(id='M42',type='ODE',ra=83.725,de=-5.5)}}
        self.jobs.jobs['job1'] = ({},ready,[self.result])
        self.fields = dict(job='job1',strategy='longest_duration',selected=[1],name='Test AstroScope')

    def invoke(self, action, **opts):
        body = dict(self.fields, **opts, action='orion-'+action)
        return self.server.handle(body,self.jobs,ios_app._decode)

    def login(self):
        result = self.invoke('login',email='user@example.invalid',password='mock-pass')
        self.assertEqual(result['sites'][0]['name'],'Milano')
        self.assertNotIn('mock-',json.dumps(result))
        self.assertNotIn(self.library.obs['id'],json.dumps(result))
        self.fields.update(connection=result['connection'],observatory=result['sites'][0]['key'])
        return result

    def review(self):
        result = self.invoke('review')
        self.assertIn('M42',result['message'])
        self.fields.update(ticket=result['ticket'],confirm=True)

    def test_create_and_verify_once(self):
        self.login()
        self.review()
        self.assertEqual(self.library.writes,0)
        self.assertTrue(self.invoke('create')['verified'])
        with self.assertRaises(ValueError):
            self.invoke('create')
        del self.jobs.jobs['job1']
        self.assertTrue(self.invoke('verify')['verified'])
        self.assertEqual(self.library.writes,1)
        self.assertEqual(self.library.items[0]['targets'][0]['object'],'M42')
        self.assertFalse(list(Path(self.tmp.name).iterdir()))
        self.invoke('disconnect')
        self.assertIsNone(self.server.orion.profile)
        with self.assertRaises(ValueError):
            self.invoke('verify')

    def test_generic_and_linked_same_selection_independent_confirmations(self):
        self.login()
        name='AstroScope 2027-01-10 V2.5 '
        self.fields.update(name=name+'A',advanced=False,manual=False,resumable=False)
        review=self.invoke('review')
        self.assertIn('Generico',review['message'])
        self.assertTrue(self.invoke('create',ticket=review['ticket'],confirm=True)['verified'])
        generic,=self.library.items
        self.assertTrue({'instrument','filter'}.isdisjoint(generic))
        self.assertFalse(generic['targets'][0]['resumable'])
        self.assertNotIn('store',generic['targets'][0])
        report=self.invoke('audit')
        self.assertIn('solo A',report['pairs'][0])
        self.assertEqual(report['modes'],{'generic':1})
        self.fields.update(name=name+'B',advanced=True,instrument='vespera-abc123')
        review=self.invoke('review')
        self.assertEqual(self.library.writes,1)
        self.assertTrue(self.invoke('create',ticket=review['ticket'],confirm=True)['verified'])
        linked=self.library.items[1]
        self.assertNotEqual(generic['id'],linked['id'])
        self.assertNotEqual(generic['version'],linked['version'])
        self.assertEqual(linked['instrument'],'vespera-abc123')
        self.assertEqual(linked['filter'],'NONE')
        self.assertEqual(generic['targets'][0],dict(linked['targets'][0],plan=generic['id']))
        report=self.invoke('audit')
        self.assertEqual(report['modes'],{'linked':1,'generic':1})
        self.assertIn('stesso sito',report['pairs'][0])
        linked['targets'][0]['resumable']=True
        self.assertIn('contenuto diverso',self.invoke('audit')['pairs'][0])
        self.assertEqual((self.library.writes,self.library.manual_writes),(2,0))

    def test_generic_blocks_stale_device_and_mode_changes(self):
        self.login()
        for data in (dict(instrument='vespera-123abc'),dict(binding='old'),
                     dict(resumable=True),dict(advanced='false')):
            with self.assertRaises(ValueError):
                self.invoke('review',**data)
        self.review()
        with self.assertRaises(ValueError):
            self.invoke('create',advanced=True,instrument='vespera-123abc')
        self.assertFalse(self.library.writes)

    def test_recover_only_with_read(self):
        self.login()
        self.review()
        self.library.mode = 'lost'
        self.assertTrue(self.invoke('create')['verified'])
        self.assertEqual(self.library.visits[-1],('GET','/profiles/42/plans/'))
        self.assertEqual(self.library.writes,1)
        self.review()
        with self.assertRaises(ValueError):
            self.invoke('create')
        self.assertEqual(self.library.writes,1)

    def test_missing_receipt_and_different_response(self):
        self.login()
        for mode, ok in [('no-ack',False),('wrong-version',False),('uppercase',True)]:
            self.fields['name'] = 'Test '+mode
            self.library.mode = mode
            self.review()
            self.assertEqual(self.invoke('create')['verified'],ok)
            self.assertEqual(self.invoke('verify')['verified'],ok)
        self.assertEqual(self.library.writes,3)

    def test_new_login_does_not_duplicate_a_saved_night(self):
        self.login()
        self.review()
        self.invoke('create')
        self.login()
        self.review()
        with self.assertRaisesRegex(ValueError,'già presente'):
            self.invoke('create')
        self.assertEqual(self.library.writes,1)

    def test_no_write_when_selection_or_account_changes(self):
        self.login()
        for changed in (dict(confirm=False),dict(ticket='other'),dict(name='changed'),
                        dict(connection='other'),dict(observatory='other')):
            self.review()
            with self.assertRaises(ValueError):
                self.invoke('create',**changed)
        self.review()
        self.result.snapshots['longest_duration']['gain'] = 15
        with self.assertRaises(ValueError):
            self.invoke('create')
        self.review()
        self.library.obs['name'] = 'Nuovo sito'
        with self.assertRaises(ValueError):
            self.invoke('create')
        self.assertEqual(self.library.writes,0)

    def test_expiry_and_stale_setup(self):
        self.login()
        self.review()
        with patch.object(orion.time,'monotonic',return_value=self.server.orion.until-1):
            with self.assertRaises(ValueError):
                self.invoke('create')
        self.review()
        with patch.object(session,'read_store',side_effect=[dict(revision=0),dict(revision=1)]):
            with self.assertRaises(ValueError):
                self.invoke('create')
        self.server.orion._expire(self.fields['connection'])
        self.assertIsNone(self.server.orion.profile)
        with self.assertRaises(ValueError):
            self.invoke('review')
        self.assertEqual(self.library.writes,0)

    def test_local_selection_and_provenance(self):
        self.assertEqual(self.invoke('selection')['allowed'],[1])
        self.result.vaonis_refs['longest_duration'][1]=None
        self.assertFalse(self.invoke('selection')['allowed'])
        self.assertEqual(self.library.visits,[])
        self.login()
        with self.assertRaisesRegex(ValueError,'#1'):
            self.invoke('review',refs={'1':dict(id='M42')},targets=[{}])
        self.result.snapshots['longest_duration']['scope']=plan_export.MINI
        with self.assertRaises(ValueError):
            self.invoke('review')
        self.assertEqual(self.library.writes,0)

    def test_real_milan_selection(self):
        with patch('time.time',return_value=1798130640):
            result = ios_app.calculate(dict(location='milano',scope=plan_export.PASSENGER,position='main',
                mount='altaz',date='2026-12-24',twilight='civil',frame=10,overhead=120,multi='1',dedup='1'))
            self.jobs.jobs['job1'][2][0]=result
            self.fields['selected']=None
            allowed=self.invoke('selection')['allowed']
            self.assertTrue(allowed)
            self.fields['selected']=allowed
            self.login()
            review=self.invoke('review')
            self.assertIn('M5 · ',review['message'])
            self.assertIn('2026-12-25',review['message'])
            self.assertTrue(self.invoke('create',ticket=review['ticket'],confirm=True)['verified'])
            self.assertEqual(self.library.items[0]['targets'][0]['object'],'M5')

    def test_december_24_iphone_report(self):
        # Legacy V1 import without a depth profile. Keep the original numbered IDs.
        with patch('time.time', return_value=1798133400):
            result = ios_app.calculate(dict(location='milano',scope=plan_export.PASSENGER,position='main',
                mount='altaz',date='2026-12-24',twilight='civil',frame=10,overhead=120,multi='1',dedup='1'))
            self.jobs.jobs['job1'][2][0]=result
            self.fields.update(strategy='best_imaging_window',selected=None)
            self.assertEqual(len(result.snapshots[self.fields['strategy']]['blocks']),18)
            self.assertEqual(self.invoke('selection')['allowed'],[3,5,8,12,14,15,16])
            self.assertEqual(self.invoke('selection',selected=[2,5,11])['allowed'],[5])
            manual=self.invoke('selection',manual=True)
            self.assertEqual(manual['allowed'],[2,3,5,6,8,10,11,12,14,15,16])
            self.assertEqual(manual['manualCount'],4)
            self.login()
            self.fields['selected']=manual['allowed']
            with self.assertRaisesRegex(ValueError,'#2 · Mosaic: NGC1746, NGC1750'):
                self.invoke('review')
            self.fields['manual']=True
            proposal=self.invoke('review')
            self.assertEqual(proposal['newManuals'],4)
            self.assertIn('NGC 2539', proposal['message'])
            self.assertEqual(self.library.manual_writes,0)
            self.assertTrue(self.invoke('create',ticket=proposal['ticket'],confirm=True,confirmManual=True)['verified'])
            self.assertEqual(self.library.manual_writes,4)
            self.assertEqual(self.library.writes,1)
            rows=self.library.items[0]['targets']
            self.assertEqual(len(rows),11)
            # Desktop precision and the iOS ephemeris differ by milliseconds.
            # Check the displayed seconds AND exact inward rounding for this host.
            from datetime import datetime, timezone
            from mobile_app.vaonis import bounds
            self.assertEqual(rows[0]['start_date'][:19],'2026-12-24T19:38:14')
            self.assertEqual(rows[6]['end_date'][:19],'2026-12-24T23:42:11')
            for idx,row in zip(manual['allowed'],rows):
                block=result.snapshots[self.fields['strategy']]['blocks'][idx-1]
                for field,ms in zip(('start_date','end_date'),bounds(block)):
                    instant=datetime.fromtimestamp(ms/1000,timezone.utc)
                    self.assertEqual(row[field],instant.isoformat(timespec='milliseconds').replace('+00:00','Z'))
            self.assertEqual(rows[0]['manual_target'],self.library.manuals[0]['id'])
            self.assertEqual(rows[6]['manual_target'],self.library.manuals[3]['id'])
            self.assertNotIn('object',rows[0])
            self.assertNotIn('right_ascension',rows[0])
            self.assertEqual(rows[1]['object'],'M48')
            self.assertEqual(self.library.manuals[0]['ra'],75.925)
            self.assertEqual(self.library.manuals[0]['de'],23.695)
            self.assertEqual(self.library.manuals[3]['de'],-12.8333333)
            self.assertEqual(self.library.manuals[0]['object_type'],'cluster')
            self.assertEqual(self.library.manuals[0]['gain'],200)
            self.assertEqual(self.library.manuals[0]['exposure'],10000000)
            self.assertNotIn('instrument',self.library.items[0])
            self.assertEqual(self.invoke('review',name='Another')['newManuals'],0)
            self.library.manuals[0]['de']+=1
            self.assertFalse(self.invoke('verify')['verified'])

    def test_v2_december_24_advanced_depth_and_ios_anchor(self):
        # Same evening as the iPhone report, now computed with the mobile defaults.
        now = 1798133880  # 18:38 CET
        device='vespera-abc123'
        self.library.items.append(dict(profile=42, instrument=device, filter='NONE',
            observatory=self.library.obs['id'], name='My plan', night_date='2026-12-24T16:44:00Z'))
        with patch('time.time', return_value=now):
            result = ios_app.calculate(dict(location='milano',scope=plan_export.PASSENGER,position='main',
                mount='altaz',date='2026-12-24',twilight='civil',frame=10,overhead=120,multi='1',dedup='1',
                deepmin='auto',deepmax='6',passengerlead='60'))
            self.jobs.jobs['job1'][2][0]=result
            self.fields.update(strategy='best_imaging_window',selected=None,manual=True,
                               advanced=True,instrument=device,name='AstroScope 2026-12-24 V2')
            self.login()
            selection=self.invoke('selection')
            self.assertEqual(selection['allowed'],[1,2,3,4])
            self.fields['selected']=selection['allowed']
            review=self.invoke('review')
            self.assertEqual(review['newManuals'],1)
            self.assertIn('17:44:00',review['message'])
            self.assertIn('Advanced observation',review['message'])
            self.assertIn('90 min 40 s',review['message'])
            created=self.invoke('create',ticket=review['ticket'],confirm=True,confirmManual=True)
            self.assertTrue(created['verified'])
            draft=self.library.items[-1]
            self.assertEqual(draft['night_date'],'2026-12-24T16:44:00.000Z')
            self.assertEqual((draft['instrument'],draft['filter']),(device,'NONE'))
            self.assertEqual([t.get('object') for t in draft['targets']],[None,'M44','NGC4631','M104'])
            self.assertEqual(draft['targets'][1]['start_date'][:19],'2026-12-24T23:44:15')
            for block in result.snapshots['best_imaging_window']['blocks']:
                self.assertGreaterEqual(block['startUTC'],now+3600+120)
                self.assertGreaterEqual(block['endUTC']-block['startUTC'],5400)

    def manual_setup(self):
        self.login()
        self.result.vaonis_refs['longest_duration'][1]=None
        block=self.result.snapshots['longest_duration']['blocks'][0]
        block.update(kind='nebula', requestedDeg=[0.6,0.6])
        self.fields.update(manual=True,confirm=True,confirmManual=True)
        self.fields['ticket']=self.invoke('review')['ticket']

    def test_advanced_is_bound_to_the_actual_instrument_and_filter(self):
        device='vespera-abc123'
        self.library.items.append(dict(instrument=device,filter='NONE',profile=42))
        self.assertEqual(self.login()['instruments'],[device])
        self.fields.update(advanced=True,instrument=device)
        for filt,expected in [('astro','NONE'),('cls','CLS'),('dual','DUAL')]:
            self.result.snapshots['longest_duration']['filter']=filt
            self.fields.update(name='Advanced '+filt,resumable=filt=='dual')
            preview=self.invoke('review')
            self.assertIn(device,preview['message'])
            self.assertIn(device+' / '+{'astro':'No filter','cls':'CLS','dual':'Dual'}[filt],preview['message'])
            self.assertTrue(self.invoke('create',ticket=preview['ticket'],confirm=True)['verified'])
            saved=self.library.items[-1]
            self.assertEqual(saved['instrument'],device)
            self.assertEqual(saved['filter'],expected)
            self.assertIs(saved['targets'][0]['resumable'],filt=='dual')
            self.assertNotIn('store',saved['targets'][0])
            saved.pop('instrument')
            self.assertFalse(self.invoke('verify')['verified'])

    def test_advanced_missing_and_changed_device(self):
        self.login()
        for invalid in ('','vespera1ed','other','vespera-deadbeef'):
            with self.assertRaisesRegex(ValueError,'Wi-Fi'):
                self.invoke('review',advanced=True,instrument=invalid)
        with self.assertRaisesRegex(ValueError,'Advanced'):
            self.invoke('review',advanced=False,resumable=True)
        self.fields.update(advanced=True,instrument='vespera-123abc')
        self.review()
        with self.assertRaisesRegex(ValueError,'Anteprima'):
            self.invoke('create',instrument='vespera-321abc')
        self.assertEqual(self.library.writes,0)

    def test_reference_reuses_exact_filter_not_plan_or_target_data(self):
        device='vespera-123abc'
        def native(label, **extra):
            return dict(id=str(uuid4()),version=str(uuid4()),profile=42,instrument=device,
                        name=label,targets=[dict(store='private-store')],**extra)
        old=native('AstroScope 2026-12-24 V2',filter='NONE')
        self.library.items.append(old)
        examples=[('astro', 'No filter'),('astro', 'NONE'),('astro', 'none'),('astro', ''),
                  ('astro',None),('cls','CLS'),('dual','Dual'),('dual','DUAL'),('dual','Dual Band')]
        for i,(_,code) in enumerate(examples):
            self.library.items.append(native('Ref '+str(i),filter=code))
        self.library.items.append(native('Missing'))
        self.library.items.append(native('Unsafe',filter='SOLAR'))
        response=self.login()
        choices={x['name']:x for x in response['bindings']}
        self.assertNotIn(old['name'],choices)
        self.assertNotIn('private-store',json.dumps(response))
        self.assertNotIn('Unsafe',choices)
        self.assertIn('"No filter"',response['filterCodes'][device]['astro'])
        self.assertEqual(response['filterCodes'][device]['cls'],['"CLS"'])
        self.assertEqual(response['filterCodes'][device]['dual'],['"DUAL"','"Dual Band"','"Dual"'])
        self.assertEqual(response['filterCodes'][device]['other'],['"SOLAR"'])
        self.assertTrue(choices['Ref 1']['sameAsV2'])
        self.assertNotIn('Ref 0',choices)
        self.fields.update(advanced=True,instrument=device)
        for i,(mode,code) in enumerate(examples+[('astro',None)]):
            key='Ref '+str(i) if i<len(examples) else 'Missing'
            if code not in (None,'NONE','CLS','DUAL'):
                self.assertNotIn(key,choices)
                continue
            self.result.snapshots['longest_duration']['filter']=mode
            self.fields.update(name='New '+str(i),binding=choices[key]['key'])
            self.review()
            self.assertTrue(self.invoke('create')['verified'])
            draft=self.library.items[-1]
            self.assertEqual(draft['instrument'],device)
            self.assertEqual('filter' in draft,key!='Missing')
            self.assertEqual(draft.get('filter'),code)
            self.assertNotEqual(draft['id'],self.library.items[i+1]['id'])
            self.assertEqual(draft['targets'][0]['object'],'M42')
        draft['filter']=None
        self.assertFalse(self.invoke('verify')['verified'])

    def test_reference_bound_to_device_filter_session_and_revision(self):
        device='vespera-123abc'
        original=dict(id=str(uuid4()),version=str(uuid4()),profile=42,instrument=device,
                      name='My plan',filter='NONE')
        self.library.items.append(original)
        choice=self.login()['bindings'][0]
        self.fields.update(advanced=True,instrument=device,binding=choice['key'])
        for invalid in [dict(instrument='vespera-654xyz'),dict(advanced=False),dict(binding='bogus')]:
            with self.assertRaises(ValueError):
                self.invoke('review',**invalid)
        self.result.snapshots['longest_duration']['filter']='dual'
        with self.assertRaises(ValueError):
            self.invoke('review')
        self.result.snapshots['longest_duration']['filter']='astro'
        self.review()
        with self.assertRaises(ValueError):
            self.invoke('create',binding=None)
        for change in (dict(version=str(uuid4())),dict(filter='No filter'),dict(instrument='vespera-654xyz')):
            self.review()
            self.library.items[0]=dict(original,**change)
            with self.assertRaisesRegex(ValueError,'riferimento cambiato'):
                self.invoke('create')
            self.library.items[0]=original
        self.assertEqual(self.library.writes,0)

    def broken_plan(self, label='No filter'):
        self.login()
        self.fields.update(advanced=True,instrument='vespera-123abc',name='AstroScope 2027-01-10 V2.1')
        self.review()
        self.invoke('create')
        self.library.items[0]['filter']=label
        return self.library.items[0]

    def test_audit_is_fresh_and_read_only(self):
        broken=self.broken_plan()
        del self.jobs.jobs['job1']
        native=dict(deepcopy(broken),id=str(uuid4()),name='My plan',filter='NONE')
        native['targets'][0]['plan']=native['id']
        self.library.items.append(native)
        self.library.visits.clear()
        report=self.invoke('audit')
        self.assertEqual(report['count'],2)
        self.assertTrue(report['rows'][0]['ticket'])
        self.assertFalse(report['rows'][1]['issues'])
        self.assertNotIn(broken['id'],json.dumps(report))
        self.assertNotIn('mock-orion-secret',json.dumps(report))
        self.library.items.clear()
        self.assertEqual(self.invoke('audit')['count'],0)
        self.assertTrue(all(verb=='GET' for verb,_ in self.library.visits))
        self.assertFalse(list(Path(self.tmp.name).iterdir()))

    def test_device_comparison_uses_id_and_version_not_name_or_position(self):
        a = self.broken_plan('NONE')
        b = dict(deepcopy(a), id=str(uuid4()), version=str(uuid4()))
        b['targets'][0]['plan'] = b['id']
        self.library.items.append(b)
        self.library.visits.clear()
        first = self.invoke('audit')
        self.assertEqual(first['comparison']['state'],'first')
        self.assertEqual(len({r['tag'] for r in first['rows']}),2)
        self.library.items.reverse()
        same = self.invoke('audit')
        self.assertEqual(same['comparison']['state'],'same')
        self.assertEqual(first['comparison']['code'],same['comparison']['code'])
        b['version'] = str(uuid4())
        changed = self.invoke('audit')['comparison']
        self.assertEqual(changed['state'],'changed')
        self.assertIn('versione diversa',changed['changes'][0])
        self.assertNotEqual(first['comparison']['code'],changed['code'])
        a['id'] = str(uuid4())
        a['targets'][0]['plan'] = a['id']
        replaced = self.invoke('audit')['comparison']
        self.assertEqual(len(replaced['changes']),2)
        self.assertIn('non più restituito',str(replaced))
        self.assertIn('presente ora',str(replaced))
        self.assertTrue(all(verb=='GET' for verb,_ in self.library.visits))
        self.assertNotIn(a['id'],json.dumps(replaced))
        self.assertNotIn(b['version'],json.dumps(changed))

    def test_failure_does_not_replace_baseline_or_look_like_empty_cloud(self):
        p = self.broken_plan('NONE')
        self.invoke('audit')
        with patch.object(self.server.orion.profile,'plans',side_effect=orion.OrionError('offline')):
            with self.assertRaises(orion.OrionError):
                self.invoke('audit')
        self.library.items.clear()
        removed = self.invoke('audit')['comparison']
        self.assertEqual(removed['state'],'changed')
        self.assertIn('non più restituito',removed['changes'][0])
        self.library.items.extend([p,p])
        self.assertEqual(self.invoke('audit')['comparison']['state'],'ambiguous')
        self.login()
        self.library.items.pop()
        self.assertEqual(self.invoke('audit')['comparison']['state'],'first')

    def test_library_copy_is_explicit_local_and_bound_to_last_read(self):
        p = self.broken_plan('NONE')
        first = self.invoke('audit')
        second = self.invoke('audit')
        with self.assertRaises(ValueError):
            self.invoke('backup',snapshot=first['snapshot'],confirm=True)
        with self.assertRaises(ValueError):
            self.invoke('backup',snapshot=second['snapshot'],confirm=False)
        self.assertFalse(list(Path(self.tmp.name).iterdir()))
        self.library.visits.clear()
        self.library.items.clear()
        self.invoke('backup',snapshot=second['snapshot'],confirm=True)
        path, = (Path(self.tmp.name)/'Exports'/'OrionBackups').glob('library-*.json')
        self.assertEqual(json.loads(path.read_text()),dict(checked=second['checked'],plans=[p]))
        self.assertNotIn('mock-orion-secret',path.read_text())
        self.assertEqual(self.library.visits,[])
        self.invoke('disconnect')
        self.assertIsNone(self.server.orion.audit_plans)

    def test_repair_only_generated_legacy_labels(self):
        item=self.broken_plan()
        item.update(name='AstroScope 2026-12-24 V2.2')
        report=self.invoke('audit')
        self.assertEqual(report['astroCount'],1)
        self.assertEqual(report['rows'][0]['replacement'],'NONE')
        self.assertTrue(report['rows'][0]['ticket'])
        for code in ('NONE','DUAL','CLS','IR','SOLAR',None,'','unknown'):
            item['filter']=code
            self.assertIsNone(self.invoke('audit')['rows'][0]['ticket'])
        item.update(name='My plan',filter='No filter')
        self.assertIsNone(self.invoke('audit')['rows'][0]['ticket'])
        item.update(name='AstroScope 2027-01-10 V2.1')
        self.library.items.append(dict(item,id=str(uuid4()),name='Native'))
        self.assertFalse(any(row['ticket'] for row in self.invoke('audit')['rows']))
        self.library.items.pop()
        item['targets'][0]['manual_target']=str(uuid4())
        self.assertIsNone(self.invoke('audit')['rows'][0]['ticket'])
        self.assertEqual(self.library.patches,[])

    def test_repair_requires_consent_fresh_read_and_backup(self):
        item=self.broken_plan()
        ticket=self.invoke('audit')['rows'][0]['ticket']
        with self.assertRaises(ValueError):
            self.invoke('repair',ticket=ticket,confirm=False)
        ticket=self.invoke('audit')['rows'][0]['ticket']
        item['name']+=' test'
        with self.assertRaises(ValueError):
            self.invoke('repair',ticket=ticket,confirm=True)
        ticket=self.invoke('audit')['rows'][0]['ticket']
        with patch('mobile_app.orion_library.backup',side_effect=OSError('local')):
            with self.assertRaises(OSError):
                self.invoke('repair',ticket=ticket,confirm=True)
        self.assertEqual(self.library.patches,[])

    def test_repair_lost_ack_and_backup(self):
        item=self.broken_plan('Dual')
        before=deepcopy(item)
        ticket=self.invoke('audit')['rows'][0]['ticket']
        self.library.mode='lost'
        self.assertTrue(self.invoke('repair',ticket=ticket,confirm=True)['verified'])
        with self.assertRaises(ValueError):
            self.invoke('repair',ticket=ticket,confirm=True)
        self.assertEqual(len(self.library.patches),1)
        self.assertEqual(item['filter'],'DUAL')
        self.assertNotEqual(item['version'],before['version'])
        self.assertEqual(dict(item,filter='Dual',version=before['version']),before)
        file,=(Path(self.tmp.name)/'Exports'/'OrionBackups').glob('*.json')
        self.assertEqual(json.loads(file.read_text()),before)
        self.assertFalse(self.invoke('audit')['rows'][0]['issues'])

    def test_repair_does_not_claim_success_for_different_targets(self):
        self.broken_plan()
        ticket=self.invoke('audit')['rows'][0]['ticket']
        self.library.mode='wrong-body'
        self.assertFalse(self.invoke('repair',ticket=ticket,confirm=True)['verified'])
        self.assertEqual(len(self.library.patches),1)

    def test_manual_requires_separate_consent(self):
        self.manual_setup()
        with self.assertRaisesRegex(ValueError,'Conferma'):
            self.invoke('create',confirmManual=False)
        self.assertEqual((self.library.manual_writes,self.library.writes),(0,0))

    def test_manual_lost_ack_and_reuse(self):
        self.manual_setup()
        self.library.mode='lost-manual'
        self.assertTrue(self.invoke('create')['verified'])
        self.fields['name']='Altra bozza'
        review=self.invoke('review')
        self.assertEqual(review['newManuals'],0)
        self.assertTrue(self.invoke('create',ticket=review['ticket'],confirmManual=False)['verified'])
        self.assertEqual((self.library.manual_writes,self.library.writes),(1,2))
        self.fields['name']='Terza bozza'
        review=self.invoke('review')
        self.library.manuals[0]['ra']+=0.1
        with self.assertRaisesRegex(ValueError,'cambiato'):
            self.invoke('create',ticket=review['ticket'])
        self.assertEqual((self.library.manual_writes,self.library.writes),(1,2))

    def test_unconfirmed_manual_never_writes_plan_or_reposts(self):
        self.manual_setup()
        self.library.mode='no-manual'
        with self.assertRaisesRegex(ValueError,'Bozza non inviata'):
            self.invoke('create')
        self.fields['ticket']=self.invoke('review')['ticket']
        with self.assertRaisesRegex(ValueError,'incerto'):
            self.invoke('create')
        self.assertEqual((self.library.manual_writes,self.library.writes),(1,0))

    def test_mixed_group_or_oversized_manual_is_not_one_field(self):
        self.manual_setup()
        self.result.member_kinds={'longest_duration':{1:['galaxy','nebula']}}
        block=self.result.snapshots['longest_duration']['blocks'][0]
        block.update(members=['A','B'],kind='Mosaic')
        self.assertFalse(self.invoke('selection')['allowed'])
        self.result.member_kinds['longest_duration'][1]=['galaxy','galaxy']
        block['requestedDeg']=[2.4,1.8]
        self.assertFalse(self.invoke('selection')['allowed'])
        block['requestedDeg']=[1.0,1.0]
        self.assertEqual(self.invoke('selection')['allowed'],[1])


class Transport(TestCase):
    def test_https_fixed_host_no_redirect_or_credential_leak(self):
        for code in (301,307,400,401,403,429,500,200):
            with patch.object(orion,'HTTPSConnection') as conn:
                response=conn.return_value.getresponse.return_value.__enter__.return_value
                response.status=code
                response.read.return_value=b'not JSON: PRIVATE'
                with self.assertRaises(orion.OrionError) as error:
                    orion._http('POST','/auth/login/',data={'password':'PRIVATE'})
                self.assertNotIn('PRIVATE',str(error.exception))
                self.assertEqual(conn.call_args.args,('vaonis-back-prod-eu.herokuapp.com',))
                self.assertTrue(conn.call_args.kwargs['context'].check_hostname)
                self.assertEqual(conn.call_args.kwargs['context'].verify_mode,orion.ssl.CERT_REQUIRED)
                self.assertEqual(conn.return_value.request.call_count,1)

    def test_only_field_names_in_validation_errors(self):
        result = orion._invalid_fields(b'{"targets":[{"object":["PRIVATE"]}],"private-key":"PRIVATE"}')
        self.assertEqual(result,' Campi: object, targets.')
        self.assertEqual(orion._invalid_fields(b'HTML PRIVATE'),'')

    def test_local_endpoint_requires_own_origin_and_header(self):
        with ios_app.make_server() as server, patch.object(server.transfers.orion,'handle',return_value={}) as api:
            thread=Thread(target=server.serve_forever,args=(.01,),daemon=True)
            thread.start()
            try:
                origin='http://127.0.0.1:'+str(server.server_port)
                def post(source, header):
                    with closing(HTTPConnection(*server.server_address,timeout=3)) as http:
                        http.request('POST',server.base+'night-files',b'{"action":"orion-login"}',
                            {'Content-Type':'application/json','Origin':source,'X-AstroScope-Profile':header})
                        with http.getresponse() as res:
                            return res.status
                self.assertEqual(post('https://unrelated.invalid','Singularity'),403)
                self.assertEqual(post(origin,''),403)
                api.assert_not_called()
                self.assertEqual(post(origin,'Singularity'),200)
            finally:
                server.shutdown()
                thread.join()
