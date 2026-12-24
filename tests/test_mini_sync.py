"""Offline Mini planning and transfer regressions. All state lives in a temporary directory."""
from contextlib import contextmanager, redirect_stdout
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from config import session
from mobile_app import dwarf_wire as wire, ios_app as ios, night_files as files
from mobile_app.dwarf_wire import fields, one, pack
from models import SchedulingStrategy

MILAN = dict(scope='dwarf_mini', mount='altaz', location='milano', position='main',
             date='2026-12-24', twilight='civil', frame='10', overhead='120',
             multi='1', dedup='1', threshold='1')
BEST = 'best_imaging_window'


def instant(clock):
    return int(datetime.fromisoformat('2026-12-24T' + clock + '+01:00').timestamp())


class FakeMini:
    """Respond at the binary message boundary, including the Mini's T3 replies."""
    def __init__(self):
        self.mac = uuid4().hex[:12].upper()
        self.calls = []
        self.plans = {}
        self.mode = 'normal'
        self.reference = uuid4().hex.encode()
        self.reserve()

    def reserve(self, end='19:51', count=1):
        start = instant('17:21')
        pointing = dict(ra=5 + 3/60 + 50/3600, dec=23 + 46/60 + 12/3600)
        task = pack((1, self.reference), (2, json.dumps(pointing)))
        self.plans[self.reference] = pack(
            (1, self.reference), (2, 'Reference field'), (3, 4), (4, self.mac),
            (5, start), (6, instant(end)), (10, 1), *[(13, task)] * count,
            (15, 1), (17, start), (18, 1))

    @contextmanager
    def connect(self, host, client):
        self.client = client
        self.deadline = float('inf')
        yield self

    def send(self, raw):
        request = fields(raw)
        command = one(request, 5)
        self.calls.append(command)
        body = fields(one(request, 7, b''))
        if command == 16405:
            payload = pack((8, pack((1, b''))))
        elif command == 16102:
            payload = pack(*[(1, plan) for plan in self.plans.values()])
        elif command == 16103:
            payload = pack((1, self.plans[one(body, 1, b'')]))
        elif command == 16100:
            submitted = one(body, 1, b'')
            key = one(fields(submitted), 1, b'')
            stored = submitted + pack((4, self.mac), (18, 1))
            if self.mode != 'unseen':
                self.plans[key] = stored
            if self.mode == 'lost_ack':
                raise TimeoutError('Disconnected after write')
            payload = pack((1, stored))
        else:
            raise AssertionError(f'Unexpected command {command}')
        module = 14 if command == 16405 else 13
        self.response = fields(pack((1, 1), (2, 8), (3, 4), (4, module), (5, command),
                                    (6, 3), (7, payload), (8, self.client)))

    def receive(self):
        return self.response


class MiniSyncTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.device = FakeMini()
        for mock in (patch.object(session, 'STORE', Path(temp.name) / 'observatory.json'),
                     patch('socket.create_connection', side_effect=AssertionError('Network denied')),
                     patch.object(wire, 'connect', self.device.connect),
                     patch('time.time', return_value=instant('15:00')),
                     patch('time.sleep', return_value=None)):
            mock.start()
            self.addCleanup(mock.stop)
        self.receipt = Path(temp.name) / '.night-transfer' / 'latest.json'
        self.jobs = ios._PlanRequests()
        self.transfer = files.Transfers()

    def calculate(self, bortle=9, sqm=None, **options):
        state = dict(version=1, revision=1, setups={},
                     sites=dict(milano=dict(bortle=bortle, sqm=sqm)),
                     cameras=dict(dwarf_mini=dict(gain=60, filter='astro')))
        session.STORE.write_text(json.dumps(state), encoding='utf-8')
        with redirect_stdout(StringIO()):
            result = ios.calculate(dict(MILAN, **options))
        ready = Event()
        ready.set()
        self.jobs.jobs['night'] = ({}, ready, [result])
        return result

    def check_limits(self, result, minutes=90, cap=6, booked=0, after=None):
        limits = result['deep']
        self.assertEqual((limits['minMinutes'], limits['maxObjects']), (minutes, cap))
        self.assertEqual((limits['booked'], limits['available']), (booked, cap - booked))
        self.assertEqual(set(result.snapshots), {s.value for s in SchedulingStrategy})
        for mode, plan in result.snapshots.items():
            with self.subTest(strategy=mode):
                rows = plan['blocks']
                self.assertEqual(len(rows), len(result['schedules'][mode]))
                self.assertLessEqual(len(rows), cap - booked)
                self.assertEqual(len({r['name'] for r in rows}), len(rows))
                if not rows:
                    continue
                files.validate(plan)
                self.assertFalse(any(row['issues'] for row in files.export.review(plan)))
                previous = after or result['startUTC']
                for row in rows:
                    start, end = row['startUTC'], row['endUTC']
                    self.assertGreaterEqual(start - previous, plan['overhead'])
                    self.assertEqual((start % 60, end % 60), (0, 0))
                    self.assertGreaterEqual(end - start, minutes * 60)
                    self.assertTrue(row['windowUTC'][0] <= start < end <= row['windowUTC'][1])
                    self.assertLessEqual(end, result['endUTC'])
                    self.assertEqual(row['panels'], 1)
                    self.assertFalse(row['members'] or row['crop'])
                    previous = end

    def test_auto_depth_in_all_strategies(self):
        for inputs, minutes in [({}, 90), (dict(bortle=8, threshold='1.501'), 91),
                                (dict(sqm=18.7), 60), (dict(threshold='23'), 1380)]:
            with self.subTest(inputs=inputs):
                result = self.calculate(**inputs)
                self.check_limits(result, minutes)
                if minutes == 1380:
                    self.assertFalse(any(result['schedules'].values()))
                else:
                    self.assertGreaterEqual(len(result['schedules'][BEST]), 2)

    def test_saved_depth_and_cap(self):
        prefs = dict(deepmin='120', deepmax='3', threshold=1.5)
        ios.preferences.update(preferences=ios.preferences.clean(prefs))
        restored = ios.preferences.read()['preferences']
        self.assertEqual(restored, prefs)
        self.assertEqual(ios.preferences.clean(dict(deepmin='10', deepmax='7')), {})
        result = self.calculate(**{key: str(value) for key, value in restored.items()})
        self.assertTrue(result['schedules'][BEST])
        self.check_limits(result, minutes=120, cap=3)

    def call(self, action, **params):
        body = dict(action=action, job='night', strategy=BEST, selected=None,
                    host='192.168.1.2', timezone='Europe/Rome', **params)
        return self.transfer.handle(body, self.jobs, ios._decode)

    def prepare(self):
        self.calculate()
        queue = self.call('queue')
        self.assertEqual(queue['afterUTC'], instant('19:51'))
        result = self.calculate(miniafter=queue['afterKey'])
        self.check_limits(result, booked=1, after=queue['afterUTC'])
        rows = result.snapshots[BEST]['blocks']
        self.assertGreaterEqual(len(rows), 2)
        self.assertFalse(any(row['name'] == 'NGC 1746' for row in rows))
        approval = self.call('inspect')
        self.assertIn('token', approval)
        self.assertNotIn(16100, self.device.calls)
        return approval['token'], rows

    def test_continuation_send_and_readback(self):
        original = self.device.plans.copy()
        token, rows = self.prepare()
        message = self.call('sync', token=token, confirm=True)['message']
        self.assertIn('VERIFICATO SUL MINI', message)
        self.assertEqual(self.device.calls[-3:], [16100, 16102, 16103])
        self.assertEqual(self.device.plans[self.device.reference], original[self.device.reference])
        key, = self.device.plans.keys() - original.keys()
        packet = fields(self.device.plans[key])
        self.assertEqual(one(packet, 17), rows[0]['startUTC'])
        self.assertEqual(len(packet[13]), len(rows))
        for raw, row in zip(packet[13], rows):
            task = json.loads(one(fields(raw), 2, b''))
            self.assertEqual((task['startTime'], task['endTime']), (row['startUTC'], row['endUTC']))
            self.assertAlmostEqual(task['ra'] * 15, row['raDeg'], places=6)
            self.assertAlmostEqual(task['dec'], row['decDeg'], places=6)
            self.assertEqual((task['shutterName'], task['gainIndex']), ('10', 60))
        self.assertIn('VERIFICATO SUL MINI', self.call('recover')['message'])
        self.call('sync', token=token, confirm=True)
        self.assertEqual(self.device.calls.count(16100), 1)

    def test_queue_changed_after_approval(self):
        token, _ = self.prepare()
        self.device.reserve(end='19:53')
        self.assertIn('Coda o Mini cambiati', self.call('sync', token=token, confirm=True)['message'])
        self.assertFalse(self.receipt.exists())
        self.assertNotIn(16100, self.device.calls)

    def test_multi_field_queue_counts_targets(self):
        self.calculate()
        self.device.reserve(count=6)
        queue = self.call('queue')
        self.assertTrue(queue['full'])
        self.assertNotIn('afterKey', queue)
        self.assertNotIn(16100, self.device.calls)

    def test_lost_ack_recovers_by_reading(self):
        token, _ = self.prepare()
        self.device.mode = 'lost_ack'
        self.assertIn('VERIFICATO SUL MINI', self.call('sync', token=token, confirm=True)['message'])
        self.assertEqual(self.device.calls.count(16100), 1)

    def test_ack_without_saved_plan_blocks_another_write(self):
        token, _ = self.prepare()
        self.device.mode = 'unseen'
        self.assertIn('ESITO INCERTO', self.call('sync', token=token, confirm=True)['message'])
        self.assertEqual(json.loads(self.receipt.read_text(encoding='utf-8'))['status'], 'uncertain')
        self.assertNotIn('token', self.call('inspect'))
        self.assertEqual(self.device.calls.count(16100), 1)
