"""Offline release checks. No traffic outside the process."""
from contextlib import nullcontext
from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from unittest import TestCase
from unittest.mock import patch, Mock
from uuid import uuid4

from analysis import plan_export as export
from config import session
from mobile_app import dwarf_transfer as mini, ios_app, night_files as files
from mobile_app.dwarf_wire import pack, fields, one, local_address, Link, check

NOW = 1799620000
START = 1799621400


def example(duration=1800, scope=export.MINI):
    from astronomy.time_utils import timezone_for
    zone = timezone_for('Europe/Rome')
    row = dict(id=1, name='M42', startUTC=START, endUTC=START+duration,
               raDeg=83.725, decDeg=-5.5, members=[], crop=False, panels=1,
               fieldDeg=[2.1, 1.2], sunMaxEndpointDeg=-55,
               windowUTC=[START, START+3600],
               local=[datetime.fromtimestamp(t, zone).isoformat() for t in (START, START+duration)])
    return dict(schema=export.SCHEMA, scope=scope, mount='altaz', strategy='longest_duration',
                revision=0, evening='2027-01-10', timezone='Europe/Rome', site='milano',
                balcony='main', position='main', frame=10, gain=60 if scope == export.MINI else 20,
                filter='astro', gainUnit='dial', nightUTC=[START-2000, START+4000],
                overhead=120, blocks=[row])


class Device:
    """Emulate T1 v3.2 responses, including an explicit hardware version zero."""
    def __init__(self):
        self.writes = 0
        self.client = uuid4().hex
        self.deadline = float('inf')
        self.mac = uuid4().hex[:12].upper()
        self.raw = pack((1,'ref'),(3,4),(4,self.mac),(5,1),(6,2),(15,1),(18,1),(19,0))
        self.lose_reply = False
        self.role = 0

    def send(self, raw):
        request = fields(raw)
        cmd = one(request, 5)
        payload = fields(one(request, 7, b''))
        if cmd == 16405:
            response = pack((8,pack((1,pack((1,self.role))))))
        elif cmd == 16102:
            response = pack((1,self.raw))
        elif cmd == 16103:
            assert one(payload, 1, b'') == one(fields(self.raw), 1, b'')
            response = pack((1,self.raw))
        elif cmd == 16100:
            self.writes += 1
            self.raw = one(payload, 1, b'') + pack((4,self.mac),(18,1))
            response = pack((1,self.raw))
        else:
            raise AssertionError(f'Unexpected command {cmd}')
        self.response = fields(pack((1,3),(2,2),(3,4),(4,one(request,4)),(5,cmd),
                                    (6,1),(7,response),(8,self.client)))

    def receive(self):
        if self.lose_reply and self.writes:
            raise TimeoutError()
        return self.response


class NightFiles(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        store = patch.object(session,'STORE',self.root/'observatory.json')
        store.start()
        self.addCleanup(store.stop)
        self.server = files.Transfers()
        self.jobs = ios_app._PlanRequests()
        self.result = ios_app.NightResult()
        self.result.site = (45,9,'Milano')
        self.plan = example()
        self.result.snapshots = {'longest_duration':self.plan}
        ready = threading.Event()
        ready.set()
        self.jobs.jobs['first'] = ({},ready,[self.result])

    def invoke(self, action, **data):
        return self.server.handle(dict(action=action, job='first', strategy='longest_duration',
                                       host='192.168.1.2', **data), self.jobs, ios_app._decode)

    def test_roundtrip(self):
        text = self.invoke('preview')['text']
        self.assertIn('05:34:54  -05:30:00',text)
        self.assertIn('2027-01-11T00:20',text)
        self.invoke('save')
        name, = self.invoke('files')['files']
        self.server = files.Transfers()
        restored = self.invoke('open', file=name)
        self.assertEqual(restored['text'],text)
        self.assertEqual(restored['restore'],[1])
        self.plan['gain'] = 70
        self.assertNotIn('restore', self.invoke('open', file=name))
        self.assertFalse(session.STORE.exists())
        path = self.root/'Exports'/name
        self.assertNotIn('latitude',path.read_text())
        d = json.loads(path.read_text())
        d['blocks'][0]['startUTC'] += 1
        path.write_text(json.dumps(d))
        with self.assertRaises(ValueError):
            self.invoke('open', file=name)
        with self.assertRaises(ValueError):
            self.invoke('open', file='../config.json')

    def test_profile_rules(self):
        for scope, limit in [(export.MINI,600),(export.PASSENGER,300)]:
            self.assertTrue(export.review(example(limit-1,scope))[0]['issues'])
            self.assertFalse(export.review(example(limit,scope))[0]['issues'])
        self.plan.update(frame=7,gain=65)
        self.assertEqual(len(export.review(self.plan)[0]['issues']),2)
        p = example(scope=export.PASSENGER)
        p['blocks'][0].update(fieldDeg=[4.16,4.16],sunMaxEndpointDeg=-7)
        self.assertEqual(len(export.review(p)[0]['issues']),2)
        self.assertEqual(export.sexagesimal(-0.02),'-00:01:12')
        self.assertEqual(export.sexagesimal(359.99999,True),'00:00:00')

    def test_identity_and_clock(self):
        with self.assertRaises(ValueError):
            self.invoke('preview',selected=[])
        self.plan['revision'] = 1
        with self.assertRaises(ValueError):
            self.invoke('save')
        item = mini.native(example(),self.result.site,'test',0,NOW)
        self.assertEqual(item['scheduleTime'],1799535600)
        self.assertEqual(item['tasks'][0][1]['shutterIndex'],150)
        for t in (START,START-43201):
            with self.assertRaises(ValueError):
                mini.available(item,[],t)
        with self.assertRaises(ValueError):
            mini.available(item,[dict(id='other',state=1,start=START,end=START+20)],NOW)

    def test_confirm_once(self):
        device = Device()
        with patch('mobile_app.dwarf_wire.connect',return_value=nullcontext(device)), patch('time.time',return_value=NOW):
            token = self.invoke('inspect')['token']
            self.assertEqual(device.writes,0)
            self.assertIn('VERIFICATO SUL MINI', self.invoke('sync',token=token,confirm=True)['message'])
            self.assertEqual(one(fields(device.raw), 19, -1), 0)
            self.assertEqual(one(fields(device.raw), 17), START)
            self.assertIn('Conferma scaduta', self.invoke('sync',token=token,confirm=True)['message'])
            self.assertEqual(device.writes,1)

    def test_after_midnight_keeps_evening_anchor(self):
        device = Device()
        block = self.plan['blocks'][0]
        zone = files.timezone_for(self.plan['timezone'])
        start, end = START + 1200, START + 3000
        block.update(startUTC=start, endUTC=end,
                     local=[datetime.fromtimestamp(t, zone).isoformat() for t in (start, end)])
        with patch('mobile_app.dwarf_wire.connect', return_value=nullcontext(device)), patch('time.time', return_value=NOW):
            token = self.invoke('inspect')['token']
            self.assertIn('VERIFICATO SUL MINI', self.invoke('sync', token=token, confirm=True)['message'])
        saved = fields(device.raw)
        self.assertEqual((one(saved, 5), one(saved, 6)), (start, end))
        anchor = one(saved, 17)
        self.assertTrue(self.plan['nightUTC'][0] <= anchor < start)
        self.assertEqual(datetime.fromtimestamp(anchor, zone).date().isoformat(), self.plan['evening'])

    def test_lost_reply_and_relaunch(self):
        device = Device()
        device.lose_reply = True
        with patch('mobile_app.dwarf_wire.connect',return_value=nullcontext(device)), patch('time.time',return_value=NOW):
            token = self.invoke('inspect')['token']
            self.assertIn('ESITO INCERTO',self.invoke('sync',token=token,confirm=True)['message'])
            device.lose_reply = False
            self.server = files.Transfers()
            self.assertNotIn('token',self.invoke('inspect'))
            self.assertIn('VERIFICATO SUL MINI',self.invoke('recover')['message'])
            self.assertEqual(device.writes,1)

    def test_passenger_status_only(self):
        self.result.snapshots['longest_duration'] = example(scope=export.PASSENGER)
        with patch('mobile_app.night_files.HTTPConnection') as http:
            response = http.return_value.getresponse.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'{"success":true,"result":{"model":"vespera1ed"}}'
            self.assertIn('Read only', self.invoke('inspect')['message'])
            with self.assertRaises(ValueError):
                self.invoke('sync',confirm=True)
            http.return_value.request.assert_called_once_with('GET','/v1/app/status')

    def test_changed_device_or_role_never_writes(self):
        device = Device()
        with patch('mobile_app.dwarf_wire.connect', return_value=nullcontext(device)), patch('time.time', return_value=NOW):
            token = self.invoke('inspect')['token']
            device.raw = device.raw.replace(device.mac.encode(), uuid4().hex[:12].upper().encode())
            self.assertIn('Mini diverso', self.invoke('sync', token=token, confirm=True)['message'])
            self.assertEqual(device.writes, 0)
            device.role = 1
            self.assertNotIn('token',self.invoke('inspect'))

    def test_rounding_and_dst(self):
        p = example(600)
        for key in ('startUTC','endUTC'):
            p['blocks'][0][key] += .2
        with self.assertRaises(ValueError):
            mini.native(p, self.result.site, 'test', 0, NOW)
        from astronomy.time_utils import timezone_for
        zone = timezone_for('Europe/Rome')
        for stamp in ('2027-03-28T00:45:00+00:00','2027-10-31T00:45:00+00:00'):
            a = datetime.fromisoformat(stamp).timestamp()
            p['nightUTC'] = [a-120,a+2000]
            p['blocks'][0].update(startUTC=a,endUTC=a+1800,windowUTC=[a,a+1800],
                                  local=[datetime.fromtimestamp(t,zone).isoformat() for t in (a,a+1800)])
            files.validate(p)
            self.assertEqual(export.review(p)[0]['seconds'],1800)
            self.assertIn('+01:00',export.sheet(p))
            self.assertIn('+02:00',export.sheet(p))

    def test_binary_websocket_envelope(self):
        # A notification and a fragmented read are independent of the request.
        wire = pack((1,3),(2,2),(3,4),(4,13),(5,16102),(6,1),(7,pack((2,0))))
        sock = Mock()
        incoming = bytearray(b'\x82\x00' + bytes([130,len(wire)]) + wire)
        sock.recv.side_effect = lambda size: bytes([incoming.pop(0)])
        link = Link(sock)
        self.assertEqual(link.request(16102), {2:[0]})
        sent = sock.sendall.call_args.args[0]
        self.assertEqual(sent[0],130)
        self.assertTrue(sent[1] & 128)
        decoded = fields(bytes(x ^ sent[2+i%4] for i,x in enumerate(sent[6:])))
        self.assertEqual(one(decoded,3),4)
        self.assertEqual(one(decoded,4),13)
        self.assertEqual(one(decoded,5),16102)
        self.assertEqual(one(decoded,8,b''),link.client.encode())

    def test_wire(self):
        self.assertEqual(pack((1,'A'),(2,150)),b'\x0a\x01A\x10\x96\x01')
        for raw in (b'\x80',b'\x0a\x05A',b'\x00'):
            with self.assertRaises(ValueError):
                fields(raw)
        with self.assertRaisesRegex(ValueError,'-16302'):
            check(fields(pack((3,2**64-16302))),3)
        for address in ('localhost','127.0.0.1','8.8.8.8','192.168.1.1:8082'):
            with self.assertRaises(ValueError):
                local_address(address)
        sock = Mock()
        stream = bytearray(b'\x89\x01p\x02\x01\x08\x80\x01\x04')
        sock.recv.side_effect = lambda size: bytes([stream.pop(0)])
        self.assertEqual(Link(sock).receive(),{1:[4]})
        self.assertEqual(sock.sendall.call_args.args[0][0],138)

    def test_real_planner(self):
        for scope, count, short in [(export.MINI,3,0),(export.PASSENGER,10,3)]:
            result = ios_app.calculate(dict(location='milano',scope=scope,position='main',
                mount='altaz',date='2026-12-17',twilight='civil',frame=10,overhead=120,multi='1',dedup='1'))
            plan = result.snapshots['longest_duration']
            files.validate(plan)
            rows = export.review(plan)
            self.assertEqual(len(rows),count)
            self.assertEqual(sum(any('Under' in x for x in r['issues']) for r in rows),short)
            self.assertNotIn('snapshots',json.dumps(result))
