"""Offline regressions for the opt-in Passengers integration profile."""
from contextlib import contextmanager, redirect_stdout
from datetime import date, datetime, timedelta, timezone
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from analysis import imaging, orion_plan, scheduling
from astronomy.time_utils import timezone_for
from config import session
from mobile_app import ios_app, mini_sync
from models import CelestialObject, MosaicGroup, SchedulingStrategy


MILAN = dict(location='milano', scope='vespera_passenger', position='main', mount='altaz',
             date='2026-12-24', twilight='civil', frame='10', overhead='120',
             threshold='1', multi='1', dedup='1')
EVENING = date.fromisoformat(MILAN['date'])
BEFORE = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
BEST = SchedulingStrategy.BEST_IMAGING_WINDOW


class PassengerSchedule(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        store = patch.object(session, 'STORE', Path(tmp.name) / 'observatory.json')
        store.start()
        self.addCleanup(store.stop)

    def calculate(self, now=BEFORE, **changes):
        with patch('time.time', return_value=now.timestamp()), redirect_stdout(StringIO()):
            return ios_app.calculate(dict(MILAN, **changes))

    def test_real_night_shared_limits_and_orion_window(self):
        now = datetime.fromisoformat('2026-12-24T18:43:15.423+01:00')
        result = self.calculate(now, deepmin='auto', deepmax='3')
        limits = result['deep']
        self.assertEqual((limits['minMinutes'], limits['available'], limits['booked']), (90, 3, 0))
        self.assertEqual(limits['leadMinutes'], 0)
        self.assertTrue(result['schedules'][BEST.value])
        self.assertEqual(set(result.snapshots), {mode.value for mode in SchedulingStrategy})
        self.assertNotIn('miniAfter', result)
        self.assertNotIn('miniDays', result)
        self.assertNotIn('Mini Sync', result['report'])
        dusk, dawn = orion_plan._night(EVENING, timezone_for(result['timezone']),
                                       result['latitude'], result['longitude'])
        for mode, snapshot in result.snapshots.items():
            with self.subTest(mode=mode):
                self.assertEqual(snapshot['deep'], limits)
                self.assertNotIn('miniQueue', snapshot)
                rows = snapshot['blocks']
                self.assertLessEqual(len(rows), 3)
                self.assertEqual(len(rows), len(result['schedules'][mode]))
                previous = max(result['startUTC'], now.timestamp())
                for block in rows:
                    a, b = block['startUTC'], block['endUTC']
                    self.assertGreaterEqual(a + 1e-6, previous + 120)
                    self.assertGreaterEqual(b - a + 1e-6, 5400)
                    self.assertAlmostEqual((b - a) / 10, round((b - a) / 10), places=6)
                    self.assertTrue(dusk <= a * 1000 < b * 1000 <= dawn)
                    self.assertTrue(block['windowUTC'][0] <= a < b <= block['windowUTC'][1])
                    self.assertEqual(block['panels'], 1)
                    self.assertFalse(block['crop'])
                    previous = b

    def test_flags_sqm_and_legacy_requests(self):
        with patch('analysis.night_plan.get_objects_from_catalog', return_value=[]):
            for sqm, minimum in [(18.1, 90), (18.7, 60)]:
                session.STORE.write_text(json.dumps(dict(version=1, revision=0, setups={},
                    sites=dict(milano=dict(bortle=9, sqm=sqm)))), encoding='utf-8')
                self.assertEqual(self.calculate(deepmin='auto')['deep']['minMinutes'], minimum)
            self.assertEqual(self.calculate(deepmin='auto', threshold='1.501')['deep']['minMinutes'], 91)
            for value in ('60', '90', '120', '150', '180', '240'):
                data = self.calculate(deepmin=value, deepmax='1', threshold='3')
                self.assertEqual((data['deep']['minMinutes'], data['deep']['maxObjects']), (int(value), 1))
            for changes in (dict(deepmin='59'), dict(deepmin='auto', deepmax='7')):
                with self.assertRaises(ValueError):
                    self.calculate(**changes)
            with patch('analysis.orion_plan._night', side_effect=ValueError('No crossing')):
                data = self.calculate(deepmin='auto')
                self.assertEqual(data['deep']['reason'], 'No crossing')
                self.assertFalse(any(data['schedules'].values()))
        session.STORE.unlink()
        legacy = self.calculate(date='2026-12-17', deepmax='1', passengerlead='60')
        self.assertNotIn('deep', legacy)
        self.assertEqual(len(legacy['schedules']['longest_duration']), 10)
        self.assertIsNone(imaging.planning_profile.get())

    @contextmanager
    def profile(self, now=BEFORE, lead='0'):
        # Isolate the allocator from the surface-brightness estimator.
        with session.selection(MILAN, active=True), \
                patch.object(mini_sync._planning, 'choices', ('90', '2'), create=True), \
                patch.object(mini_sync._planning, 'limits', None, create=True), \
                patch.object(mini_sync._planning, 'lead', lead, create=True), \
                patch.object(mini_sync._planning, 'requested', True, create=True), \
                mini_sync.profile(), patch.object(imaging, '_curve', return_value=None):
            policy = imaging.planning_profile.get()
            policy.prepare_night(EVENING, now)
            yield policy

    def test_lead_only_delays_the_first_booking(self):
        now = datetime.fromisoformat('2026-12-24T20:10:00+01:00')
        with patch('analysis.night_plan.get_objects_from_catalog', return_value=[]):
            for lead in ('0', '15', '30', '60', '90', '120'):
                data = self.calculate(now, deepmin='90', passengerlead=lead)
                self.assertEqual(data['deep']['leadMinutes'], int(lead))
                self.assertEqual(data.snapshots[BEST.value]['deep'], data['deep'])
            with self.assertRaises(ValueError):
                self.calculate(now, deepmin='auto', passengerlead='45')
        objects = [CelestialObject(name, 1, 5, "12'x12'", 8, 'galaxy') for name in ('A', 'B')]
        night = (now - timedelta(hours=2), now + timedelta(hours=6))
        with self.profile(now, '60'), \
                patch.object(scheduling, 'find_visibility_window', return_value=[night]), \
                patch.object(imaging, 'exposure_budget', return_value=(5400, 0, 5400, 10)):
            first, second = scheduling.generate_observation_schedule(
                objects, *night, SchedulingStrategy.LONGEST_DURATION)
            self.assertEqual(first[0], now + timedelta(minutes=62))
            self.assertEqual(second[0] - first[1], timedelta(minutes=2))

    def test_partial_gaps_residual_and_subminute_precision(self):
        obj = CelestialObject('M44', 8.67, 19.67, "60'x60'", 3.1, 'open_cluster')
        with self.profile() as policy:
            a = policy.window[0] + timedelta(seconds=13, milliseconds=123)
            b = a + timedelta(seconds=5440)
            self.assertEqual(policy.best_slot(obj, [(a, b)], 5440, 10)[1:], (a, b))
            self.assertIsNone(policy.best_slot(obj, [(a, b)], 5390, 10, partial=True))
            self.assertIsNone(policy.best_slot(obj, [(a, b)], 7200, 10))
            self.assertEqual(policy.best_slot(obj, [(a, b)], 7200, 10, partial=True)[1:], (a, b))
            gaps = [(a, a + timedelta(minutes=80)), (b, b + timedelta(minutes=80))]
            self.assertIsNone(policy.best_slot(obj, gaps, 7200, 10, partial=True))
            with patch.object(scheduling, 'find_visibility_window', return_value=[(a, b)]), \
                    patch.object(imaging, 'exposure_budget', return_value=(7200, 0, 7200, 10)):
                for mode in SchedulingStrategy:
                    slots = scheduling.generate_observation_schedule(
                        [obj], a - timedelta(minutes=2), b, mode, multi_night=True)
                    self.assertEqual(slots, [(a, b, obj)] if mode == BEST else [])
                self.assertFalse(scheduling.generate_observation_schedule(
                    [obj], a - timedelta(minutes=2), b, BEST, multi_night=False))

    def test_after_midnight_cutoff_and_single_frame_groups(self):
        now = datetime.fromisoformat('2026-12-25T01:12:34.120+01:00')
        with self.profile(now) as policy:
            self.assertEqual(policy.window[0], now + timedelta(seconds=120))
            a = CelestialObject('A', 1, 5, "12'x12'", 8, 'galaxy')
            b = CelestialObject('B', 1.03, 5, "12'x12'", 9, 'galaxy')
            group = MosaicGroup([a, b], [policy.window])
            self.assertTrue(policy.single_field(group))
            b.object_type = 'nebula'
            self.assertFalse(policy.single_field(group))
            group.imaging = dict(best=None)
            self.assertFalse(policy.keep_group(group))
            a.fov = '3°x2°'
            self.assertFalse(policy.single_field(a))
