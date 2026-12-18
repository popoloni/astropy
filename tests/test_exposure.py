"""Model, persistence and scheduling invariants, runnable with python3 -S."""
from datetime import datetime, timedelta, timezone
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from analysis.imaging import describe_imaging, exposure_budget, slot_progress, complete_duration
from analysis.night_plan import build_night_plan
from astronomy.exposure import seconds_for_snr, IntegrationCurve
from astronomy.time_utils import as_utc
from config import exposure, settings, session
from models import CelestialObject, MosaicGroup


class ExposureTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        fake = patch.object(session, 'STORE', Path(folder.name)/'observatory.json')
        fake.start()
        self.addCleanup(fake.stop)
        self.rig = dict(location='milano', scope='dwarf_mini', mount='eq')
        self.a = datetime(2026,12,17,18,tzinfo=timezone.utc)
        self.b = self.a + timedelta(hours=4)
        self.obj = CelestialObject('Feature', 5.588, -5.391, '30′x30′', magnitude=6)
        self.obj.object_type = 'emission_nebula'
        self.obj.visibility_periods = [(self.a, self.b)]

    def save(self, action='exposure', **changes):
        return session.update_setup(self.rig, dict(action=action, revision=session.read_store()['revision'],
                                                   **changes))

    def model(self, *, cam=None, site=None, frame=10, general=None, moon=-1, obj=None):
        obj = obj or self.obj
        self.save(sites={'milano':site or {}}, cameras={'dwarf_mini':cam or {}},general=general or {})
        with session.selection(dict(self.rig,frame=frame), active=True), \
                patch('astronomy.calculate_altaz', return_value=(60,150)), \
                patch('astronomy.exposure.calculate_moon_position', return_value=(moon,140)), \
                patch('astronomy.exposure.calculate_moon_illumination', return_value=.97):
            describe_imaging(obj,self.a,True)
            return obj.imaging['exposure']

    def test_published_ccd_equation_and_read_per_frame(self):
        for frame in [1,10,90,180]:
            rate = 2.3
            noise = .8
            seconds = seconds_for_snr(12,rate,.3,.1,noise,frame,9)
            snr = rate*seconds/sqrt(rate*seconds+9*(.4*seconds+noise**2*(seconds/frame)))
            self.assertAlmostEqual(snr,12)
        for key,bad in [(0,0),(1,0),(2,-1),(3,-1),(4,-1),(5,0),(6,0),(1,float('inf'))]:
            args = [5,2,.1,.1,.9,30,9]
            args[key] = bad
            with self.assertRaises(ValueError):
                seconds_for_snr(*args)

    def test_site_camera_and_common_scopes_are_independent(self):
        self.save(sites={'milano':dict(bortle=7,sqm=18.41)},
                  cameras={'dwarf_mini':dict(filter='dual',gain=80)},general=dict(snr=8))
        for site,key,mount,sky,mode,gain in (
            ('milano','dwarf_mini','eq',18.41,'dual',80),
            ('lozio','dwarf_mini','altaz',19.2,'dual',80),
            ('milano','vespera_passenger','altaz',18.41,'astro',None),
            ('milano','seestar_s30','eq',18.41,'astro',None)):
            with session.selection(dict(location=site,scope=key,mount=mount), active=True):
                x = settings.IMAGING['exposure']
                self.assertEqual((x['sqm'],x['filter'],x['gain'],x['snr']),(sky,mode,gain,8))
                self.assertEqual(settings.DEFAULT_LOCATION['bortle_index'],settings.BORTLE_INDEX)
        self.assertEqual(session.SITES['milano']['bortle_index'],9)

    def test_bortle_monotonic_and_sqm_override(self):
        times = [self.model(site=dict(bortle=i))['raw'] for i in range(1,10)]
        self.assertTrue(all(b>a for a,b in zip(times,times[1:])))
        a = self.model(site=dict(sqm=20.12,bortle=4))
        b = self.model(site=dict(bortle=8))
        self.assertEqual(a,b)
        self.assertGreater(self.model(site=dict(sqm=None))['raw'],a['raw'])

    def test_supported_filters_and_gains(self):
        for key in session.SCOPES:
            hw = exposure.hardware(key)
            for filt in hw['filters']:
                state = {}
                exposure.apply_preferences(state,session.SITES,session.SCOPES,
                                           {'cameras':{key:dict(filter=filt)}})
                x = exposure.resolve(state,'milano',session.SITES['milano'],key)
                self.assertIsNone(x['gain'])
                self.assertGreater(x['bandNm'],0)
                self.assertEqual(x['filterLabel'],hw['filters'][filt])
        self.assertEqual(exposure.hardware('vespera_passenger')['reference'],20)
        self.assertEqual(exposure.hardware('dwarf_mini')['reference'],60)
        self.assertIsNone(exposure.hardware('seestar_s50')['limits'])

    def test_scope_and_site_validation_is_atomic(self):
        self.save(general=dict(snr=8))
        before = session.STORE.read_bytes()
        for change in (dict(sites={'milano':dict(bortle=0)}),dict(sites={'milano':dict(bortle=1.5)}),
                       dict(sites={'milano':dict(sqm=float('nan'))}),dict(general=dict(snr=0)),
                       dict(cameras={'vespera_passenger':dict(gain=28)}),
                       dict(cameras={'seestar_s50':dict(gain=80)}),
                       dict(cameras={'dwarf_2':dict(filter='dual')}),
                       dict(cameras={'dwarf_mini':dict(gain=20)}),
                       dict(cameras={'dwarf_mini':dict(throughput=0)}),
                       dict(cameras={'dwarf_mini':dict(readNoise=-1)}),
                       dict(cameras={'dwarf_mini':dict(dark=-1)}),
                       dict(cameras={'dwarf_mini':dict(gain=60.1)}),
                       dict(cameras={'dwarf_mini':dict(filter='cls')})):
            with self.assertRaises(ValueError):
                self.save(**change)
            self.assertEqual(before,session.STORE.read_bytes())
        with self.assertRaises(ValueError):
            session.update_setup(self.rig,dict(revision=0,action='exposure',general=dict(snr=5)))

    def test_photons_do_not_come_from_electronic_gain(self):
        auto = self.model()
        mid = self.model(cam=dict(gain=60))
        high = self.model(cam=dict(gain=100))
        self.assertEqual(auto,mid)
        self.assertEqual(high['sourceRate'],auto['sourceRate'])
        self.assertEqual(high['skyRate'],auto['skyRate'])
        self.assertLess(high['raw'],mid['raw'])
        measured = self.model(cam=dict(readNoise=1.5))
        self.assertEqual(measured['raw'],auto['raw'])
        self.assertEqual(self.model(cam=dict(gain=None)),auto)
        self.assertIsNone(session.read_store()['cameras']['dwarf_mini']['readNoise'])

    def test_filters_depend_on_spectrum_and_snr(self):
        broad = self.model()
        dual = self.model(cam=dict(filter='dual'))
        self.assertLess(dual['raw'],broad['raw'])
        self.assertAlmostEqual(dual['skyRate']/broad['skyRate'],45/260)
        self.assertAlmostEqual(dual['sourceRate']/broad['sourceRate'],.85)
        self.obj.object_type = 'galaxy'
        galaxy = self.model()
        self.assertGreater(galaxy['raw'],broad['raw'])
        self.assertTrue(galaxy['warnings'])
        self.assertAlmostEqual(self.model(general=dict(snr=10))['raw'],4*galaxy['raw'])
        forced = self.model(general=dict(snr=5,spectrum='line'))
        self.assertEqual(forced['raw'],dual['raw'])

    def test_sub_length_and_moon(self):
        dark = self.model(site=dict(bortle=3))
        light = self.model(moon=52)
        self.assertEqual(dark['moonFactor'],1.)
        self.assertGreater(light['moonFactor'],1.)
        self.assertAlmostEqual(light['raw']/dark['raw'],light['moonFactor'])
        self.assertLess(light['background'], dark['background'])
        long_sub = self.model(frame=90)
        self.assertLess(long_sub['raw'],dark['raw'])
        t95 = dark['sub95']
        self.assertAlmostEqual(1/sqrt(1+1.5**2/(t95*(dark['skyRate']+.05))),.95)

    def test_partial_and_complete_intervals_in_real_data(self):
        self.obj.fov = '3°x2°'
        self.save('target',name=self.obj.name,priority=4,surface=21.4)
        with session.selection(self.rig,active=True):
            plan = build_night_plan(self.a.date(),objects=[self.obj],use_margins=False)
            self.assertEqual(self.obj.required_exposure[2],4)
            self.assertTrue(any(plan.schedules.values()))
            for slots in plan.schedules.values():
                for a,b,obj in slots:
                    self.assertEqual(slot_progress(obj,a,b),1)
                    self.assertLess(slot_progress(obj,a,as_utc(b)-timedelta(seconds=40)),1)
                    self.assertEqual((as_utc(b)-as_utc(a)).total_seconds()%40,0)

    def test_weighted_stack_no_credit_during_gaps(self):
        t = [self.a+timedelta(seconds=n) for n in (0,100,200,300)]
        c = IntegrationCurve([(t[0],t[1],.005),(t[2],t[3],.02)],2,80,40)
        self.assertEqual(c.fraction(t[1],t[2]),0.)
        self.assertAlmostEqual(c.fraction(t[0],t[1]),1/3)
        self.assertEqual(c.cycles(t[2],t[3],timedelta(seconds=20)),4)
        self.assertEqual(c.cycles(t[2],t[3],timedelta(seconds=20),True),4)
        self.assertIsNone(c.cycles(t[0],t[1],timedelta(seconds=20)))

    def test_a_simulated_moonset_changes_the_duration_at_equal_altitude(self):
        with session.selection(self.rig,active=True), \
                patch('astronomy.calculate_altaz',return_value=(60,150)), \
                patch('astronomy.exposure.calculate_moon_illumination',return_value=.9), \
                patch('astronomy.exposure.calculate_moon_position',side_effect=lambda t:
                      (55,144) if t.hour<20 else (-5,144)):
            settings.IMAGING['surfaces'][self.obj.name] = 21.3
            describe_imaging(self.obj,self.a,True)
            _,_,_,cycle = exposure_budget(self.obj)
            early = complete_duration(self.obj,self.a,self.b,None,cycle)
            late = complete_duration(self.obj,self.a+timedelta(hours=2),self.b,None,cycle)
            self.assertGreater(early,late)

    def test_legacy_log_and_filter_isolation(self):
        session.write_store(dict(version=1,revision=0,setups={'milano/dwarf_mini/eq':dict(
            log=[dict(name='Feature',date='2026-12-15',seconds=120)])}))
        for filt,expected in [('dual',0),('astro',120),('dual',300)]:
            self.save(cameras={'dwarf_mini':dict(filter=filt)})
            with session.selection(self.rig,active=True):
                self.assertEqual(exposure_budget(self.obj)[1],expected)
            if not expected:
                self.save('target',name='Feature',priority=3,seconds=300,date='2026-12-17')

    def test_custom_signal_works_without_a_catalogue_magnitude(self):
        self.obj.magnitude = None
        self.save('target',name=self.obj.name,priority=3,surface=20)
        with session.selection(self.rig,active=True):
            plan = build_night_plan(self.a.date(),objects=[self.obj],use_margins=False)
            self.assertTrue(all(plan.schedules.values()))
            self.assertEqual(self.obj.imaging['exposure']['surface'],20.)
            self.assertIn('Custom feature',plan.report)

    def test_mosaic_uses_the_dimmest_member_after_filters(self):
        other = CelestialObject('Galaxy', 5.6,-5.3,'30′x30′',magnitude=8)
        other.object_type = 'galaxy'
        other.visibility_periods = self.obj.visibility_periods
        with session.selection(self.rig,active=True):
            group = MosaicGroup([self.obj, other], self.obj.visibility_periods)
        model = self.model(cam=dict(filter='dual'),obj=group)
        self.assertAlmostEqual(model['raw'], self.model(obj=other)['raw'])
        self.assertTrue(any('Galaxy' in warning for warning in model['warnings']))

    def test_group_with_only_custom_measurements_can_still_be_booked(self):
        companion = CelestialObject('Companion',5.61,-5.39,'20′x20′',magnitude=None)
        self.obj.magnitude = None
        for o in [self.obj, companion]:
            self.save('target',name=o.name,priority=3,surface=20)
        with session.selection(self.rig,active=True):
            plan = build_night_plan(self.a.date(),objects=[self.obj,companion],use_margins=False)
            self.assertEqual(len(plan.targets),1)
            self.assertEqual(plan.targets,plan.groups)
            self.assertGreater(plan.groups[0].imaging['goal'],0)
            self.assertTrue(all(plan.schedules.values()))
