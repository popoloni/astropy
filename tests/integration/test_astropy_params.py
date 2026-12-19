#!/usr/bin/env python3
"""Desktop command-line parameter checks with a non-interactive plot backend."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def run_astropy_test(params, description):
    args = [sys.executable, str(ROOT / 'astronightplanner.py'), *params]
    if '--report-only' not in args and '--quarters' not in args:
        args.append('--report-only')
    result = subprocess.run(args, cwd=ROOT, env=dict(os.environ, MPLBACKEND='Agg'),
                            capture_output=True, text=True, timeout=90)
    success = result.returncode == 0 and 'NIGHT OBSERVATION REPORT' in result.stdout
    print('Passed' if success else 'FAILED', description)
    if not success:
        print(result.stderr or result.stdout)
    return success


def main():
    test_cases = [
        # Basic functionality
        (["--report-only"], "Basic report only"),
        (["--date", "2025-06-15"], "Specific date"),
        (["--date", "2025-12-21"], "Winter solstice date"),

        # Object filtering
        (["--object", "M31"], "Specific object (M31)"),
        (["--object", "NGC6960"], "Specific object (NGC6960)"),
        (["--type", "nebula"], "Filter by nebula type"),
        (["--type", "galaxy"], "Filter by galaxy type"),
        (["--type", "cluster"], "Filter by cluster type"),

        # Scheduling strategies
        (["--schedule", "longest_duration"], "Longest duration strategy"),
        (["--schedule", "max_objects"], "Max objects strategy"),
        (["--schedule", "optimal_snr"], "Optimal SNR strategy"),
        (["--schedule", "minimal_mosaic"], "Minimal mosaic strategy"),
        (["--schedule", "difficulty_balanced"], "Difficulty balanced strategy"),
        (["--schedule", "mosaic_groups"], "Mosaic groups strategy"),

        # Visibility options
        (["--no-margins"], "No margins mode"),
        (["--quarters"], "Quarterly plots"),

        # Time simulation
        (["--simulate-time", "23:30"], "Simulate nighttime"),
        (["--simulate-time", "12:00"], "Simulate daytime"),
        (["--simulate-time", "01:30:45"], "Simulate with seconds"),

        # Mosaic options
        (["--mosaic"], "Mosaic analysis enabled"),
        (["--mosaic-only"], "Mosaic only mode"),
        (["--mosaic", "--no-duplicates"], "Mosaic with no duplicates"),

        # Combined options
        (["--date", "2025-07-04", "--schedule", "max_objects"], "Date + schedule"),
        (["--type", "nebula", "--schedule", "optimal_snr"], "Type filter + schedule"),
        (["--object", "M27", "--quarters"], "Specific object + quarters"),
        (["--report-only", "--date", "2025-08-15", "--type", "cluster"], "Report + date + type"),
        (["--mosaic", "--schedule", "mosaic_groups", "--no-margins"], "Mosaic + schedule + no margins"),
        (["--simulate-time", "02:00", "--schedule", "longest_duration"], "Simulation + schedule"),
        (["--date", "2025-09-23", "--mosaic-only", "--no-duplicates"], "Date + mosaic-only + no-duplicates"),

        # Edge cases
        (["--date", "2025-01-01"], "New Year's Day"),
        (["--date", "2025-06-21"], "Summer solstice"),
        (["--object", "M999"], "Non-existent object (should handle gracefully)"),
        (["--type", "nonexistent"], "Non-existent type (should handle gracefully)"),
    ]

    passed = sum(run_astropy_test(*case) for case in test_cases)
    print(f'{passed}/{len(test_cases)} command-line checks passed')
    return int(passed != len(test_cases))


if __name__ == '__main__':
    sys.exit(main())
