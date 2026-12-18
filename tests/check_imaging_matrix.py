"""Recompute the live catalog matrix with 'python -S -m tests.check_imaging_matrix'.

One night per camera/mount, cycling three sites and four dates. Use fresh,
unmeasured default openings. A changed personal log will not affect the run.
The checks exercise scheduling and internal consistency. They do not measure
hardware clearances or prove the exposure model.
"""
from collections import Counter
from contextlib import redirect_stdout
from datetime import date, timedelta
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from analysis.imaging import slot_progress
from analysis.night_plan import build_night_plan
from astronomy import calculate_altaz
from astronomy.time_utils import as_utc
from config import session, settings
from models import SchedulingStrategy


def inspect_slots(plan, counts):
    assert set(plan.schedules) == set(SchedulingStrategy)
    if not settings.MOSAIC_ENABLED:
        assert not plan.groups
    for mode, slots in plan.schedules.items():
        cursor = as_utc(plan.start)
        for start, end, obj in slots:
            a, b = as_utc(start), as_utc(end)
            assert (a - cursor).total_seconds() >= settings.IMAGING['overhead']
            assert a < b <= as_utc(plan.end)
            cursor = b
            assert any(as_utc(c) <= a < b <= as_utc(d) for c,d in obj.visibility_periods)
            duration = (b-a).total_seconds()
            assert duration % (settings.SINGLE_EXPOSURE * obj.required_exposure[2]) == 0
            progress = slot_progress(obj,a,b)
            cycle = timedelta(seconds=settings.SINGLE_EXPOSURE * obj.required_exposure[2])
            assert 0 < progress <= 1
            if progress < 1:
                assert mode == SchedulingStrategy.BEST_IMAGING_WINDOW
                counts['partials'] += 1
            else:
                assert slot_progress(obj,a,b-cycle) < 1
                counts['complete'] += 1
            if duration != obj.imaging['remaining']:
                counts['time_adjustments'] += 1
            counts['slots'] += 1
            if start.utcoffset() != end.utcoffset():
                counts['dst_slots'] += 1
            # Recheck at 30 s intervals starting at the actual booked instant.
            check = a
            while check < b:
                alt, az = calculate_altaz(obj, check)
                assert settings.BALCONY.classify(alt, az, obj.field_size)[0] == 'clear', (
                    obj.name, a, b, check)
                counts['sky_samples'] += 1
                check += timedelta(seconds=30)


def matrix():
    cases = [(key, mount) for key, scope in session.SCOPES.items() for mount in scope['mounts']]
    counts, records = Counter(), []
    for idx, (scope,mount) in enumerate(cases):
        site = ['cavriglia','milano','lozio'][idx % 3]
        evening = [date(2026,3,28), date(2026,6,21), date(2026,10,24), date(2026,12,17)][idx % 4]
        params = dict(scope=scope, mount=mount, location=site, threshold=0.25)
        with session.selection(params, active=True), redirect_stdout(StringIO()):
            plan = build_night_plan(evening)
            snapshot = dict(**params, evening=str(evening), targets=len(plan.targets),
                            groups=len(plan.groups),
                            slots={k.value:len(v) for k,v in plan.schedules.items()})
            counts['profiles'] += 1
            counts['targets'] += len(plan.targets)
            counts['groups'] += len(plan.groups)
            counts['schedules'] += len(plan.schedules)
            records.append(snapshot)
            inspect_slots(plan, counts)
    assert counts['partials'] and counts['dst_slots'] and counts['groups']
    return dict(totals=counts, plans=records)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O so assertions are active.')
    with TemporaryDirectory() as folder, patch.object(session, 'STORE', Path(folder)/'empty.json'):
        print(json.dumps(matrix(), indent=2))
