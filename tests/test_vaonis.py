"""Passenger field regressions. Offline: HTTP is always mocked."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from analysis.plan_export import PASSENGER
from mobile_app import night_files, vaonis
from tests.test_night_files import example, START

SAMPLE = Path(__file__).resolve().parents[1] / 'documentation/night-plans/vaonis-m45-attesa.json'


class Passenger(TestCase):
    def setUp(self):
        self.payload = json.loads(SAMPLE.read_text(encoding='utf-8'))
        self.data = self.payload['result']
        self.op = self.data['otherCurrentOperations'][0]
        self.plan = example(scope=PASSENGER)
        self.refs = {1: {'id': 'M42', 'type': 'ODE'}}

    def check_device(self):
        with patch.object(night_files, 'HTTPConnection') as http:
            response = http.return_value.getresponse.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = json.dumps(self.payload).encode()
            result = night_files.Transfers().handle(
                dict(action='passenger-status',host='10.0.0.1'), None, None)
            http.return_value.request.assert_called_once_with('GET', '/v1/app/status')
            self.assertNotIn('token', result)
            return result['message']

    def test_wireless_name_only(self):
        self.assertEqual(vaonis.wifi_name('vespera-012345abc123', 'vespera1ed'), 'vespera-abc123')
        self.assertEqual(vaonis.wifi_name('vespera-ab12', 'vespera1ed'), 'vespera-ab12')
        self.assertEqual(vaonis.wifi_name('other-one-two', 'vespera1ed'), 'other-one-two')
        self.assertEqual(vaonis.wifi_name('stellina-123456789', 'stellina'), 'stellina-123456789')
        self.assertEqual(vaonis.passenger_wifi('vespera-123456abcdef'),'vespera-abcdef')
        self.assertEqual(vaonis.passenger_wifi('vespera-abc123'),'vespera-abc123')
        for invalid in ('abc',None,'vespera','stellina-abc123','vespera-1-2'):
            self.assertIsNone(vaonis.passenger_wifi(invalid))

    def test_waiting_without_master(self):
        self.data['otherCurrentOperations'] = json.dumps([self.op])
        message = self.check_device()
        for value in ('PROGRAMMATO','M45','mosaico','11:22:05.581 UTC','tentativi: 0'):
            self.assertIn(value, message)
        for value in ('Start plan','demo-plan','demo-mosaic','demo-version','4562'):
            self.assertNotIn(value, message)

    def test_archive_is_not_a_plan(self):
        self.data['otherCurrentOperations'] = []
        message = self.check_device()
        self.assertNotIn('M45',message)
        self.assertIn('Nessun piano corrente',message)

    def test_user_stop(self):
        self.op.update(state='FINISHED',stopped=True,error={'name':vaonis.INTERRUPTED})
        self.data.update(otherCurrentOperations=[],previousOperations=json.dumps({'plan':self.op}))
        message = self.check_device()
        self.assertIn('interrotto dall’utente',message)
        self.assertIn('M45',message)
        self.assertNotIn('PROGRAMMATO',message)

    def test_unreliable_status(self):
        for value in (None, '{}', [1], [self.op,self.op], [dict(self.op,stopped=True)]):
            self.data['otherCurrentOperations'] = value
            message = self.check_device()
            self.assertNotIn('PROGRAMMATO',message)
            self.assertNotIn('Nessun piano corrente',message)
        self.data['model']='vespera2'
        with self.assertRaises(ValueError):
            self.check_device()

    def test_ambiguous_store(self):
        self.data['captureStore']['storedCaptures'] *= 2
        self.assertNotIn('M45',self.check_device())

    def test_one_hour_both_clocks(self):
        now = START*1000 - 3600000
        for offset in (1, 20000, -31000, None):
            self.data['timestamp'] = None if offset is None else now+offset
            with self.assertRaises(ValueError):
                vaonis.check_test_window(self.data,self.plan,now)
        self.data['timestamp']=now
        vaonis.check_test_window(self.data,self.plan,now)
        with self.assertRaises(ValueError):
            vaonis.check_test_window(self.data,self.plan,now+1)

    def test_candidate(self):
        block = self.plan['blocks'][0]
        row = vaonis.candidate(block,self.refs[1],self.plan)
        self.assertEqual(row['startTime'],START*1000)
        self.assertEqual(row['params']['exposureMicroSec'],10000000)
        self.assertEqual(row['params']['gain'],200)
        self.assertEqual(row['params']['ra'],83.725)
        self.assertNotIn('storeId', row)
        self.plan['gain']=None
        self.assertNotIn('gain',vaonis.candidate(block,self.refs[1],self.plan)['params'])
        for changes in (dict(crop=True),dict(panels=2),dict(endUTC=START+299)):
            with self.assertRaises(ValueError):
                vaonis.candidate(dict(block,**changes),self.refs[1],self.plan)
        self.assertNotIn('objectId', vaonis.preview(self.plan,{}))

    def test_offline_roundtrip(self):
        # Synthetic transport only; never use an account or a real telescope ID.
        self.plan['blocks'][0]['startUTC'] += 0.0002
        self.plan['blocks'][0]['endUTC'] += 0.0008
        self.data['timestamp'] = now = START*1000 - 7200000
        vaonis.check_test_window(self.data,self.plan,now)
        rows = [vaonis.candidate(b,self.refs[b['id']],self.plan) for b in self.plan['blocks']]
        self.assertEqual(rows[0]['startTime'],START*1000+1)
        self.assertEqual(rows[0]['endTime'],(START+1800)*1000)
        wire = json.dumps(dict(planId='demo',planVersion='v1',planName='Test',targets=rows,
                               latitude=0,longitude=0,observatoryId='demo',observatoryName='Demo',
                               userId=0,deviceId='demo',appVersion='demo'),allow_nan=False)
        request = json.loads(wire)
        for row in request['targets']:
            params = row.pop('params')
            row.update(target=dict(type=params['targetType'],objectId=params['objectId']), attempts=[])
        op = dict(request,type='PLAN',state=vaonis.WAIT,stopped=False,startTime=now)
        self.data['otherCurrentOperations']=[op]
        self.assertIn('ID catalogo e orari coincidono',vaonis.summarize(self.data,self.plan,self.refs)['message'])
        op['targets'][0]['endTime'] += 1
        self.assertIn('orari diversi',vaonis.summarize(self.data,self.plan,self.refs)['message'])
