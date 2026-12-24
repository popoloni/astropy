"""Offline contract of a new, unlinked Singularity library entry."""
from copy import deepcopy
from datetime import datetime, timedelta
import json
import math
from unittest import TestCase
from uuid import UUID, uuid4

from analysis.orion_plan import _night, block_problem, check_draft, make_draft
from astronomy.time_utils import timezone_for
from analysis.plan_export import PASSENGER
from astronomy.celestial import _solar_position


def seconds(text):
    return datetime.fromisoformat(text).timestamp()


def block(index, ref, begin, end):
    a, b = seconds(begin), seconds(end)
    return dict(id=index, name=ref['id'] + ' · nome visualizzato',
                raDeg=ref['ra'], decDeg=ref['de'], members=[], crop=False, panels=1,
                rotationDeg=None, startUTC=a, endUTC=b, windowUTC=[a-60, b+60],
                sunMaxEndpointDeg=-24)


class OrionPlan(TestCase):
    def setUp(self):
        self.obs = dict(id=str(uuid4()), profile=23, name='Osservatorio Orion',
                        latitude=45.46, longitude=9.19)
        self.site = (45.47, 9.18, 'Etichetta AstroScope')
        self.refs = {7: dict(id='M5', type='OP', ra=229.65, de=2.083),
                     2: dict(id='M42', type='ODE', ra=83.725, de=-5.5)}
        self.row = block(7, self.refs[7], '2026-12-25T04:54:00+01:00', '2026-12-25T05:21:00+01:00')
        self.early = block(2, self.refs[2], '2026-12-24T23:30:00+01:00', '2026-12-25T00:15:00+01:00')
        self.plan = dict(scope=PASSENGER, mount='altaz', evening='2026-12-24', timezone='Europe/Rome',
                         gain=None, filter='astro', frame=10, overhead=120, blocks=[self.row],
                         nightUTC=[seconds('2026-12-24T16:00:00+00:00'), seconds('2026-12-25T06:30:00+00:00')])
        self.now = int(seconds('2026-12-24T12:00:00+00:00') * 1000)

    def draft(self):
        return make_draft(self.plan, self.refs, self.site, 'Notte di prova', 23, self.obs, now_ms=self.now)

    def test_milan_after_midnight_auto(self):
        # A library draft is not an indoor start order: no extra hour of lead time.
        self.now = int(self.row['startUTC'] * 1000) - 1
        draft = self.draft()
        self.assertEqual(set(draft), {'id', 'profile', 'name', 'version', 'observatory',
                                      'observatory_name', 'night_date', 'targets'})
        self.assertEqual(UUID(draft['id']).version, 4)
        self.assertNotEqual(UUID(draft['id']), UUID(draft['version']))
        self.assertNotEqual(draft['id'], self.draft()['id'])
        self.assertEqual(draft['profile'], 23)
        self.assertEqual(draft['observatory'], self.obs['id'])
        self.assertEqual(draft['observatory_name'], self.obs['name'])
        self.assertEqual(draft['targets'], [dict(plan=draft['id'], object='M5', resumable=False,
            right_ascension=229.65, declination=2.083,
            start_date='2026-12-25T03:54:00.000Z', end_date='2026-12-25T04:21:00.000Z')])
        anchor = datetime.fromisoformat(draft['night_date'].replace('Z', '+00:00'))
        self.assertEqual(anchor.strftime('%Y-%m-%d %H:%M'), '2026-12-24 16:44')
        dusk = anchor
        args = math.radians(self.obs['latitude']), math.radians(self.obs['longitude']), False
        self.assertLessEqual(_solar_position(dusk, *args)[0], -10)
        self.assertGreater(_solar_position(dusk - timedelta(minutes=1), *args)[0], -10)
        self.assertFalse(check_draft(draft, json.loads(json.dumps(draft))))

    def test_ios_graph_origin_does_not_move_m44(self):
        zone = timezone_for('Europe/Rome')
        start, end = _night(datetime(2026,12,24).date(),zone,45.46,9.19)
        self.assertEqual([datetime.fromtimestamp(v/1000,zone).strftime('%H:%M') for v in (start,end)],
                         ['17:44','07:02'])
        ref = dict(id='M44',type='OP',ra=130.025,de=19.983)
        self.refs = {12:ref}
        self.plan['blocks'] = [block(12,ref,'2026-12-25T00:44:15.337+01:00','2026-12-25T02:14:55.336+01:00')]
        draft = self.draft()
        self.assertEqual(draft['night_date'],'2026-12-24T16:44:00.000Z')
        self.assertEqual(draft['targets'][0]['start_date'],'2026-12-24T23:44:15.337Z')
        self.assertEqual(draft['targets'][0]['end_date'],'2026-12-25T01:14:55.336Z')
        native = dict(observatory=self.obs['id'], night_date='2026-12-24T16:44:03Z')
        alt = make_draft(self.plan,self.refs,self.site,'Native',23,self.obs,now_ms=self.now,
                         references=[native,dict(native,night_date='2026-12-24T15:16:00Z')])
        self.assertEqual(alt['night_date'],'2026-12-24T16:44:03.000Z')
        self.assertEqual(alt['targets'][0]['start_date'],draft['targets'][0]['start_date'])

    def test_profile_floor_checked_again_at_export(self):
        self.plan['deep'] = dict(minMinutes=90,maxObjects=6)
        with self.assertRaisesRegex(ValueError,'90 minuti'):
            self.draft()

    def test_manual_camera_and_multiple_targets(self):
        self.plan.update(gain=20, filter='dual', blocks=[self.early, self.row])
        self.early['startUTC'] += .0002
        self.early['endUTC'] += .0008
        before = deepcopy(self.plan)
        draft = self.draft()
        self.assertEqual(before, self.plan)
        self.assertNotIn('filter', draft)
        self.assertNotIn('instrument', draft)
        first, second = draft['targets']
        self.assertEqual((first['object'], second['object']), ('M42', 'M5'))
        self.assertEqual(first['start_date'], '2026-12-24T22:30:00.001Z')
        self.assertEqual(first['end_date'], '2026-12-24T23:15:00.000Z')
        for target in draft['targets']:
            self.assertEqual((target['gain'], target['exposure']), (200, 10000000))
            self.assertEqual(target['plan'], draft['id'])
        self.plan['frame'] = 1.5
        with self.assertRaisesRegex(ValueError, 'posa'):
            self.draft()

    def test_eligibility_and_no_partial_write(self):
        ref = self.refs[7]
        self.row['endUTC'] = self.row['startUTC'] + 300
        self.assertEqual(block_problem(self.row, ref, self.now), '')
        for changes in (dict(members=['M45']), dict(crop=True), dict(panels=2), dict(raDeg=123),
                        dict(endUTC=self.row['endUTC']-.0001), dict(windowUTC=None),
                        dict(sunMaxEndpointDeg=-7)):
            with self.subTest(changes=changes):
                self.assertTrue(block_problem(dict(self.row, **changes), ref, self.now))
        self.assertTrue(block_problem(self.row, None, self.now))
        self.assertTrue(block_problem(self.row, ref, self.row['startUTC']*1000))
        self.plan['blocks'] = [self.early, self.row]
        self.refs[7] = None
        with self.assertRaisesRegex(ValueError, '#7'):
            self.draft()

    def test_site_and_observing_date(self):
        original = self.obs.copy()
        for changes in (dict(id='Milano'), dict(latitude=91), dict(profile=24),
                        dict(longitude=float('nan')), dict(name=' ')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.obs = dict(original, **changes)
                self.draft()
        self.obs = dict(original, latitude=89.9)
        with self.assertRaisesRegex(ValueError, 'solari'):
            self.draft()
        self.obs = original
        self.plan['evening'] = '2026-12-25'
        with self.assertRaisesRegex(ValueError, '#7'):
            self.draft()

    def test_readback_normalizations(self):
        self.plan['blocks'] = [self.early, self.row]
        expected = self.draft()
        actual = deepcopy(expected)
        actual.update(created_at='2026-12-24T12:00:00Z', id=expected['id'].upper(), filter=None)
        actual['targets'].reverse()
        actual['targets'][0].update(start_date='2026-12-25T04:54:00+01:00',
                                    right_ascension=229.64999389648438, manual_target=None)
        self.assertEqual(check_draft(expected, actual), [])

    def test_readback_differences(self):
        expected = self.draft()
        for key in ('id', 'profile', 'version', 'observatory', 'observatory_name', 'name', 'night_date'):
            with self.subTest(key=key):
                self.assertIn(key, check_draft(expected, dict(expected, **{key: None})))
        for key, value in (('plan', str(uuid4())), ('object', 'M45'), ('gain', 200),
                           ('exposure', 10000000), ('resumable', True), ('store', 'previous'),
                           ('right_ascension', 10), ('declination', False), ('manual_target', str(uuid4())),
                           ('start_date', '2026-12-25T03:54:00.001Z'), ('end_date', '2026-12-25T04:21:00')):
            with self.subTest(key=key):
                actual = deepcopy(expected)
                actual['targets'][0][key] = value
                self.assertTrue(check_draft(expected, actual))
        for actual in (None, {}, dict(expected, targets=[]), dict(expected, targets=[None])):
            self.assertTrue(check_draft(expected, actual))

    def test_dst_repeated_hour_is_two_different_instants(self):
        self.plan.update(evening='2027-10-30', nightUTC=[seconds('2027-10-30T16:00:00+00:00'),
                                                        seconds('2027-10-31T05:30:00+00:00')],
                         blocks=[block(7, self.refs[7], '2027-10-31T02:15:00+02:00',
                                       '2027-10-31T02:15:00+01:00')])
        row, = self.draft()['targets']
        self.assertEqual(row['start_date'], '2027-10-31T00:15:00.000Z')
        self.assertEqual(row['end_date'], '2027-10-31T01:15:00.000Z')
