"""Last successful mobile view, independent of loopback ports and logbook revisions."""
from datetime import date
import json
import os
from pathlib import Path
import tempfile
from threading import Lock

from config import session
from mobile_app.mini_sync import DEPTHS, CAPS, PASSENGER_LEADS
from models import SchedulingStrategy

_lock = Lock()
_CHOICES = {
    'deepmin': DEPTHS,
    'deepmax': CAPS,
    'passengerlead': PASSENGER_LEADS,
    'tab': ('targets', 'sky', 'tracks', 'schedule', 'balcony', 'report'),
    'fieldTab': ('editor', 'photo', 'observed'),
    'chartMode': ('height', 'path', 'both'),
    'planMode': ('run', 'weights', 'ledger'),
    'sort': ('score', 'opening', 'name', 'longest'),
    'kind': ('all', 'single', 'groups', 'multi', 'moon'),
    'twilight': ('civil', 'nautical', 'astronomical'),
    'strategy': tuple(mode.value for mode in SchedulingStrategy),
    'scope': session.SCOPES,
}


def display_file():
    return session.STORE.with_name('astroscope-display.json')


def clean(values, sites=None):
    """Drop obsolete IDs, unsupported mounts and malformed saved fields individually."""
    if not isinstance(values, dict):
        return {}
    result = {k: values[k] for k, choices in _CHOICES.items()
              if isinstance(values.get(k), str) and values[k] in choices}
    location = values.get('location')
    if isinstance(location, str):
        if sites is None:
            sites = session.site_directory()
        if location in sites:
            result['location'] = location
            position = values.get('position')
            if isinstance(position, str) and any(
                position == p['id'] for b in sites[location]['balconies'] for p in b['positions']
            ):
                result['position'] = position
    scope = session.SCOPES.get(result.get('scope'), {})
    if values.get('mount') in scope.get('mounts', []):
        result['mount'] = values['mount']
    for k in ('multi', 'dedup', 'mask', 'lines', 'labels'):
        if isinstance(values.get(k), bool):
            result[k] = values[k]
    for k in ('selected', 'pathChoice', 'ledgerTarget', 'query', 'at'):
        value = values.get(k)
        if isinstance(value, str) and len(value) <= 1024:
            result[k] = value
    threshold = values.get('threshold')
    if type(threshold) in (float, int) and 0 <= threshold <= 24:
        result['threshold'] = threshold
    for k in ('date', 'evening'):
        value = values.get(k)
        if isinstance(value, str) and len(value) == 10:
            try:
                if date.fromisoformat(value).isoformat() == value:
                    result[k] = value
            except ValueError:
                pass
    # A missing position in a 1.4.1 file means the original viewpoint.
    # An explicit ID that has since disappeared belongs to a different
    # viewpoint. Keep the display choices, but drop its night filters.
    if 'position' in values and 'position' not in result:
        for key in ('evening', 'selected', 'ledgerTarget', 'query', 'at', 'pathChoice'):
            result.pop(key, None)
    return result


def _read_raw():
    try:
        saved = json.loads(display_file().read_text(encoding='utf-8'))
    except (OSError, ValueError, RecursionError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def read(sites=None):
    saved = _read_raw()
    return {'red': saved.get('red') is True, 'preferences': clean(saved.get('preferences'), sites)}


def update(**changes):
    # The red toggle and navigation can arrive in either order. Merge under
    # one lock, writing a complete file before the atomic replacement.
    with _lock:
        saved = read()
        saved.update(changes)
        path = display_file()
        temp = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=str(path.parent), delete=False) as out:
                temp = Path(out.name)
                json.dump(saved, out, allow_nan=False)
            os.replace(temp, path)
        finally:
            if temp is not None and temp.exists():
                temp.unlink()


def set_display(red):
    if type(red) is not bool:
        raise ValueError('Choose a display mode.')
    update(red=red)


def red_enabled():
    return _read_raw().get('red') is True
