"""Portable night snapshots. Call freeze only inside session.selection."""
import math
from astronomy.celestial import calculate_sun_position
from astronomy.time_utils import as_utc, utc_to_local
from config import settings

VERSION = '1.5.0-beta.1'
SCHEMA = 'astroscope.night/1'
MINI = 'dwarf_mini'
PASSENGER = 'vespera_passenger'
SHUTTER = dict(zip((1, 1.3, 1.6, 2, 2.5, 3.2, 4, 5, 6, 8, 10, 13, 15, 30, 45, 60, 90, 120, 180),
                   (120, 123, 126, 129, 132, 135, 138, 141, 144, 147, 150, 153, 156, 159, 160, 162, 163, 165, 168)))
FILTERS = {'astro': (1, 'Astro'), 'dual': (2, 'Duo-Band')}


def _block(index, a, b, obj):
    a, b = as_utc(a), as_utc(b)
    windows = [(as_utc(x), as_utc(y)) for x, y in obj.visibility_periods]
    window = next(([x.timestamp(), y.timestamp()] for x, y in windows if x <= a < b <= y), None)
    imaging = getattr(obj, 'imaging', {}) or {}
    grid = imaging.get('grid', {})
    field = list(imaging.get('field') or [settings.SCOPE_FOV_WIDTH, settings.SCOPE_FOV_HEIGHT])
    return dict(id=index, name=obj.name, kind=str(obj.object_type or 'Unknown'),
                catalogId=getattr(obj, 'catalog_id', None),
                members=[o.name for o in getattr(obj, 'objects', ())],
                raDeg=math.degrees(obj.ra) % 360, decDeg=math.degrees(obj.dec),
                startUTC=a.timestamp(), endUTC=b.timestamp(), windowUTC=window,
                local=[utc_to_local(t).isoformat(timespec='seconds') for t in (a, b)],
                sunMaxEndpointDeg=max(calculate_sun_position(t)[0] for t in (a, b)),
                fieldDeg=field, requestedDeg=grid.get('target'), rotationDeg=None,
                crop=bool(imaging.get('crop')), panels=grid.get('panels', 1))


def freeze(plan, revision):
    opts = settings.IMAGING
    camera = opts['exposure']
    scope = settings.DEFAULT_SCOPE_ID
    site = settings.DEFAULT_LOCATION
    header = dict(schema=SCHEMA, version=VERSION, revision=revision,
                  evening=plan.evening.isoformat(), timezone=settings.TIMEZONE,
                  site=settings.DEFAULT_LOCATION_ID, position=site['position'], balcony=site['balcony'],
                  scope=scope, mount=opts['mount'], epoch='J2000', twilight=settings.TWILIGHT_TYPE,
                  frame=opts['frame'], overhead=opts['overhead'], filter=camera['filter'],
                  gain=camera['gain'], gainUnit='dB' if scope == PASSENGER else 'dial',
                  nightUTC=[as_utc(t).timestamp() for t in (plan.start, plan.end)])
    return {mode.value: dict(header, strategy=mode.value,
                             blocks=[_block(i, *slot) for i, slot in enumerate(slots, 1)])
            for mode, slots in plan.schedules.items()}


def review(plan):
    """Report differences, never silently change bookings or gain."""
    mini = plan['scope'] == MINI
    frame, gain = plan['frame'], plan['gain']
    previous = plan['nightUTC'][0]
    rows = []
    for b in plan['blocks']:
        a, z = b['startUTC'], b['endUTC']
        seconds = round(z-a, 6)
        issues = []
        if not b['windowUTC'] or z > plan['nightUTC'][1]:
            issues.append('Outside clear window')
        if a + 0.000001 < previous + plan['overhead']:
            issues.append('Insufficient setup gap')
        previous = z
        if seconds < (600 if mini else 300):
            issues.append('Under 10 min' if mini else 'Under 5 min in editor')
        if b['crop']:
            issues.append('Check native crop')
        if b['members'] or b['panels'] != 1:
            issues.append('Check mosaic framing manually')
        if mini:
            if frame not in SHUTTER or frame > (15 if plan['mount'] == 'altaz' else 180):
                issues.append('Unsupported shutter')
            if gain not in range(40, 241, 10):
                issues.append('Choose manual gain 40–240, step 10')
            if plan['filter'] not in FILTERS:
                issues.append('Unsupported filter')
            if plan['mount'] != 'altaz':
                issues.append('EQ: assisted transfer only')
            # Send integral seconds inside the window, not a rounded extension.
            if math.floor(z) - math.ceil(a) < 600:
                if seconds >= 600:
                    issues.append('Under 10 min after conversion')
        else:
            if b['sunMaxEndpointDeg'] > -9.5:
                issues.append('Check twilight in Singularity')
            w, h = b['fieldDeg']
            if w*h > 2.3896*1.7922*4:
                issues.append('Exceeds Passengers mosaic area')
            if not (1 <= frame <= 15 and int(frame) == frame):
                issues.append('Check exposure in Expert Mode')
            if gain is None:
                issues.append('Camera defaults: verify exposure and gain together')
        rows.append(dict(b, seconds=seconds, issues=issues))
    return rows


def sexagesimal(degrees, ra=False):
    n = round(abs(degrees) * (240 if ra else 3600))
    if ra:
        n %= 86400
    sign = '' if ra else ('-' if degrees < 0 else '+')
    return f'{sign}{n//3600:02}:{n//60%60:02}:{n%60:02}'


def sheet(plan):
    gain = 'Auto' if plan['gain'] is None else f"{plan['gain']} {plan['gainUnit']}"
    lines = [f"{plan['evening']} · {plan['timezone']} · {plan['strategy']}",
             f"{plan['site']} / {plan['balcony']} / {plan['position']}",
             f"{plan['scope']} · {plan['mount']} · {plan['filter']} · {plan['frame']:g} s · Gain {gain}",
             f"Setup {plan['overhead']:g} s already reserved · J2000 · RA h:m:s / Dec d:m:s"]
    for row in review(plan):
        lines.extend(['', f"{row['id']}. {row['name']} · {row['seconds']:g} s",
                      ' → '.join(row['local']),
                      f"{sexagesimal(row['raDeg'], True)}  {sexagesimal(row['decDeg'])}",
                      f"Field {row['fieldDeg'][0]:g}° × {row['fieldDeg'][1]:g}° · {row['panels']} panel(s)"])
        if row['members']:
            lines.append(', '.join(row['members']))
        if row['issues']:
            lines.append('⚠ ' + '; '.join(row['issues']))
    return '\n'.join(lines)
