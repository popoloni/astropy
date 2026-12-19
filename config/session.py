"""One configuration snapshot per night. Both entry points use this context."""
from contextlib import contextmanager
from datetime import date
import json
import math
import os
from pathlib import Path
import tempfile
from threading import RLock

from config import settings, exposure, observatories
from models import Observer

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / 'observatory.json'
LOCK = RLock()
SITES = settings.CONFIG['locations']
SCOPES = settings.INSTRUMENTS
DEFAULT_SCOPE = settings.DEFAULT_SCOPE_ID
DEFAULTS = dict(location=settings.DEFAULT_LOCATION_ID, scope=DEFAULT_SCOPE,
                twilight=settings.TWILIGHT_TYPE, threshold=settings.VISIBILITY_LIST_THRESHOLD_HOURS)
WEIGHTS = [30, 25, 15, 15, 10, 5]


def read_store():
    with LOCK:
        try:
            state = json.loads(STORE.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return dict(version=1, revision=0, setups={})
        if not isinstance(state, dict) or state.get('version') != 1 or not isinstance(state.get('setups'), dict):
            raise ValueError('Check observatory.json. Unsupported observatory data.')
        return state


def write_store(state):
    """Write in the same folder and replace only after a complete export."""
    state['revision'] += 1
    tmp = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf8', delete=False,
                                         dir=str(STORE.parent), prefix='observatory.', suffix='.tmp') as out:
            tmp = Path(out.name)
            json.dump(state, out, ensure_ascii=False, allow_nan=False, indent=2)
        os.replace(tmp, STORE)
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()


def site_directory(state=None):
    """Resolve configuration and user changes without mutating config.json."""
    return observatories.directory(read_store() if state is None else state, SITES)


def directory_options(state):
    sites = site_directory(state)
    return dict(observatories=sites, locations={k: v['name'] for k, v in sites.items()},
                exposure=exposure.preferences(state, sites, SCOPES), revision=state['revision'])


def manage_observatory(body):
    """One revision covers site metadata and every associated rig and log."""
    with LOCK:
        state = read_store()
        if type(body.get('revision')) is not int or body['revision'] != state['revision']:
            raise ValueError('Observatories changed in another view. Reopen the manager to refresh.')
        if body.get('action') == 'export':
            return dict(profile=observatories.export_site(state, SITES, SCOPES, body['location']))
        selected = observatories.mutate(state, SITES, SCOPES, body)
        # Validate the resulting choices before committing the change to disk.
        result = directory_options(state)
        site = result['observatories'][selected['location']]
        observatories.position_id(site, selected['position'])
        write_store(state)
        result['revision'] = result['exposure']['revision'] = state['revision']
        return {**result, **selected}


def setup_key(params, sites=None):
    if sites is None:
        sites = site_directory()
    loc = params.get('location', DEFAULTS['location'])
    scope = params.get('scope', DEFAULT_SCOPE)
    mount = params.get('mount', 'altaz')
    if loc not in sites or scope not in SCOPES:
        raise ValueError('Choose an available site and telescope.')
    if mount not in SCOPES[scope].get('mounts', ['altaz']):
        raise ValueError('This telescope does not support the selected mount.')
    return loc, scope, mount


def _viewpoint(site, position):
    """Make every chart, report and log header identify the same setup."""
    for balcony in site['balconies']:
        for spot in balcony['positions']:
            if spot['id'] == position:
                parts = [site['name']]
                if len(site['balconies']) > 1 or balcony['name'] != 'Main balcony':
                    parts.append(balcony['name'])
                if len(balcony['positions']) > 1 or spot['name'] != 'Main position':
                    parts.append(spot['name'])
                return dict(site, name=' · '.join(parts), position=position, balcony=balcony['id'])
    raise ValueError('Choose an available tripod position.')


def number(value, lower, upper, label):
    try:
        n = float(value)
        if lower <= n <= upper and math.isfinite(n):
            return n
    except (ValueError, TypeError):
        pass
    raise ValueError(f'{label} must be between {lower} and {upper}.')


def logged_integration(entries, evening=None):
    """Credit accepted frames only through the selected local evening."""
    result = {}
    cutoff = evening.isoformat() if isinstance(evening, date) else evening
    for entry in entries:
        if not cutoff or entry['date'] <= cutoff:
            name = entry['name']
            result[name] = result.get(name, 0) + entry['seconds']
    return result


def imaging_options(record, instrument, mount, params):
    maximum = instrument.get('exposure_limits', {}).get(mount) or instrument.get('max_exposure_sec',600)
    minimum = max(0.001, instrument.get('min_exposure_sec', 0.1))
    frame = number(params.get('frame', record.get('frame', min(10, maximum))), minimum, maximum, 'Seconds per frame')
    overhead = number(params.get('overhead', record.get('overhead', 120)), 0, 3600, 'Setup seconds')
    weights = record.get('weights', WEIGHTS)
    if len(weights) != 6 or not sum(number(w, 0, 100, 'Weight') for w in weights):
        raise ValueError('Choose six weights with at least one positive value.')
    log = record.get('log', [])
    progress = logged_integration(log, params.get('date'))
    return dict(frame=frame, overhead=overhead, weights=weights, progress=progress, _log=log,
                priorities=record.get('priorities', {}), mount=mount, instrument=instrument,
                multi_night=str(params.get('multi', 1)) != '0')


def update_setup(params, change):
    """Validate writes against the selected rig. Outdated pages cannot undo newer saves."""
    from astronomy.balcony import Balcony
    with LOCK:
        state = read_store()
        if change.get('revision') != state['revision']:
            raise ValueError('This setup changed in another view. Reload before saving.')
        sites = site_directory(state)
        loc, scope, mount = setup_key(params, sites)
        position = observatories.position_id(sites[loc], params.get('position'))
        inst = SCOPES[scope]
        key = observatories.record_key(loc, scope, mount, position)
        record = state['setups'].setdefault(key, {})
        operation = change['action']
        if operation == 'exposure':
            exposure.apply_preferences(state, sites, SCOPES, change)
        elif operation == 'profile':
            profile = change['profile']
            if not isinstance(profile, dict):
                raise ValueError('Expected a profile object.')
            previous = record.get('profile', {'mode':'rect','margin':0.5})
            record['profile'] = Balcony(profile, sites[loc], inst, mount).profile
            record['previous'] = previous
        elif operation == 'restore':
            if 'previous' not in record:
                raise ValueError('No previous profile to restore.')
            record['profile'], record['previous'] = record['previous'], record['profile']
        elif operation == 'imaging':
            record.update(weights=[number(n, 0, 100, 'Weight') for n in change['weights']],
                          frame=change['frame'], overhead=change['overhead'])
            checked = imaging_options(record, inst, mount, {})
            record.update(frame=checked['frame'], overhead=checked['overhead'])
        elif operation == 'target':
            name = change['name']
            if not isinstance(name, str) or not name.strip() or len(name)>1024:
                raise ValueError('Select a target.')
            record.setdefault('priorities', {})[name] = int(number(change['priority'], 1, 5, 'Priority'))
            seconds = number(change.get('seconds', 0), 0, 86400, 'Accepted integration')
            filt = exposure.resolve(state, loc, sites[loc], scope)['filter']
            if 'surface' in change:
                surfaces = record.setdefault('surfaces', {})
                if change['surface'] is None:
                    surfaces.pop(name, None)
                else:
                    surfaces[name] = number(change['surface'], 8, 35, 'Surface brightness')
            if seconds:
                evening = date.fromisoformat(change['date'])
                record.setdefault('log', []).append(dict(name=name, date=evening.isoformat(), seconds=seconds, filter=filt))
        elif operation in ('undo', 'forget'):
            entries = record.get('log' if operation == 'undo' else 'observations', [])
            i = int(change['index'])
            if not 0 <= i < len(entries):
                raise ValueError('The selected entry is unavailable.')
            entries.pop(i)
        elif operation == 'observation':
            # Recalculate the position from the supplied timestamp on this site.
            from astronomy.calibration import observation
            with selection(params, active=True):
                entry = observation(change)
            record.setdefault('observations', []).append(entry)
        else:
            raise ValueError('Unrecognized setup change.')
        write_store(state)
        if operation == 'exposure':
            return exposure.preferences(state, sites, SCOPES)
        return {'revision': state['revision']}


@contextmanager
def selection(params, *, active=False):
    """Serialize legacy modules that read module globals, restoring them even on errors.

    active=False is reserved for the original centre-only reference comparisons.
    """
    from astronomy.celestial import TWILIGHT_ALTITUDES
    twilight = params.get('twilight', DEFAULTS['twilight'])
    if twilight not in TWILIGHT_ALTITUDES:
        raise ValueError('Choose a configured twilight.')
    threshold = number(params.get('threshold', DEFAULTS['threshold']), 0, 24, 'Minimum hours')
    with LOCK:
        state = read_store() if active else {'revision': 0, 'setups': {}}
        sites = site_directory(state)
        loc, scope, mount = setup_key(params, sites)
        position = observatories.position_id(sites[loc], params.get('position'))
        site, inst = _viewpoint(sites[loc], position), SCOPES[scope]
        lat, lon, elev = site['latitude'], site['longitude'], site.get('elevation', 0)
        width, height = inst['native_fov_deg']
        mw, mh = inst['mosaic_fov_deg']
        record = state['setups'].get(observatories.record_key(loc, scope, mount, position), {})
        balcony = imaging = None
        enabled = True
        if active:
            from astronomy.balcony import Balcony
            profile = record.get('profile', {'mode':'rect','margin':0.5})
            balcony = Balcony(profile, site, inst, mount)
            params_exp = exposure.resolve(state, loc, site, scope)
            site = dict(site, bortle_index=params_exp['bortle'])
            log = [e for e in record.get('log', []) if e.get('filter','astro') == params_exp['filter']]
            imaging = imaging_options(dict(record, log=log), inst, mount, params)
            imaging.update(exposure=params_exp, surfaces=record.get('surfaces', {}))
            enabled = inst.get('has_mosaic_mode', True) and (not inst.get('mosaic_requires_eq') or mount == 'eq')
            if not enabled:
                mw, mh = width, height
        optics = settings.scope_config(inst)
        optics.update(mosaic_fov_width=mw, mosaic_fov_height=mh)
        values = dict(
            DEFAULT_LOCATION=site, DEFAULT_LOCATION_ID=loc,
            LATITUDE=lat, LONGITUDE=lon, TIMEZONE=site['timezone'], ELEVATION=elev,
            OBSERVER=Observer(lat, lon, elev), BORTLE_INDEX=site['bortle_index'],
            MIN_ALT=site['min_altitude'], MAX_ALT=site['max_altitude'],
            MIN_AZ=site['min_azimuth'], MAX_AZ=site['max_azimuth'],
            TWILIGHT_TYPE=twilight, VISIBILITY_LIST_THRESHOLD_HOURS=threshold,
            DEFAULT_SCOPE_CONFIG=optics, DEFAULT_SCOPE_ID=scope, PIXEL_SIZE=inst['pixel_size_um'],
            FOCAL_LENGTH=inst['focal_length_mm'], APERTURE=inst['aperture_mm'],
            SCOPE_NAME=inst['name'], SCOPE_FOV_WIDTH=width, SCOPE_FOV_HEIGHT=height,
            SCOPE_FOV_AREA=width * height, MOSAIC_FOV_WIDTH=mw, MOSAIC_FOV_HEIGHT=mh,
            MOSAIC_ENABLED=enabled, BALCONY=balcony, IMAGING=imaging,
            SINGLE_EXPOSURE=imaging['frame'] if imaging else settings.SINGLE_EXPOSURE)
        previous = {k:getattr(settings,k) for k in values}
        try:
            vars(settings).update(values)
            yield state['revision'], record
        finally:
            vars(settings).update(previous)
