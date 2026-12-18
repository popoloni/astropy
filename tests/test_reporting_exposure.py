"""Offline checks for the same exposure budget in all text outputs."""
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from analysis import reporting
from config import settings
from models import CelestialObject, SchedulingStrategy


class TestExposureReports(TestCase):
    def setUp(self):
        self.start = datetime(2026, 12, 17, 18, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=5)
        self.report = reporting.ReportGenerator(self.start, settings.DEFAULT_LOCATION, self.end)
        self.obj = CelestialObject('Test nebula', 4, 33, '3°x2°', magnitude=9)
        self.opts = dict(
            mount='eq', instrument={},
            exposure=dict(sqm=19.25, measured=True, gainLabel='60 (manual)', filterLabel='Dual band',
                          snr=8, readNoise=2.1, dark=0.03, throughput=.34))
        active = patch.multiple(settings, IMAGING=self.opts, SINGLE_EXPOSURE=15, BORTLE_INDEX=6)
        windows = patch.object(reporting, 'find_visibility_window', return_value=[(self.start, self.end)])
        for override in (active, windows):
            override.start()
            self.addCleanup(override.stop)

    def test_goal_includes_moon_and_slot_only_counts_accepted_cycles(self):
        self.obj.required_exposure = (3000 / 3600, 200, 4)
        self.obj.imaging = dict(
            grid=dict(columns=2, rows=2, panels=4),
            exposure=dict(perPanel=750, framesPerPanel=50, background=18.41, moonFactor=1.48,
                          spectrum='Emission lines', warnings=['Approximate spectrum.']),
            remaining=2400)
        strategy = SchedulingStrategy.BEST_IMAGING_WINDOW
        slot = [(self.start, self.start + timedelta(minutes=10), self.obj)]
        stdout = StringIO()
        with patch.object(reporting, 'calculate_required_exposure', side_effect=AssertionError), \
                patch('analysis.imaging.slot_progress', return_value=.375) as progress:
            self.report.generate_quick_summary([self.obj], [], self.start, self.end, .4)
            self.report.generate_object_sections([self.obj], [])
            self.report.generate_schedule_section(slot, strategy)
            with redirect_stdout(stdout):
                reporting.print_schedule_strategy_report(slot, strategy)
                reporting.print_combined_report([self.obj], self.start, self.end, 6)
            progress.assert_called_with(self.obj, *slot[0][:2])
            # A dark enough slot can finish before the average remaining duration.
            progress.return_value = 1
            completed = reporting.generate_schedule_section_content(slot, strategy)
            self.assertIn('should complete the remaining goal', completed)
            self.assertNotIn('left after this slot', completed)
        text = self.report.generate_report()
        self.assertIn(f"Location: {settings.DEFAULT_LOCATION['name']}\n", text)
        for item in ('Bortle 6', '19.25 mag/arcsec² (measured)', 'Dual band', '60 (manual)',
                     'Target SNR 8', 'Read noise 2.1', 'Throughput 34.0%',
                     'Planned grid 2 × 2 · 4 panels', 'Per panel 12m 30s · 50 frames',
                     'Recommended exposure: 50m', 'Required exposure: 50m · 200 frames',
                     '10 frames per panel in this slot', '38% of the remaining goal', 'clear-window averages',
                     '18.41 mag/arcsec²', 'Emission lines', 'Approximate spectrum.', '1.480×'):
            self.assertIn(item, text)
        self.assertEqual(stdout.getvalue().count('Required exposure: 50m'), 2)
        self.assertEqual(stdout.getvalue().count('1.480×'), 2)

    def test_native_crop_never_bills_theoretical_grid(self):
        self.obj.required_exposure = (15 / 3600, 1, 1)
        self.obj.imaging = dict(
            grid=dict(columns=1, rows=1, panels=1, requiredColumns=2,
                      requiredRows=2, requiredPanels=4, crop='Mosaic requires EQ'),
            crop='Native crop · Mosaic requires EQ')
        self.opts['exposure']['measured'] = False
        self.report.generate_quick_summary([self.obj], [], self.start, self.end, .4)
        self.report.generate_object_sections([self.obj], [])
        text = self.report.generate_report()
        self.assertIn('estimated from Bortle', text)
        self.assertIn('Recommended exposure: 15s', text)
        self.assertIn('Planned grid 1 × 1 · 1 panel', text)
        self.assertIn('Full coverage would need 2 × 2 · 4 panels', text)
        self.assertIn('Native crop · Mosaic requires EQ', text)

    def test_unknown_magnitude_has_no_budget_and_unplanned_entry_falls_back(self):
        self.obj.magnitude = None
        self.opts.pop('exposure')
        self.report.generate_quick_summary([self.obj], [], self.start, self.end, .4)
        with patch.object(reporting, 'calculate_required_exposure', return_value=(1, 240, 1)) as fallback:
            self.report.generate_object_sections([self.obj], [])
            fallback.assert_not_called()
            self.obj.magnitude = 0
            self.report.generate_object_sections([self.obj], [])
            fallback.assert_called_once_with(0, 6, self.obj.fov)
        text = self.report.generate_report()
        self.assertIn('Magnitude unknown. No exposure estimate.', text)
        self.assertIn('Recommended exposure: 1h', text)

    def test_feature_override_without_magnitude_and_wide_time_range(self):
        self.obj.magnitude = None
        self.obj.required_exposure = (1_500_000, 360_000_000, 1)
        self.report.generate_object_sections([self.obj], [])
        self.assertIn('Recommended exposure: 1,500,000h', self.report.generate_report())
        self.assertEqual(reporting._duration(0.125), '0.125s')


class TestExposureReportParity(TestCase):
    def test_persisted_exposure_in_real_cli_and_ios_plan(self):
        import astromultinightplanner
        from config import session
        from mobile_app import ios_app

        # A low, rising field in Milan. The same 2 × 2 mosaic is faster at
        # the end of the opening than near the eastern horizon.
        def catalog():
            return [CelestialObject('Test nebula', 5.588, -5.391, '3°x2°', 7, 'emission_nebula')]

        params = dict(location='milano', scope='dwarf_mini', mount='eq', date='2026-12-17')
        with TemporaryDirectory() as tmp, patch.object(session, 'STORE', Path(tmp) / 'observatory.json'), \
                patch('analysis.night_plan.get_objects_from_catalog', side_effect=catalog):
            session.update_setup(params, dict(
                revision=0, action='exposure', sites={'milano':dict(bortle=7, sqm=18.41)},
                cameras={'dwarf_mini':dict(filter='dual', gain=80, readNoise=1.27)}, general=dict(snr=6)))
            session.update_setup(params, dict(
                revision=1, action='target', name='Test nebula', priority=3, surface=20.6))
            with redirect_stdout(StringIO()):
                plan = astromultinightplanner.main([
                    '--report-only', '--date', params['date'], '--scope', 'dwarf_mini',
                    '--mount', 'eq', '--location', 'milano'])
                data = ios_app.calculate(params)
        self.assertEqual(plan.report, data['report'])
        for line in ('Bortle 7', 'Moonless sky 18.41', 'Gain 80', 'Target SNR 6', '1.27 e⁻ (calibrated)',
                     'Custom feature · 20.60', 'Planned grid 2 × 2 · 4 panels', 'Moon exposure factor'):
            self.assertIn(line, plan.report)
        start, end, obj = plan.schedules[SchedulingStrategy.BEST_IMAGING_WINDOW][0]
        self.assertLess((end - start).total_seconds(), obj.imaging['remaining'])
        self.assertEqual(obj.imaging['bestProgress'], 1)
        self.assertEqual(data['targets'][0]['panels'], 4)
        best = plan.report.split('Strategy: best_imaging_window')[1]
        self.assertIn('should complete the remaining goal', best)
