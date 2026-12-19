"""Portable observing sites, balconies and tripod positions.

The catalogue overlays config.json. Each location owns its sky brightness and
a tree of named viewpoints. Position IDs are unique *within a location*, so
renaming a balcony or moving through the menus never reassigns an exposure.
The caller holds the session lock, checks the revision and commits one file.
"""
from copy import deepcopy
from datetime import date, datetime
import re
import secrets
import unicodedata

from config import exposure, settings

BUILT_INS = frozenset(('milano', 'lozio', 'cavriglia'))
FORMAT = 'AstroScope.observatory'
LIMITS = dict(min_altitude=0, max_altitude=90, min_azimuth=0, max_azimuth=360)
DEFAULT_BALCONIES = [{'id': 'main', 'name': 'Main balcony',
                      'positions': [{'id': 'main', 'name': 'Main position'}]}]


def record_key(location, scope, mount, position='main'):
    """Keep 1.4.1 keys for the original viewpoint, even after renaming it."""
    parts = [location, scope, mount]
    if position != 'main':
        parts.append(position)
    return '/'.join(parts)


def position_id(site, requested=None):
    """Only omitted positions fall back. Never redirect a stale explicit write."""
    if requested is None:
        return site['balconies'][0]['positions'][0]['id']
    if not any(requested == p['id'] for b in site['balconies'] for p in b['positions']):
        raise ValueError('This tripod position is unavailable. Select it again.')
    return requested


def directory(state, base_sites):
    """Return a detached snapshot. A null override hides a deleted custom config entry."""
    saved = state.get('observatories', {})
    if not isinstance(saved, dict):
        raise ValueError('Check the observatories in observatory.json.')
    result = {}
    home = settings.CONFIG.get('ios', {}).get('default_location')
    # get_default_location() uses the first entry if no explicit default exists.
    fallback = None if any(s.get('default') for s in base_sites.values()) else next(iter(base_sites), None)
    for key in dict.fromkeys((*base_sites, *saved)):
        base = base_sites.get(key, {})
        protected = key in BUILT_INS or key in (home, fallback) or bool(base.get('default'))
        data = saved.get(key, {})
        if data is None:
            if not protected:
                continue
            data = {}
        if not isinstance(data, dict):
            raise ValueError('Check the observing site in observatory.json.')
        site = deepcopy({**LIMITS, 'elevation': 0, 'balconies': DEFAULT_BALCONIES,
                         **base, **data, 'protected': protected})
        sky = exposure._site(site, state.get('sites', {}).get(key, {}))
        site.update(bortle_index=sky['bortle'], sqm=sky['sqm'])
        result[key] = site
    return result


def _check(condition, message='Invalid observatory file. Export a fresh copy.'):
    if not condition:
        raise ValueError(message)


def _mapping(data):
    _check(isinstance(data, dict))
    return data


def _list(rows):
    _check(isinstance(rows, list))
    return rows


def _text(value, maximum, blank=False):
    _check(isinstance(value, str) and len(value) <= maximum and (blank or value.strip()),
           f'Expected text up to {maximum} characters.')
    _check(not any(0xd800 <= ord(c) <= 0xdfff for c in value), 'Invalid text encoding.')
    return value


def _name(value):
    _check(isinstance(value, str), 'Enter a name.')
    name = unicodedata.normalize('NFC', ' '.join(value.split()))
    _check(1 <= len(name) <= 64 and name.isprintable(), 'Use a name of 1–64 visible characters.')
    return name


def _unused(value, others, auto=False):
    name = _name(value)
    names = {unicodedata.normalize('NFC', ' '.join(row['name'].split())).casefold()
             for row in others}
    if name.casefold() not in names:
        return name
    _check(auto, 'That name is already in use. Choose a different name.')
    n = 2
    while True:
        suffix = ' (' + str(n) + ')'
        candidate = name[:64-len(suffix)].rstrip() + suffix
        if candidate.casefold() not in names:
            return candidate
        n += 1


def _unique_id(prefix, used):
    while True:
        key = prefix + secrets.token_hex(8)
        if key not in used:
            return key


def _site_values(values):
    from astronomy.time_utils import timezone_for
    zone = values.get('timezone')
    _check(isinstance(zone, str) and len(zone) <= 128 and
           zone not in ('localtime', 'posixrules', 'Factory') and
           not zone.startswith(('posix/', 'right/')) and
           re.fullmatch(r'[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*', zone),
           'Enter a time zone such as Europe/Rome.')
    try:
        timezone_for(zone)
    except (ValueError, KeyError, OSError, RuntimeError):
        raise ValueError('Unknown time zone. Use an IANA name such as Europe/Rome.') from None
    return dict(name=_name(values.get('name')), timezone=zone,
                latitude=exposure._number(values.get('latitude'), -90, 90, 'Latitude'),
                longitude=exposure._number(values.get('longitude'), -180, 180, 'Longitude'),
                elevation=exposure._number(values.get('elevation', 0), -500, 9000, 'Elevation'),
                bortle_index=exposure._number(values.get('bortle_index'), 1, 9, 'Bortle', True))


def _position_ids(site):
    return {p['id'] for b in site['balconies'] for p in b['positions']}


def _item(rows, key):
    for row in rows:
        if row['id'] == key:
            return row
    raise ValueError('This balcony or position is unavailable. Select it again.')


def _records(setups, location):
    """Match the whole site ID, including old manually configured IDs with common prefixes."""
    for key, data in setups.items():
        if key.startswith(location + '/'):
            parts = key[len(location) + 1:].split('/')
            _check(len(parts) in (2, 3), 'Check this site’s saved telescope profiles.')
            yield key, parts[0], parts[1], parts[2] if len(parts) == 3 else 'main', data


def _copy_rigs(setups, source, destination, positions):
    # A duplicate is a starting point for a new view. Actual observations stay
    # attached to the original, otherwise the plan would credit the frames twice.
    for _, scope, mount, pos, data in list(_records(setups, source)):
        if pos in positions:
            copied = {k: deepcopy(v) for k, v in data.items()
                      if k not in ('previous', 'log', 'observations')}
            if copied:
                setups[record_key(destination, scope, mount, positions[pos])] = copied


def _edit_child(site, location, setups, body, values):
    action, kind = body['action'], body['kind']
    balconies = site['balconies']
    if kind == 'balcony':
        rows = balconies
    else:
        rows = _item(balconies, body.get('balcony'))['positions']
    old = None if action == 'create' else _item(rows, body.get(kind))
    if action == 'delete':
        _check(len(rows) > 1, f'Keep at least one {kind}.')
        removed = {p['id'] for p in old['positions']} if kind == 'balcony' else {old['id']}
        for key, _, _, pos, _ in list(_records(setups, location)):
            if pos in removed:
                del setups[key]
        rows.remove(old)
        return rows[0]['positions'][0]['id'] if kind == 'balcony' else rows[0]['id']
    name = _unused(values.get('name'), (r for r in rows if action != 'edit' or r is not old))
    if action == 'edit':
        old['name'] = name
        if kind == 'position':
            return old['id']
        requested = body.get('position')
        return requested if any(p['id'] == requested for p in old['positions']) else old['positions'][0]['id']

    used = _position_ids(site)
    copies = {}

    def add_position(label, source=None):
        key = _unique_id('p_', used)
        used.add(key)
        if source is not None:
            copies[source['id']] = key
        return dict(id=key, name=label)

    if kind == 'balcony':
        positions = ([add_position(p['name'], p) for p in old['positions']] if old
                     else [add_position('Main position')])
        rows.append(dict(id=_unique_id('b_', {r['id'] for r in rows}), name=name, positions=positions))
        result = positions[0]['id']
    else:
        rows.append(add_position(name, old))
        result = rows[-1]['id']
    if copies:
        _copy_rigs(setups, location, location, copies)
    return result


def _portable(site):
    """Whitelist the fields that can be saved or exchanged. Never export protection flags."""
    return deepcopy({k: site[k] for k in ('name', 'latitude', 'longitude', 'elevation',
                                         'timezone', 'bortle_index', 'balconies', *LIMITS)})


def export_site(state, base_sites, scopes, location):
    site = directory(state, base_sites).get(location)
    _check(site, 'Choose an existing location.')
    rows = [dict(scope=scope, mount=mount, position=pos, data=deepcopy(data))
            for _, scope, mount, pos, data in _records(state['setups'], location)]
    return dict(format=FORMAT, version=1, site=_portable(site),
                sky=dict(bortle=site['bortle_index'], sqm=site['sqm']), setups=rows)


def mutate(state, base_sites, scopes, body):
    """Stage an edit and publish it to the caller only if the entire operation succeeds."""
    sites = directory(state, base_sites)
    action, kind = _mapping(body).get('action'), body.get('kind')
    _check(kind in ('site', 'balcony', 'position'), 'Choose a location, balcony or position.')
    _check(action in ('create', 'duplicate', 'edit', 'delete') or
           (action == 'import' and kind == 'site'), 'Unknown observatory action.')
    values = _mapping(body.get('values', {}))
    source = body.get('location')
    existing = kind != 'site' or action not in ('create', 'import')
    if existing:
        _check(isinstance(source, str) and source in sites, 'Choose an existing location.')
    # The directory is detached. Rig changes only replace entire records, so
    # shallow copies avoid cloning unrelated logs on a phone.
    saved = state.get('observatories', {}).copy()
    skies = state.get('sites', {}).copy()
    setups = state['setups'].copy()
    location = source
    if kind == 'site' and action in ('create', 'import', 'duplicate'):
        used = set(sites) | set(saved) | {k.split('/')[0] for k in setups}
        location = _unique_id('s_', used)
        if action == 'import':
            site = _import(body.get('profile'), location, scopes, setups)
            site['name'] = _unused(site['name'], sites.values(), auto=True)
        elif action == 'create':
            site = dict(**LIMITS, **_site_values(values), sqm=None, balconies=deepcopy(DEFAULT_BALCONIES))
            site['name'] = _unused(site['name'], sites.values())
        else:
            site = sites[source]
            site['name'] = _unused(values.get('name'), sites.values())
            _copy_rigs(setups, source, location, {key: key for key in _position_ids(site)})
        position = position_id(site)
    elif kind != 'site':
        site = sites[source]
        position = _edit_child(site, source, setups, body, values)
    elif action == 'delete':
        _check(not sites[source]['protected'], 'Default locations cannot be deleted.')
        _check(len(sites) > 1, 'Keep at least one location.')
        if source in base_sites:
            saved[source] = None
        else:
            saved.pop(source, None)
        skies.pop(source, None)
        for key, *_ in list(_records(setups, source)):
            del setups[key]
        del sites[source]
        location = 'milano' if 'milano' in sites else next(iter(sites))
        position = position_id(sites[location])
        site = None
    else:
        site = sites[source]
        site.update(_site_values({**site, **values}))
        site['name'] = _unused(site['name'], (v for k, v in sites.items() if k != source))
        position = position_id(site, body.get('position'))
    if site:
        saved[location] = _portable(site)
        skies[location] = dict(bortle=site['bortle_index'], sqm=site['sqm'])
    state.update(observatories=saved, sites=skies, setups=setups)
    return dict(location=location, position=position)


def _fields(row, names, exact=True):
    allowed = set(names.split())
    keys = set(_mapping(row))
    _check(keys == allowed if exact else keys <= allowed)
    return row


def _children(rows, positions=None):
    """IDs in a backup identify children only, never a destination location."""
    _check(_list(rows), 'Each location needs a balcony and each balcony needs a position.')
    balcony_level = positions is None
    ids, names = set(), set()
    if balcony_level:
        positions = set()
    result = []
    for row in rows:
        _fields(row, 'id name positions' if balcony_level else 'id name')
        key = row['id']
        pattern = r'main|b_[a-f0-9]{16}' if balcony_level else r'main|p_[a-f0-9]{16}'
        _check(isinstance(key, str) and re.fullmatch(pattern, key)
               and key not in ids, 'Invalid or duplicate balcony or position ID.')
        ids.add(key)
        name = _name(row['name'])
        _check(name.casefold() not in names, 'Duplicate name in the imported observatory.')
        names.add(name.casefold())
        entry = dict(name=name, id=key)
        if balcony_level:
            entry['positions'] = _children(row['positions'], positions)
        else:
            _check(key not in positions, 'Repeated tripod position ID.')
            positions.add(key)
        result.append(entry)
    return result


def _geometry(profile, site, instrument, mount):
    from astronomy.balcony import Balcony
    _fields(profile, 'mode limits margin roll blocks mask heading depth movement top bottom '
            'left right topDepth bottomDepth leftDepth rightDepth', exact=False)
    _check('mode' in profile)
    for k in profile.keys() - {'mode', 'blocks', 'mask', 'limits'}:
        exposure._number(profile[k], -100000, 100000, 'Geometry')
    # Retain secondary geometry tabs, but never let an unvalidated outline
    # reach the editor when another geometry mode was active during export.
    parsed = Balcony(profile, site, instrument, mount).profile
    if profile['mode'] != 'rect' and 'limits' in profile:
        Balcony(dict(profile, mode='rect'), site, instrument, mount)
    if profile['mode'] != 'mask' and profile.get('mask', []) != []:
        parsed['mask'] = Balcony(dict(profile, mode='mask'), site, instrument, mount).profile['mask']
    return {key: parsed[key] for key in profile}


def _log_entry(entry, scope):
    _fields(entry, 'name date seconds filter', exact=False)
    _text(entry.get('name'), 1024)
    d = _text(entry.get('date'), 10)
    _check(date.fromisoformat(d).isoformat() == d, 'Invalid logbook date.')
    _check(exposure._number(entry.get('seconds'), 0, 86400, 'Accepted integration') > 0)
    _check(entry.get('filter', 'astro') in tuple(exposure.hardware(scope)['filters']),
           'Unsupported logbook filter.')


def _observation(entry):
    _fields(entry, 'name time edge kind alt az predicted status reason note')
    _text(entry['name'], 1024)
    _text(entry['note'], 250, blank=True)
    _text(entry['reason'], 256, blank=True)
    _check(datetime.fromisoformat(_text(entry['time'], 64)).tzinfo is not None,
           'Edge checks need an observation time with a UTC offset.')
    _check(entry['edge'] in ('top', 'bottom', 'left', 'right', 'post') and
           entry['kind'] in ('centre', 'clip', 'clear', 'blocked') and
           entry['status'] in ('clear', 'partial', 'blocked'), 'Invalid edge check.')
    exposure._number(entry['alt'], -90, 90, 'Altitude')
    exposure._number(entry['az'], 0, 360, 'Azimuth')
    if entry['predicted'] is not None:
        exposure._number(entry['predicted'], 0, 90, 'Predicted altitude')


def _rig(data, site, instrument, scope, mount):
    _fields(data, 'profile previous log observations priorities surfaces frame overhead weights',
            exact=False)
    record = deepcopy(data)
    for field in ('profile', 'previous'):
        if field in record:
            record[field] = _geometry(record[field], site, instrument, mount)
    if 'frame' in record:
        maximum = instrument.get('exposure_limits', {}).get(mount) or instrument['max_exposure_sec']
        exposure._number(record['frame'], instrument.get('min_exposure_sec', .1), maximum,
                         'Seconds per frame')
    if 'overhead' in record:
        exposure._number(record['overhead'], 0, 3600, 'Setup seconds')
    if 'weights' in record:
        weights = _list(record['weights'])
        _check(len(weights) == 6 and sum(exposure._number(w, 0, 100, 'Weight') for w in weights),
               'Choose six weights with at least one positive value.')
    for field in ('priorities', 'surfaces'):
        for name, value in _mapping(record.get(field, {})).items():
            _text(name, 1024)
            if field == 'priorities':
                exposure._number(value, 1, 5, 'Priority', True)
            else:
                exposure._number(value, 8, 35, 'Surface brightness')
    for entry in _list(record.get('log', [])):
        _log_entry(entry, scope)
    for entry in _list(record.get('observations', [])):
        _observation(entry)
    return record


def _import(profile, location, scopes, setups):
    _fields(profile, 'format version site sky setups')
    _check(profile['format'] == FORMAT and type(profile['version']) is int
           and profile['version'] == 1, 'Unsupported observatory export format or version.')
    raw = _fields(profile['site'], 'name latitude longitude elevation timezone bortle_index '
                  'min_altitude max_altitude min_azimuth max_azimuth balconies')
    site = _site_values(raw)
    for key in LIMITS:
        site[key] = exposure._number(raw[key], 0, 90 if key.endswith('altitude') else 360, key)
    a, b = site['min_azimuth'], site['max_azimuth']
    _check(site['min_altitude'] < site['max_altitude'] and ((b-a) % 360 or b-a == 360),
           'Check the altitude and azimuth limits.')
    sky = exposure._site(site, _fields(profile['sky'], 'bortle sqm'))
    _check(sky['bortle'] == site['bortle_index'], 'Inconsistent Bortle values.')
    site.update(sqm=sky['sqm'], balconies=_children(raw['balconies']))
    positions = _position_ids(site)
    for row in _list(profile['setups']):
        _fields(row, 'scope mount position data')
        scope, mount, pos = row['scope'], row['mount'], row['position']
        _check(isinstance(pos, str) and pos in positions, 'Missing tripod position.')
        _check(isinstance(scope, str) and scope in scopes and mount in scopes[scope]['mounts'],
               'Unsupported telescope or mount.')
        key = record_key(location, scope, mount, pos)
        _check(key not in setups, 'Duplicate telescope profile for a position.')
        setups[key] = _rig(row['data'], site, scopes[scope], scope, mount)
    return site
