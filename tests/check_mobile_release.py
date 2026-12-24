"""One desktop command for the mobile release. No external telescope required."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SUITES = {
    'preferences': 'browser_preferences.py',
    'selection': 'browser_selection.py',
    'sky_touch': 'browser_sky_touch.py',
    'exposure': 'browser_exposure.py',
    'setup_sky_night': 'browser_release.py',
    'sky': 'browser_sky_views.py',
    'navigation': 'browser_navigation.py',
    'observing': 'browser_observing_guide.py',
    'balcony': 'browser_balcony_guide.py',
    'observatories': 'browser_observatories.py',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ios', type=Path, help='Use an already-built AstroScope phone ZIP')
    parser.add_argument('--output', type=Path, default=Path('mobile-evidence'))
    parser.add_argument('--jobs', type=int, default=1, choices=range(1,7),
                        help='Parallel browser sessions, one by default')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=True, parents=True)
    results = {}
    failed = []

    def step(label, argv, **env):
        print('Running', label, flush=True)
        log = output / (label + '.txt')
        with log.open('wb') as stream:
            result = subprocess.run([sys.executable, *argv], cwd=ROOT, env=dict(os.environ, **env),
                                    stdout=stream, stderr=subprocess.STDOUT)
        results[label] = 'pass' if result.returncode == 0 else 'fail'
        if result.returncode:
            print(log.read_text(errors='replace')[-1200:])
            failed.append(label)
        print(label, results[label], flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        archive = args.ios or (target / 'AstroScope_Balcony_iOS.zip')
        if not args.ios:
            subprocess.run([sys.executable,'-S',str(ROOT/'utilities/build_ios.py')],cwd=target,check=True)
        with ZipFile(archive) as z:
            mobile=target/'AstroScope_Balcony'
            assert z.testzip() is None
            for entry in z.namelist():
                assert (target/entry).resolve().is_relative_to(mobile.resolve())
                assert Path(entry).name not in ('observatory.json','astroscope-display.json')
            z.extractall(target)
        results['sha256']=hashlib.sha256(archive.read_bytes()).hexdigest()
        step('stdlib',['-S','-W','error','-m','unittest','-v','tests.test_mini_sync', 'tests.test_passenger_schedule',
                       'tests.test_vaonis', 'tests.test_orion_cleanup', 'tests.test_orion', 'tests.test_orion_plan', 'tests.test_night_files',
                       'tests.test_night_transport', 'tests.test_preferences', 'tests.test_wiki',
                       'tests.test_exposure', 'tests.test_panel_grid', 'tests.test_moon_sky', 'tests.test_reporting_exposure',
                       'tests.test_ios_refresh','tests.test_setup_changes','tests.test_ios_night_plan',
                       'tests.test_observatories', 'tests.test_observatory_transport',
                       'tests.test_geolocation','tests.test_observatory_cli'])
        step('hosts',['-S','-W','error','-m','unittest','-v','tests.test_mobile_hosts',
                      'tests.test_mobile_relaunch'])
        # The browser scripts run in separate processes with their own
        # ephemeral server ports and temporary observatories.
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            jobs = [pool.submit(step, label, ['-u','tests/'+script], TEST_PROJECT=str(mobile),
                                CAPTURE_DIR=str(output/label)) for label, script in SUITES.items()]
            for job in jobs:
                job.result()
        results['passed']=not failed
        (output/'summary.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    if failed:
        sys.exit('Failed checks: '+', '.join(failed))


if __name__ == '__main__':
    main()
