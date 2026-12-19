"""Desktop shortcuts, CLI errors and utilities used by the user guides."""
import contextlib
import importlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from models import CelestialObject
from utilities import analyze_mosaic_groups
from utilities.catalog_comparison import compare_coordinates, find_matching_objects
from utilities.convert_json import calculate_ideal_date
from wrappers import run_telescope_analysis

ROOT = Path(__file__).resolve().parents[1]
NIGHT = ['--date', '2026-12-17', '--location', 'milano', '--scope', 'vespera_passenger']


class LauncherTests(unittest.TestCase):
    def test_planner_options_are_forwarded_in_process(self):
        presets = {
            'longest_duration': ['--schedule', 'longest_duration'],
            'max_objects': ['--schedule', 'max_objects'],
            'optimal_snr': ['--schedule', 'optimal_snr'],
            'mosaic_analysis': ['--mosaic', '--schedule', 'mosaic_groups'],
            'mosaic_plots': ['--mosaic', '--no-duplicates'],
            'quarters': ['--quarters'],
            'quarters_report': ['--quarters', '--report-only'],
            'report_only': ['--report-only'],
            'with_plots': [],
        }
        original = sys.argv[:]
        for name, flags in presets.items():
            wrapper = importlib.import_module('wrappers.run_' + name)
            with self.subTest(name=name), patch('astronightplanner.main') as run:
                self.assertIs(wrapper.main(NIGHT), run.return_value)
                kwargs = {'multi_night': True} if name == 'mosaic_plots' else {}
                run.assert_called_once_with(flags + NIGHT, **kwargs)
                self.assertEqual(sys.argv, original)

    def test_report_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = subprocess.run(
                [sys.executable, str(ROOT / 'wrappers/run_report_only.py'),
                 *NIGHT, '--object', 'M44'], cwd=folder, capture_output=True, text=True,
                timeout=60, env=dict(os.environ, MPLBACKEND='Agg'))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for expected in ('2026-12-17', 'Milano', 'Vespera Passenger', 'M44'):
            self.assertIn(expected, proc.stdout)

    def test_mount_applies_to_mini_exposure_limits(self):
        for mount, seconds in [('altaz', 15), ('eq', 180)]:
            with self.subTest(mount=mount), contextlib.redirect_stdout(io.StringIO()) as out:
                run_telescope_analysis.main(['exposure', 'dwarf_mini', 'galaxy', '--mount', mount])
                self.assertIn(f'Single Exposure: {seconds}s', out.getvalue())

    def test_group_utility_honours_mini_altaz_limit(self):
        with patch('analysis.night_plan.build_night_plan') as build:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                analyze_mosaic_groups.main(['--scope', 'dwarf_mini', '--mount', 'altaz'])
            build.assert_not_called()
            self.assertIn('--mount eq', out.getvalue())

    def test_export_failure_is_reported_to_callers(self):
        with patch.object(run_telescope_analysis, 'export_telescope_data', return_value=False):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                run_telescope_analysis.main(['export'])
            self.assertEqual(exc.exception.code, 2)

    def test_telescope_invalid_inputs_return_failure(self):
        for command in ('analyze missing', 'analyze vespera_passenger --mount eq',
                        'quality dwarf_mini galaxy --seeing 0', 'compare xyz',
                        'compare galaxy --size nan', 'exposure dwarf_mini galaxy --moon 4',
                        'exposure dwarf_mini galaxy --duration -1'):
            with self.subTest(command=command), contextlib.redirect_stderr(io.StringIO()) as error:
                with self.assertRaises(SystemExit) as exc:
                    run_telescope_analysis.main(command.split())
                self.assertEqual(exc.exception.code, 2)
                self.assertIn('error:', error.getvalue())

    @unittest.skipUnless(importlib.util.find_spec('matplotlib'), 'desktop chart dependencies')
    def test_svg_from_another_directory_no_live_view(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'subfolder/orion.svg'
            proc = subprocess.run(
                [sys.executable, str(ROOT / 'utilities/show_all_constellations.py'),
                 'Ori', '--no-live', '--output', str(output)],
                cwd=folder, capture_output=True, text=True, timeout=30,
                env=dict(os.environ, MPLBACKEND='Agg', BROWSER='false'))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn('live view opened', proc.stdout.lower())
            self.assertTrue(ElementTree.parse(output).getroot().tag.endswith('svg'))


class CatalogUtilityTests(unittest.TestCase):
    def test_exact_alias_only_even_when_coordinates_are_close(self):
        csv = [CelestialObject('NGC 253', 1, 0), CelestialObject('M31 / NGC 224', 2, 0)]
        other = [CelestialObject('NGC2539', 1, 0), CelestialObject('NGC224', 2.01, 0)]
        self.assertEqual(find_matching_objects(csv, other),
                         ([(csv[1], other[1])], [csv[0]], [other[0]]))

    def test_wrap_and_transit_season(self):
        self.assertAlmostEqual(compare_coordinates(23.99, 0, 0.01, 0)[1], 0.3)
        self.assertEqual(calculate_ideal_date(0), '22-Sep')
        self.assertFalse(calculate_ideal_date(10.684).startswith('00-'))


if __name__ == '__main__':
    unittest.main()
