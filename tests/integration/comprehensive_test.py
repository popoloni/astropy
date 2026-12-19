#!/usr/bin/env python3
"""Check real planner reports on a fixed evening with known mosaic groups."""
import contextlib
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ARGS = ['--report-only', '--location', 'milano', '--scope', 'vespera_passenger',
        '--mount', 'altaz', '--date', '2026-12-17', '--twilight', 'civil']
STRATEGIES = ('longest_duration', 'max_objects', 'optimal_snr', 'minimal_mosaic',
              'difficulty_balanced', 'mosaic_groups', 'best_imaging_window')


def report(module, args, in_process):
    if in_process:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            module.main(ARGS + args)
        return output.getvalue()

    import subprocess
    result = subprocess.run([sys.executable, str(ROOT / (module.__name__ + '.py')), *ARGS, *args],
                            cwd=ROOT, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout


def main(in_process=False):
    sys.path.insert(0, str(ROOT))
    import astronightplanner as night
    import astromultinightplanner as multi

    if not night.MosaicGroup or night.SchedulingStrategy.MOSAIC_GROUPS.value != 'mosaic_groups':
        raise RuntimeError('Missing mosaic compatibility exports')

    common = ['NIGHT OBSERVATION REPORT', 'QUICK SUMMARY', 'Date: 2026-12-17',
              'Location: Milano', 'Telescope: Vespera Passenger', 'TIMING INFORMATION',
              'MOON CONDITIONS', 'RECOMMENDED SCHEDULE', 'Duration:', 'Required exposure:']
    common.extend('Strategy: ' + value for value in STRATEGIES)
    mosaic = ['MOSAIC GROUPS', 'groups with overlapping visibility windows',
              'Mosaic:', 'Visibility:', 'Group magnitude', 'Planned grid']
    cases = [(night, [], ['PRIME TARGETS']),
             (night, ['--mosaic'], mosaic + ['PRIME TARGETS']),
             (night, ['--mosaic-only'], mosaic + ['Mosaic panels:']),
             (multi, [], mosaic)]
    for strategy in STRATEGIES:
        cases.append((night, ['--schedule', strategy],
                      mosaic if strategy == 'mosaic_groups' else []))

    failures = 0
    for module, args, expected in cases:
        label = ' '.join([module.__name__, *args])
        output = report(module, args, in_process)
        missing = [line for line in common + expected if line not in output]
        if missing:
            failures += 1
            print('FAILED', label, 'missing', missing)
        elif '--mosaic-only' in args and 'PRIME TARGETS' in output:
            failures += 1
            print('FAILED', label, 'contains individual targets')
        else:
            print('Passed', label)
    print(f'{len(cases) - failures}/{len(cases)} reports passed')
    return int(bool(failures))


if __name__ == '__main__':
    sys.exit(main())
