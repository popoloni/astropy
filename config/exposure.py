"""Portable observing-site and camera preferences. No device control."""
import math

# Approximate moonless zenith brightness, never a measured Bortle conversion.
ZENITH = (22.0, 21.9, 21.7, 21.1, 20.0, 19.2, 18.7, 18.1, 17.5)
GENERAL = dict(snr=5, spectrum='auto')
CAMERA = dict(filter='astro', gain=None, readNoise=None, dark=.05, throughput=.32)


def hardware(key):
    """Offer only relevant filters and a conservative DSO gain range."""
    if key.startswith('vespera'):
        return dict(filters=dict(astro='Broadband', cls='CLS · light pollution',
                                 dual='Dual band · Hα + O III (12 + 12 nm)'),
                    limits=[1, 27], reference=20, gainUnit='dB', default='Default · 20 dB reference')
    if key.startswith('seestar'):
        gain = 80 if key == 'seestar_s50' else 200
        return dict(filters=dict(astro='UV/IR cut', dual='LP · Hα + O III (20 + 30 nm)'),
                    limits=None, reference=gain, gainUnit='', default=f'Fixed · {gain}')
    filters = {'astro':'Astro', 'vis':'VIS'}
    if key == 'dwarf_mini':
        del filters['vis']
    if key != 'dwarf_2':
        filters['dual'] = 'Duo-Band HO · Hα + O III (15 + 30 nm)'
    return dict(filters=filters, limits=[40, 240 if key == 'dwarf_mini' else 80],
                reference=60, gainUnit='', default='Auto · 60 reference')


def _number(val, low, high, label, integer=False):
    if (type(val) in (float, int) and low <= val <= high and
            (not integer or int(val) == val)):
        return int(val) if integer else float(val)
    raise ValueError(f'{label} must be {"an integer " if integer else ""}between {low} and {high}.')


def _site(site, values):
    b = _number(values.get('bortle', site['bortle_index']), 1, 9, 'Bortle', True)
    sqm = values.get('sqm')
    return dict(bortle=b, sqm=None if sqm is None else _number(sqm, 12, 23, 'Moonless SQM'))


def _camera(key, values):
    cam = {**CAMERA, **values}
    hw = hardware(key)
    if cam['filter'] not in hw['filters']:
        raise ValueError('Choose a filter for the selected telescope.')
    if cam['gain'] is not None:
        if not hw['limits']:
            raise ValueError('Gain is fixed on this telescope.')
        cam['gain'] = _number(cam['gain'], *hw['limits'], 'Manual gain', integer=True)
    if cam['readNoise'] is not None:
        cam['readNoise'] = _number(cam['readNoise'], .1, 30, 'Read noise')
    cam['dark'] = _number(cam['dark'], 0, 50, 'Dark current')
    cam['throughput'] = _number(cam['throughput'], .001, 1, 'Efficiency')
    return {k:cam[k] for k in CAMERA}


def _general(values):
    snr = _number(values.get('snr', GENERAL['snr']), 1, 100, 'SNR')
    spectrum = values.get('spectrum', 'auto')
    if spectrum not in ('auto', 'line', 'continuum'):
        raise ValueError('Choose a source spectrum.')
    return dict(snr=snr, spectrum=spectrum)


def preferences(state, sites, scopes):
    return dict(revision=state['revision'], zenith=ZENITH,
                sites={k:_site(site, state.get('sites', {}).get(k, {})) for k,site in sites.items()},
                cameras={k:_camera(k, state.get('cameras', {}).get(k, {})) for k in scopes},
                hardware={k:hardware(k) for k in scopes},
                general=_general(state.get('general', {})))


def apply_preferences(state, sites, scopes, changes):
    """A single revision covers all edited sites, instruments and common goals."""
    for name in ('sites', 'cameras', 'general'):
        if not isinstance(changes.get(name, {}), dict):
            raise ValueError('Invalid exposure settings.')
    for key, values in changes.get('sites', {}).items():
        if key not in sites or not isinstance(values, dict):
            raise ValueError('Unknown observing site.')
        saved = state.setdefault('sites', {})
        saved[key] = _site(sites[key], {**saved.get(key, {}), **values})
    for key, values in changes.get('cameras', {}).items():
        if key not in scopes or not isinstance(values, dict):
            raise ValueError('Unknown camera.')
        saved = state.setdefault('cameras', {})
        old = saved.get(key, {})
        if values.get('gain', old.get('gain')) != old.get('gain'):
            old = dict(old, readNoise=None)  # calibration belongs to a gain
        saved[key] = _camera(key, {**old, **values})
    if 'general' in changes:
        state['general'] = _general({**state.get('general', {}), **changes['general']})


def resolve(state, loc, site, key):
    """Resolve physical inputs for a single immutable planning pass."""
    obs = _site(site, state.get('sites', {}).get(loc, {}))
    general = _general(state.get('general', {}))
    cam = _camera(key, state.get('cameras', {}).get(key, {}))
    hw = hardware(key)
    gain = cam['gain']
    label = hw['default'] if gain is None else f"{gain} {hw['gainUnit']}".strip()
    # Illustrative input-referred noise only. The DWARF dial is NOT in dB.
    # A measured noise at this gain supersedes the whole model.
    if gain is None:
        ratio = 1.
    elif hw['gainUnit'] == 'dB':
        ratio = 10 ** ((gain - hw['reference']) / 20)
    else:
        ratio = gain / hw['reference']
    noise = cam['readNoise']
    return dict(**general, **cam, bortle=obs['bortle'], measured=obs['sqm'] is not None,
                sqm=obs['sqm'] if obs['sqm'] is not None else ZENITH[obs['bortle']-1],
                filterLabel=hw['filters'][cam['filter']], gainLabel=label,
                calibrated=noise is not None, reference=hw['reference'],
                bandNm={'astro':260, 'cls':140, 'vis':220,
                        'dual':24 if key.startswith('vespera') else 50 if key.startswith('seestar') else 45}[cam['filter']]) | {
                    'readNoise':noise if noise is not None else math.hypot(.9, 1.2/ratio)}
