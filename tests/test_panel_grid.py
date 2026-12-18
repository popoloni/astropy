"""Offline cross-checks for manufacturer examples, group size and crop costs."""
from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch

from analysis.mosaic_analysis import create_mosaic_groups
from astronomy.visibility import (
    calculate_required_exposure, calculate_required_panels, imaging_field,
    mosaic_restriction, panel_plan,
)
from config import settings
from config.session import SCOPES, selection
from models import CelestialObject


def field(width, height):
    return f"{width:.12f}°×{height:.12f}°"


class PanelGridTests(TestCase):
    def test_sweep_contains_target_without_exceeding_preset(self):
        for key, scope in SCOPES.items():
            width, height = scope['mosaic_fov_deg']
            for mount in scope['mounts']:
                with self.subTest(scope=key, mount=mount), selection(
                        dict(scope=key, mount=mount), active=True):
                    for i in range(1, 21):
                        for j in range(1, 21):
                            x, y = width * i / 20, height * j / 20
                            plan = panel_plan(field(x, y))
                            if plan['crop']:
                                self.assertFalse(settings.MOSAIC_ENABLED)
                                self.assertEqual(plan['panels'], 1)
                                self.assertEqual(plan['field'], scope['native_fov_deg'])
                            else:
                                w, h = plan['field']
                                self.assertTrue(x - 1e-10 <= w <= width, plan)
                                self.assertTrue(y - 1e-10 <= h <= height, plan)

    def test_dwarflab_manual_examples(self):
        # DWARF mini manual §§3.7.1–3.7.3
        # https://help.dwarflab.com/docs/DWARF-mini-Smart-Telescope-User-Manual?locale=en
        for scope in ('dwarf_mini', 'dwarf_3'):
            with selection(dict(scope=scope, mount='eq', frame=15), active=True):
                w, h = SCOPES[scope]['native_fov_deg']
                for x, y, cols, rows in ((1, 1, 1, 1), (1, 1.5, 1, 2),
                                         (1.5, 1, 2, 1), (1.5, 1.5, 2, 2),
                                         (1.8, 1.8, 2, 2)):
                    with self.subTest(scope=scope, ratio=(x, y)):
                        plan = panel_plan(field(w * x, h * y))
                        self.assertEqual((plan['columns'], plan['rows']), (cols, rows))
                        self.assertEqual(plan['panels'], cols * rows)
                        self.assertEqual(plan['overlap'], .2)
                        self.assertFalse(plan['crop'])
                self.assertEqual(settings.SINGLE_EXPOSURE * 50 * plan['panels'], 50 * 60)
                self.assertEqual(plan['field'], SCOPES[scope]['mosaic_fov_deg'])
                self.assertTrue(panel_plan(field(w * 1.8 + .00001, h))['crop'])

    def test_panel_goal_switches_with_mount_and_telescope(self):
        fov = '3° × 120′'
        for scope, mount, panels, reason in (
                ('dwarf_mini', 'eq', 4, ''), ('dwarf_mini', 'altaz', 1, 'EQ'),
                ('dwarf_2', 'eq', 1, 'unavailable'), ('vespera_passenger', 'altaz', 4, ''),
                ('dwarf_mini', 'eq', 4, '')):
            with self.subTest(scope=scope, mount=mount), selection(
                    dict(scope=scope, mount=mount), active=True):
                plan = panel_plan(fov)
                self.assertEqual(plan['target'], [3, 2])
                self.assertEqual(plan['panels'], panels)
                self.assertEqual(plan['requiredPanels'], calculate_required_panels(fov))
                self.assertEqual(plan['crop'], mosaic_restriction(fov))
                self.assertEqual(tuple(plan['field']), imaging_field(fov))
                if reason:
                    self.assertIn(reason, plan['crop'])
                    self.assertEqual((plan['columns'], plan['rows']), (1, 1))
                    self.assertGreater(plan['requiredPanels'], 1)
                    self.assertEqual(plan['field'], SCOPES[scope]['native_fov_deg'])
                else:
                    self.assertFalse(plan['crop'])
                _, frames, budget_panels = calculate_required_exposure(10, 4, fov)
                self.assertEqual(budget_panels, panels)
                self.assertEqual(frames % panels, 0)

    def test_passenger_native_square_and_oversize(self):
        with selection(dict(scope='vespera_passenger', mount='altaz'), active=True):
            for native in ('2.4°x1.8°', '144 × 108', '144′ × 6480″', '2.4 X 1.8°'):
                self.assertEqual(panel_plan(native)['panels'], 1)
            # Vaonis' square composition is scanned. 2×3 is our conservative
            # regular-grid approximation, not a firmware tile count.
            square = panel_plan('4.16°x4.16°')
            self.assertIn('CovalENS', square['note'])
            self.assertEqual((square['columns'], square['rows'], square['panels']), (2, 3, 6))
            self.assertEqual(square['field'], [4.16, 4.16])
            self.assertFalse(square['crop'])
            wide = panel_plan('4.17°x4.16°')
            self.assertTrue(wide['crop'])
            self.assertEqual((wide['requiredColumns'], wide['requiredRows']), (2, 3))
            self.assertEqual((wide['requiredPanels'], wide['panels']), (6, 1))

    def test_unknown_and_disconnected_fields(self):
        with selection(dict(scope='vespera_passenger', mount='altaz'), active=True):
            for fov in (None, '', 'unknown', '0x1', '1°x1°, ?'):
                plan = panel_plan(fov)
                self.assertFalse(plan['known'])
                self.assertIsNone(plan['requiredPanels'])
                self.assertEqual(plan['panels'], 1)
                self.assertTrue(plan['note'])
            multi = panel_plan('1°x1°, 3°x1°')
            self.assertIn('offsets', multi['crop'])
            self.assertIsNone(multi['requiredColumns'])
            self.assertEqual((multi['requiredPanels'], multi['panels']), (3, 1))

    def test_group_cost_uses_projected_members_across_zero_ra(self):
        begin = datetime(2026, 12, 17, 18, tzinfo=timezone.utc)
        end = begin + timedelta(hours=5)
        west = CelestialObject('West', 359.5 / 15, 0, '15′x15′', magnitude=10)
        east = CelestialObject('East', .5 / 15, 0, '15′x15′', magnitude=10)
        with selection(dict(scope='dwarf_mini', mount='eq'), active=True), \
                patch('analysis.mosaic_analysis.find_visibility_window', return_value=[(begin, end)]), \
                patch.object(settings, 'BALCONY', None):
            group, = create_mosaic_groups([west, east], begin, end)
            self.assertEqual(panel_plan(group.fov)['target'], [1.25, .25])
            self.assertEqual(panel_plan(group.fov)['panels'], 1)
            east.ra *= 4
            group, = create_mosaic_groups([west, east], begin, end)
            self.assertEqual(panel_plan(group.fov)['target'], [2.75, .25])
            self.assertEqual(panel_plan(group.fov)['panels'], 2)
            self.assertEqual(group.field_size, (settings.MOSAIC_FOV_WIDTH, settings.SCOPE_FOV_HEIGHT))
            for unsupported in ('1°x1°, 1°x1°', None):
                east.fov = unsupported
                self.assertFalse(create_mosaic_groups([west, east], begin, end))
