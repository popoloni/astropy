#!/usr/bin/env python3
"""Check the active planner interfaces against deterministic observing nights."""

import re
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def test_imports():
    import astronomy
    import analysis
    import visualization.plotting as plotting
    import models
    import config.settings as settings
    import catalogs

    for module, names in (
        (astronomy, 'is_visible find_visibility_window calculate_visibility_duration '
                    'find_sunset_sunrise find_astronomical_twilight calculate_altaz '
                    'calculate_moon_position get_moon_phase_icon calculate_required_exposure '
                    'calculate_required_panels parse_ra parse_dec'),
        (analysis, 'calculate_object_score generate_observation_schedule '
                   'create_mosaic_groups combine_objects_and_groups ReportGenerator'),
        (plotting, 'setup_altaz_plot get_abbreviated_name finalize_plot_legend'),
        (models, 'SchedulingStrategy CelestialObject'),
        (settings, 'load_config'),
        (catalogs, 'get_combined_catalog get_messier_catalog')
    ):
        for name in names.split():
            assert callable(getattr(module, name)), name


def target(name, ra, dec, fov, magnitude):
    from astronomy import parse_ra, parse_dec
    from models import CelestialObject
    # The parser returns degrees. CelestialObject accepts RA in hours.
    return CelestialObject(name, parse_ra(ra) / 15, parse_dec(dec), fov, magnitude)


def test_visibility_functions():
    from astronomy import (is_visible, find_sunset_sunrise, find_astronomical_twilight,
                           filter_visible_objects)
    from mobile_app.ios_app import _selection

    with _selection({'location': 'milano', 'twilight': 'civil'}):
        assert is_visible(45, 120)
        assert not is_visible(-10, 120)
        assert not is_visible(45, 200)
        day = datetime(2026, 10, 24)
        sunset, sunrise = find_sunset_sunrise(day)
        dusk, dawn = find_astronomical_twilight(day)
        assert sunset < dusk < dawn < sunrise
        assert sunset.date() == day.date()
        assert sunrise.date() == day.date() + timedelta(days=1)
        objects = [target('M42', '05:35:17', '-05:23:14', "65'x60'", 4.0),
                   target('Too far south', '05:35:17', '-80:00:00', "15'x15'", 7.0)]
        visible, insufficient = filter_visible_objects(objects, dusk, dawn, exclude_insufficient=False)
        assert visible == objects[:1]
        assert insufficient == []


def test_analysis_functions():
    from analysis import (calculate_object_score, generate_observation_schedule,
                          create_mosaic_groups, combine_objects_and_groups)
    from astronomy import find_astronomical_twilight
    from models import SchedulingStrategy
    from mobile_app.ios_app import _selection

    objects = [target('M42', '05:35:17', '-05:23:14', "65'x60'", 4.0),
               target('M31', '00:42:44', '+41:16:09', "190'x60'", 3.4),
               target('M13', '16:41:41', '+36:27:37', "20'x20'", 5.8),
               target('M43', '05:35:31', '-05:16:03', "20'x15'", 9.0)]
    with _selection({'location': 'milano', 'scope': 'dwarf_mini', 'twilight': 'civil'}):
        start, end = find_astronomical_twilight(datetime(2026, 10, 24))
        for obj in objects:
            assert calculate_object_score(obj, [(start, start + timedelta(hours=2))]) == 2
        for mode in SchedulingStrategy:
            slots = generate_observation_schedule(objects, start, end, strategy=mode)
            assert slots, mode
            assert all(start <= a < b <= end and obj in objects for a, b, obj in slots)
        groups = create_mosaic_groups(objects, start, end)
        assert any(set(g.objects) == {objects[0], objects[3]} for g in groups)
        assert combine_objects_and_groups(objects, groups) == objects + groups


def test_report_generation():
    from analysis import ReportGenerator
    from config.settings import get_default_location, load_config

    _, location = get_default_location(load_config())
    generator = ReportGenerator(datetime(2026, 10, 24), location)
    generator.add_section('TEST SECTION', 'Test content')
    assert len(generator.sections) == 1
    report = generator.generate_report()
    assert 'NIGHT OBSERVATION REPORT' in report
    assert 'TEST SECTION' in report and 'Test content' in report


def test_main_application():
    from models import SchedulingStrategy

    for mode in SchedulingStrategy:
        cmd = [sys.executable, 'astronightplanner.py', '--date', '2026-10-24',
               '--report-only', '--schedule', mode.value]
        if mode == SchedulingStrategy.MOSAIC_GROUPS:
            cmd.extend(['--mosaic', '--mount', 'eq'])
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stderr
        assert 'NIGHT OBSERVATION REPORT' in result.stdout
        assert 'Strategy: ' + mode.value in result.stdout
        if mode == SchedulingStrategy.MOSAIC_GROUPS:
            assert 'MOSAIC GROUPS' in result.stdout


def test_no_duplicates():
    """Count top-level definitions only, ignoring methods and retired scripts."""
    definitions = {name: [] for name in (
        'is_visible', 'find_visibility_window', 'calculate_visibility_duration',
        'find_sunset_sunrise', 'find_astronomical_twilight')}
    for path in ROOT.rglob('*.py'):
        if {'legacy', 'tests', '__pycache__'} & set(path.relative_to(ROOT).parts):
            continue
        if any(part.startswith('.') for part in path.relative_to(ROOT).parts):
            continue
        for name in re.findall(r'^def\s+(\w+)\s*\(', path.read_text(encoding='utf-8'), re.M):
            if name in definitions:
                definitions[name].append(path)
    for name, paths in definitions.items():
        assert len(paths) == 1, (name, paths)


def run_comprehensive_tests():
    for check in (test_imports, test_visibility_functions, test_analysis_functions,
                  test_report_generation, test_main_application, test_no_duplicates):
        check()
    return True


if __name__ == '__main__':
    run_comprehensive_tests()
