#!/usr/bin/env python3
"""Run the current planner regression tests, optionally recording their outcomes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
PARITY = 'regression/test_frontend_consistency.py'
GROUPS = {
    'night': [PARITY, 'test_local_twilight.py', 'test_ios_night_plan.py', 'test_night_chart.py'],
    'season': [PARITY, 'test_desktop_season.py', 'test_weekly_plots.py'],
    'mosaic': [PARITY, 'test_night_mosaics.py', 'test_mosaic_plots.py', 'test_panel_grid.py'],
    'mobile': [PARITY, 'test_setup_changes.py', 'test_ios_refresh.py', 'test_mobile_hosts.py',
               'test_ios_night_plan.py', 'test_preferences.py'],
}


class Outcomes:
    """Keep setup and teardown failures visible in a machine-readable run summary."""

    def __init__(self):
        self.items = {}

    def pytest_runtest_logreport(self, report):
        if report.when == 'call' or not report.passed:
            self.items[report.nodeid] = report.outcome


def main(group=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['baseline', '1', '2', '3', 'final'], default='baseline',
                        help='Label to include in a saved run')
    parser.add_argument('--baseline', action='store_const', dest='phase', const='baseline')
    parser.add_argument('--save-as', type=Path, help='Write a JSON summary to this file')
    options = parser.parse_args()
    paths = GROUPS[group] if group else dict.fromkeys(path for files in GROUPS.values() for path in files)

    import pytest
    outcomes = Outcomes()
    status = pytest.main(['-q', *(str(ROOT / 'tests' / path) for path in paths)], plugins=[outcomes])
    if options.save_as:
        summary = dict(group=group or 'all', phase=options.phase, exit_code=int(status), tests=outcomes.items)
        options.save_as.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return int(status)


if __name__ == '__main__':
    sys.exit(main())
