"""Singularity library drafts only. No account, network or instrument operations."""
from datetime import date, datetime, time, timedelta, timezone
import math
from uuid import UUID, uuid4

from analysis.plan_export import PASSENGER
from astronomy.celestial import _solar_crossing, NoSolarEventError
from astronomy.time_utils import UTC, localize, timezone_for


_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
# Singularity renders a localized label, but parses the profile's filter as
# a case-sensitive enum. A successful cloud readback does not validate it.
FILTERS = {'astro': 'NONE', 'cls': 'CLS', 'dual': 'DUAL'}
FILTER_LABELS = {'astro': 'No filter', 'cls': 'CLS', 'dual': 'Dual'}


def filter_mode(value):
    """Classify for matching only. Never normalize a native binding on output."""
    if value is None:
        return 'astro'
    if not isinstance(value, str):
        return None
    key = ''.join(c for c in value.casefold() if c not in ' _-')
    return {'': 'astro', 'none': 'astro', 'nofilter': 'astro', 'nessunfiltro': 'astro',
            'pasdefiltre': 'astro', 'sansfiltre': 'astro', 'cls': 'cls',
            'dual': 'dual', 'dualband': 'dual'}.get(key)


def _number(value):
    return type(value) in (float, int) and math.isfinite(value)


def _uuid(value):
    if isinstance(value, str):
        try:
            return str(UUID(value))
        except ValueError:
            pass
    return None


def _stamp(ms):
    return (_EPOCH + timedelta(milliseconds=ms)).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def _instant(value):
    if isinstance(value, str):
        try:
            # Pythonista also runs Python versions predating fromisoformat's Z support.
            dt = datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
            if dt.tzinfo is not None:
                return dt.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            pass
    return None


def _night(evening, zone, latitude, longitude):
    """Whole minutes inside the iOS night, not the padded Android graph."""
    def noon(day):
        return localize(datetime.combine(day, time(12)), zone).astimezone(UTC)

    lat, lon = math.radians(latitude), math.radians(longitude)
    start = noon(evening)
    end = noon(evening + timedelta(days=1))
    try:
        dusk = _solar_crossing(start, end, lat, lon, -10., False, 'standard')
        dawn = _solar_crossing(dusk, end, lat, lon, -10., True, 'standard')
    except NoSolarEventError:
        raise ValueError('Nessuna notte Singularity con entrambe le soglie solari per data e osservatorio.') from None
    return math.ceil(dusk.timestamp()/60)*60000, math.floor(dawn.timestamp()/60)*60000


def _anchor(dusk, observatory, references):
    """Prefer a unique matching native night near twilight; never move target times."""
    times = set()
    for ref in references:
        if _uuid(ref.get('observatory')) != observatory:
            continue
        instant = _instant(ref.get('night_date'))
        if instant is not None:
            ms = round(instant.timestamp()*1000)
            # Reject other nights, midnight anchors and Android's 90-minute padding.
            if abs(ms-dusk) <= 120000:
                times.add(ms)
    return times.pop() if len(times) == 1 else dusk


def _bounds(block):
    # Same inward millisecond precision as the Passenger status comparison.
    return math.ceil(block['startUTC'] * 1000), math.floor(block['endUTC'] * 1000)


def manual_kind(block):
    """One native frame, one verified deep-sky class; no synthetic catalogue ID."""
    size = block.get('requestedDeg')
    if (not isinstance(size, (list, tuple)) or len(size) != 2 or not all(_number(v) for v in size)
            or not 0 < size[0] <= 2.3896 or not 0 < size[1] <= 1.7922):
        return None
    members = block.get('members')
    kinds = block.get('memberKinds') if members else [block.get('kind')]
    if not kinds or (members and len(kinds) != len(members)):
        return None
    def category(kind):
        if kind in ('open_cluster', 'globular_cluster', 'cluster'):
            return 'cluster'
        if kind == 'galaxy':
            return 'galaxy'
        if kind == 'nebula' or str(kind).endswith('_nebula'):
            return 'nebula'
    classes = {category(k) for k in kinds}
    return classes.pop() if len(classes) == 1 else None


def block_problem(block, ref, now_ms, allow_manual=False):
    """Local eligibility, before the user chooses the actual Orion observatory."""
    if block.get('panels') != 1 or block.get('crop') or block.get('rotationDeg'):
        return 'più pannelli, ritaglio o rotazione non supportati nella bozza standard'
    if (not _number(block.get('raDeg')) or not _number(block.get('decDeg'))
            or not 0 <= block['raDeg'] < 360 or not -90 <= block['decDeg'] <= 90):
        return 'coordinate non valide'
    if not all(_number(block.get(k)) for k in ('startUTC', 'endUTC')) or not _number(now_ms):
        return 'orario non valido'
    a, b = _bounds(block)
    if a <= now_ms:
        return 'inizio già trascorso'
    if b - a < 300000:
        return 'meno di 5 minuti dopo la conversione'
    window = block.get('windowUTC')
    if (not isinstance(window, (list, tuple)) or len(window) != 2 or not all(map(_number, window))
            or not window[0] <= block['startUTC'] < block['endUTC'] <= window[1]):
        return 'fuori dalla finestra di visibilità'
    if not _number(block.get('sunMaxEndpointDeg')) or block['sunMaxEndpointDeg'] > -9.5:
        return 'fuori dalla notte di Singularity'
    if ref is None:
        if not manual_kind(block):
            return 'nessun ID Vaonis e tipo o ingombro non verificabile per un campo manuale'
        if not allow_manual:
            return 'attiva «Target manuali» per questo campo senza ID Vaonis'
    elif block.get('members') or not isinstance(ref, dict) or not all(
            isinstance(ref.get(k), str) and ref[k].strip() for k in ('id', 'type')):
        return 'riferimento di catalogo Vaonis non valido'
    else:
        ra, de = ref.get('ra'), ref.get('de')
        if (not _number(ra) or not _number(de) or not 0 <= ra <= 360 or not -90 <= de <= 90
                or abs(math.remainder(block['raDeg'] - ra, 360)) > 1e-6
                or abs(block['decDeg'] - de) > 1e-6):
            return 'centro non corrispondente al catalogo Vaonis'
    return ''


def classify(plan, refs, now_ms, allow_manual, observatory=None):
    """Same test for filtering and preview; the profile can refine the sunset limits."""
    dusk = dawn = None
    if observatory:
        dusk, dawn = _night(date.fromisoformat(plan['evening']), timezone_for(plan['timezone']),
                            observatory['latitude'], observatory['longitude'])
    issues = {}
    previous, end = plan['nightUTC']
    for block in plan['blocks']:
        issue = block_problem(block, refs.get(block['id']), now_ms, allow_manual)
        minimum = (plan.get('deep') or {}).get('minMinutes', 0)
        if not issue and block['endUTC']-block['startUTC'] + 1e-6 < minimum * 60:
            issue = f'integrazione inferiore a {minimum} minuti'
        if not issue:
            a, b = _bounds(block)
            if dusk is not None and not dusk <= a < b <= dawn:
                issue = 'fuori dalla notte dell’osservatorio Singularity'
            elif block['startUTC'] + 1e-6 < previous + plan['overhead'] or block['endUTC'] > end:
                issue = 'orari o preparazione incompatibili con la notte calcolata'
        if issue:
            issues[block['id']] = f"#{block['id']} · {block['name']}: {issue}"
        else:
            previous = block['endUTC']
    return dusk, issues


def make_draft(plan, refs, site, name, profile_id, observatory, *, now_ms, manuals=None,
               instrument=None, references=(), resumable=False, binding=None):
    """Build one generic or instrument-linked Orion draft, or reject it in full."""
    if plan['scope'] != PASSENGER or plan['mount'] != 'altaz' or not plan['blocks']:
        raise ValueError('Scegli almeno un blocco del Vespera Passengers in Alt/Az.')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Inserisci il nome del piano.')
    if resumable and not instrument:
        raise ValueError('La ripresa multi-notte richiede Advanced observation.')
    if instrument and plan['filter'] not in FILTERS:
        raise ValueError('Filtro non supportato per il Passenger.')
    if binding is not None and (not instrument or binding.get('instrument') != instrument
                                or filter_mode(binding.get('filter')) != plan['filter']):
        raise ValueError('Il piano di riferimento non corrisponde al Passenger o al filtro di Setup.')
    if binding is not None and binding.get('filter') not in (None, FILTERS[plan['filter']]):
        raise ValueError('Codice filtro del riferimento non compatibile. Usa il codice standard.')
    if (type(profile_id) is not int or profile_id <= 0 or not isinstance(observatory, dict)
            or type(observatory.get('profile')) is not int or observatory['profile'] != profile_id):
        raise ValueError('Osservatorio e profilo Singularity non corrispondono.')
    oid = _uuid(observatory.get('id'))
    label = observatory.get('name')
    if not oid or not isinstance(label, str) or not label.strip():
        raise ValueError('ID o nome dell’osservatorio Singularity mancante o non valido.')
    lat, lon = observatory.get('latitude'), observatory.get('longitude')
    for x, y in (site[:2], (lat, lon)):
        if not (_number(x) and _number(y) and -90 <= x <= 90 and -180 <= y <= 180):
            raise ValueError('Coordinate dell’osservatorio non valide.')
    gain, frame = plan['gain'], plan['frame']
    if gain is not None and not (type(gain) is int and 1 <= gain <= 27
                                 and _number(frame) and 1 <= frame <= 15 and int(frame) == frame):
        raise ValueError('Impostazioni manuali: posa intera 1–15 s e gain 1–27 dB.')
    dusk, issues = classify(plan, refs, now_ms, bool(manuals), observatory)
    if issues:
        raise ValueError('Blocchi da rivedere:\n' + '\n'.join(issues.values()))
    pid = str(uuid4())
    targets = []
    for block in plan['blocks']:
        ref = refs.get(block['id'])
        manual = (manuals or {}).get(block['id'])
        a, b = _bounds(block)
        row = dict(plan=pid, resumable=resumable, start_date=_stamp(a), end_date=_stamp(b))
        if ref is None:
            if (not manual or not _uuid(manual.get('id')) or manual.get('profile') != profile_id
                    or manual.get('object_type') != manual_kind(block)
                    or not same_center(manual, block['raDeg'], block['decDeg'])):
                raise ValueError(f"#{block['id']} · {block['name']}: target manuale incoerente.")
            row['manual_target'] = manual['id']
        else:
            row.update(object=ref['id'], right_ascension=block['raDeg'], declination=block['decDeg'])
        if gain is not None:
            row.update(gain=gain * 10, exposure=int(frame) * 1000000)
        targets.append(row)
    draft = dict(id=pid, profile=profile_id, name=name, version=str(uuid4()),
                 night_date=_stamp(_anchor(dusk, oid, references)), observatory=oid,
                 observatory_name=label, targets=targets)
    if instrument:
        draft['instrument'] = instrument
        if binding is None:
            draft['filter'] = FILTERS[plan['filter']]
        elif 'filter' in binding:
            draft['filter'] = binding['filter']
    return draft


def same_center(item, ra, de):
    # Allow binary32 round-trip, not a match by proximity to another field.
    return (_number(item.get('ra')) and _number(item.get('de'))
            and abs(math.remainder(item['ra']-ra, 360)) <= 0.00002
            and abs(item['de']-de) <= 0.00002)


def _matches(key, expected, actual):
    if key in ('id', 'version', 'observatory', 'plan') or (key == 'manual_target' and expected):
        value = _uuid(expected)
        return value is not None and value == _uuid(actual)
    if key in ('night_date', 'start_date', 'end_date'):
        value = _instant(expected)
        return value is not None and value == _instant(actual)
    if key in ('right_ascension', 'declination') and expected is not None:
        # Android stores the centre as binary32 even when the JSON has more digits.
        return _number(actual) and math.isclose(expected, actual, rel_tol=0, abs_tol=0.00002)
    if key == 'resumable' and actual is None:
        return expected is False
    if type(expected) is int:
        return _number(actual) and expected == actual
    return type(expected) is type(actual) and expected == actual


def check_draft(expected, actual):
    """Compare one plan read back from the library, excluding server-owned metadata."""
    if not isinstance(actual, dict):
        return ['Piano Singularity assente o non leggibile.']
    header = ('id', 'profile', 'name', 'version', 'observatory', 'observatory_name',
              'night_date', 'instrument', 'filter')
    issues = [key for key in header if not _matches(key, expected.get(key), actual.get(key))]
    if expected.get('instrument') and ('filter' in expected) != ('filter' in actual) and 'filter' not in issues:
        issues.append('filter')
    rows = actual.get('targets')
    if not isinstance(rows, list) or len(rows) != len(expected['targets']):
        return issues + ['numero di blocchi']
    if not all(isinstance(row, dict) and _instant(row.get('start_date')) for row in rows):
        return issues + ['blocco o start_date non valido']
    # The app sorts by start time before sending. A list reordered in transit is equivalent.
    rows = sorted(rows, key=lambda row: _instant(row['start_date']))
    fields = ('plan', 'object', 'start_date', 'end_date', 'right_ascension', 'declination',
              'gain', 'exposure', 'resumable', 'manual_target', 'store', 'mosaic_width',
              'mosaic_height', 'rotation', 'target_name', 'object_type')
    for i, (wanted, received) in enumerate(zip(expected['targets'], rows), 1):
        for key in fields:
            if not _matches(key, wanted.get(key), received.get(key)):
                issues.append(f'#{i} · {key}')
    return issues
