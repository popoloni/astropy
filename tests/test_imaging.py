"""Offline cross-checks for imaging windows, mounts and accepted exposure."""
from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from analysis.imaging import best_slot, describe_imaging, exposure_budget
from analysis.mosaic_analysis import create_mosaic_groups
from analysis.scheduling import generate_observation_schedule
from analysis.object_selection import calculate_object_score
from astronomy.time_utils import as_utc
from astronomy.visibility import imaging_field, mosaic_restriction
from config import settings
from config.session import selection
from models import CelestialObject, SchedulingStrategy


BEST = SchedulingStrategy.BEST_IMAGING_WINDOW
HOUR = timedelta(hours=1)


class ImagingTests(TestCase):
    def setUp(self):
        self.t = datetime(2026, 10, 25, 0, tzinfo=timezone.utc)
        self.a = CelestialObject('West', 0, 0, '1°x1°', magnitude=10)
        self.b = CelestialObject('East', .01, 0, '1°x1°', magnitude=10)
        self.options = dict(overhead=120, progress={}, priorities={}, multi_night=True,
                            instrument=dict(has_mosaic_mode=True), mount='eq')
        options = patch.multiple(settings, SINGLE_EXPOSURE=10, BORTLE_INDEX=4,
                                 SCOPE_FOV_WIDTH=1, SCOPE_FOV_HEIGHT=1,
                                 MOSAIC_FOV_WIDTH=2.8, MOSAIC_FOV_HEIGHT=2.8,
                                 IMAGING=self.options, VISIBILITY_LIST_THRESHOLD_HOURS=0)
        options.start()
        self.addCleanup(options.stop)

    def test_remaining_is_rounded_only_after_changing_frame_length(self):
        with patch.object(settings, 'SINGLE_EXPOSURE', 7):
            self.options['progress'][self.a.name] = 100
            self.assertEqual(exposure_budget(self.a), (3605, 100, 3500, 7))
            self.options['progress'][self.a.name] = 3600
            self.assertEqual(exposure_budget(self.a)[2], 0)

    def test_ledger_affects_scoring_as_well_as_time_allocation(self):
        periods = [(self.t, self.t+HOUR/2)]
        for mode in [SchedulingStrategy.MAX_OBJECTS, SchedulingStrategy.DIFFICULTY_BALANCED]:
            self.options['progress'].clear()
            initial = calculate_object_score(self.a, periods, mode)
            self.options['progress'][self.a.name] = 1800
            self.assertGreater(calculate_object_score(self.a, periods, mode), initial)

    def test_zero_threshold_still_requires_a_real_shared_interval(self):
        windows = {self.a: [(self.t,self.t+HOUR)], self.b: [(self.t+HOUR,self.t+2*HOUR)]}
        with patch('analysis.mosaic_analysis.find_visibility_window', side_effect=lambda o,*a,**k: windows[o]):
            self.assertEqual(create_mosaic_groups([self.a,self.b], self.t,self.t+2*HOUR), [])
            windows[self.b] = [(self.t,self.t+HOUR/2)]
            self.assertEqual(len(create_mosaic_groups([self.a,self.b], self.t,self.t+2*HOUR)), 1)
            with patch.object(settings,'VISIBILITY_LIST_THRESHOLD_HOURS',1):
                self.assertEqual(create_mosaic_groups([self.a,self.b], self.t,self.t+2*HOUR), [])

    def test_partial_mosaic_is_balanced_and_never_spans_gap(self):
        self.a.fov = '2.8°x1.9°'
        self.options['progress'][self.a.name] = 3599
        self.assertEqual(exposure_budget(self.a), (21600, 3599, 18060, 60))
        periods = [(self.t, self.t+HOUR), (self.t+2*HOUR, self.t+2.5*HOUR)]
        with patch('analysis.scheduling.find_visibility_window', return_value=periods):
            schedule = generate_observation_schedule([self.a], self.t, self.t+3*HOUR, BEST)
            start, end, _ = schedule[0]
            self.assertEqual(start, self.t+timedelta(seconds=120))
            self.assertEqual(end-start, timedelta(seconds=3480))
            self.assertEqual(len(schedule), 1)
            self.options['multi_night'] = False
            self.assertFalse(generate_observation_schedule([self.a], self.t, self.t+3*HOUR, BEST))

    def test_all_strategies_reserve_setup_and_use_the_log(self):
        self.options['progress'] = {'West': 1800, 'East': 1201}
        self.options['multi_night'] = False
        # Both intervals share repeated 02:00 in Europe/Rome.
        region = ZoneInfo('Europe/Rome')
        begin, finish = (dt.astimezone(region) for dt in (self.t, self.t+3*HOUR))
        with patch('analysis.scheduling.find_visibility_window', return_value=[(begin, finish)]):
            for mode in SchedulingStrategy:
                with self.subTest(mode=mode):
                    slots = generate_observation_schedule([self.a,self.b], begin, finish, mode)
                    self.assertEqual(len(slots), 2)
                    cursor = self.t
                    for a,b,o in slots:
                        self.assertGreaterEqual((as_utc(a)-cursor).total_seconds(), 120)
                        seconds = (as_utc(b)-as_utc(a)).total_seconds()
                        self.assertEqual(seconds, 1800 if o is self.a else 2400)
                        cursor = as_utc(b)
            self.options['progress']['East'] = 3600
            self.assertFalse(generate_observation_schedule([self.b],begin,finish,BEST))

    def test_moon_and_altitude_score_use_the_selected_block(self):
        self.a.moon_influence_periods = [(self.t, self.t + HOUR)]
        periods = [(self.t, self.t + 2*HOUR)]
        self.options['weights'] = [0,0,0,1,0,0]
        self.assertEqual(best_slot(self.a, periods, 3600, 10), (100, self.t+HOUR, self.t+2*HOUR))
        self.options['weights'] = [0,0,1,0,0,0]
        with patch('analysis.imaging.calculate_altaz',
                   side_effect=lambda o,t: (90-20*(t-self.t)/HOUR, 42)):
            score,a,b = best_slot(self.a, periods, 3600, 10)
            self.assertAlmostEqual(score, 100*80/90)
            self.assertEqual((a,b), (self.t, self.t+HOUR))

    def test_priority_and_completion(self):
        self.options['weights'] = [0,0,0,0,0,1]
        self.options['priorities'] = {'West': 1, 'East': 5}
        finish = self.t + HOUR + timedelta(minutes=2)
        with patch('analysis.scheduling.find_visibility_window', return_value=[(self.t,finish)]):
            slots = generate_observation_schedule([self.a,self.b],self.t,finish,BEST)
        self.assertEqual([o.name for _,_,o in slots], ['East'])
        self.options['weights'] = [0,1,0,0,0,0]
        self.a.visibility_periods = [(self.t, self.t + timedelta(minutes=32))]
        describe_imaging(self.a, self.t, True)
        self.assertEqual(self.a.imaging['score'], 50)
        self.assertTrue(self.a.is_multi_night_candidate)
        self.options['progress']['West'] = 1800
        describe_imaging(self.a, self.t, True)
        self.assertEqual(self.a.imaging['score'], 100)
        self.assertFalse(self.a.is_multi_night_candidate)

    def test_wide_field_switches_to_native_crop_and_back(self):
        self.options['instrument']['mosaic_requires_eq'] = True
        self.a.fov = '2.2°x1°'
        self.a.visibility_periods = [(self.t,self.t+4*HOUR)]
        for mount, width, goal in [('eq',2.8,10800), ('altaz',1,3600), ('eq',2.8,10800)]:
            self.options['mount'] = mount
            describe_imaging(self.a,self.t,True)
            self.assertEqual(imaging_field(self.a.fov), (width,1))
            self.assertEqual(self.a.imaging['goal'], goal)
            self.assertEqual('EQ' in self.a.imaging['crop'], mount == 'altaz')
        self.assertTrue(mosaic_restriction('15°x1°'))

    def test_group_clearance_accepts_only_centered_sweep(self):
        self.a.fov = self.b.fov = '10\'x10\''
        periods = [(self.t, self.t+3*HOUR)]
        with patch('analysis.mosaic_analysis.find_visibility_window', return_value=periods), \
                patch.object(settings, 'BALCONY', object()), \
                patch('astronomy.visibility.clip_balcony_periods', return_value=[]) as clip:
            groups = create_mosaic_groups([self.a,self.b], *periods[0])
            self.assertEqual(groups, [])
            # The two 10' members are 9' apart and share a single native field.
            self.assertEqual(clip.call_args[0][2], (1, 1))
            clip.reset_mock()
            self.options['progress']['West'] = 30
            self.assertFalse(create_mosaic_groups([self.a,self.b], *periods[0]))
            clip.assert_not_called()

    def test_optical_time_estimate_follows_the_scope(self):
        # At the same surface brightness both source and sky rates scale
        # as (pitch / f-ratio)^2. Dark current and read variance do not.
        results = []
        for scope in ('dwarf_mini','vespera_passenger','dwarf_mini'):
            with selection(dict(scope=scope,mount='altaz',location='lozio'), active=True):
                settings.IMAGING['surfaces'][self.a.name] = 22.
                results.append(exposure_budget(self.a)[0])
        self.assertEqual(results[0], results[2])
        self.assertGreater(results[1], (.8**4)*results[0] - 10)
        self.assertLess(results[1], (.8**2)*results[0] + 10)

    def test_instrument_limits_and_mount_transitions(self):
        for mount, count in [('altaz',1),('eq',4),('altaz',1)]:
            with selection(dict(scope='dwarf_mini', mount=mount), active=True):
                self.a.fov = '3°x2°'
                _, _, _, step = exposure_budget(self.a)
                self.assertEqual(step, settings.SINGLE_EXPOSURE*count)
        with self.assertRaises(ValueError), selection(dict(scope='dwarf_mini',mount='altaz', frame=120), active=True):
            self.fail('Invalid exposure should not enter the session')
