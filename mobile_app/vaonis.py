"""Passenger: parse status independently of planning. No control/session commands."""
from datetime import datetime, timezone
import json
import math
import re
import time

from astronomy.time_utils import timezone_for

WAIT = 'WAITING_UNTIL_START'
STATES = {WAIT, 'AUTO_INIT', 'WAITING_FOR_OBSERVATION_START', 'WAITING_FOR_RETRY',
          'OBSERVATION', 'FINISHED'}
INTERRUPTED = 'OPERATION.USER_INTERRUPTION'
FILTERS = {'NONE', 'CLS', 'DUAL', 'DUST', 'SOLAR', 'IR'}
MIN_TEST_DELAY_MS = 3600000


def unpack(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (ValueError, RecursionError):
            return None
    return value


def milliseconds(value):
    return type(value) is int and 10**12 <= value < 10**13


def label(value, fallback='?'):
    return value if isinstance(value, str) and re.fullmatch(r'[\w .+/-]{1,60}', value) else fallback


def wifi_name(telescope_id, model):
    """StellinaStatus.wifiName(): the filter is never part of the SSID."""
    if not isinstance(telescope_id, str):
        return None
    parts = telescope_id.split('-')
    if model != 'stellina' and len(parts) == 2 and len(parts[1]) > 6:
        return parts[0] + '-' + parts[1][-6:]
    return telescope_id


def passenger_wifi(value):
    """Only expose public Vespera Wi-Fi names, not an arbitrary identifier."""
    name = wifi_name(value, 'vespera1ed')
    return name if name and re.fullmatch(r'vespera(?:1ed)?-[a-z0-9]{6}', name, re.I) else None


def stamp(ms, zone):
    if not milliseconds(ms):
        return '?'
    instant = datetime.fromtimestamp(ms // 1000, zone)
    return instant.strftime('%d/%m/%Y %H:%M:%S') + (f'.{ms % 1000:03d}' if ms % 1000 else '') + instant.strftime(' %Z')


def resolve(row, captures):
    """Never infer a stored target by name, array position or proximity."""
    ref = row.get('storeId')
    if ref is None:
        return row
    if not isinstance(ref, str) or not ref:
        return {}
    matches = [c for c in captures if isinstance(c, dict) and c.get('storeId') == ref]
    return matches[0] if len(matches) == 1 else {}


def describe(op, captures, zone, current):
    state = op.get('state')
    error = op.get('error')
    interrupted = isinstance(error, dict) and error.get('name') == INTERRUPTED
    lines = []
    if current:
        if (op.get('stopped') is not False or not isinstance(state, str)
                or state not in STATES or state == 'FINISHED' or error is not None):
            lines.append('Piano corrente incoerente o incompleto. Verifica in Singularity.')
        elif state == WAIT:
            lines.append('PROGRAMMATO · partenza automatica in attesa. Non reinviare.')
        else:
            lines.append('PIANO ATTIVO · non reinviare.')
    elif interrupted:
        lines.append('Precedente: interrotto dall’utente.')
    else:
        lines.append('Piano precedente · storico, non una conferma di invio.')
    lines.append(label(op.get('planName'), 'Piano') + ' · ' + label(state))
    if isinstance(error, dict):
        lines.append(label(error.get('name'), 'Errore non identificato'))
    rows = op.get('targets')
    if not isinstance(rows, list) or not rows:
        return lines + ['Blocchi non disponibili.']
    for row in rows:
        if not isinstance(row, dict):
            lines.append('Blocco non leggibile.')
            continue
        capture = resolve(row, captures)
        target = capture.get('target')
        title = 'Target non risolto'
        if isinstance(target, dict) and target.get('type') == 'CATALOG':
            title = label(target.get('objectId'), title)
        if row.get('storeId') is not None:
            title += ' · ripresa' if capture else ' · riferimento non univoco o assente'
        if capture.get('mosaic') is not None:
            title += ' · mosaico'
        attempts = row.get('attempts')
        a, b = row.get('startTime'), row.get('endTime')
        period = (stamp(a, zone) + ' → ' + stamp(b, zone)
                  if milliseconds(a) and milliseconds(b) and a < b else 'Orari non validi')
        lines.extend([title + (f' · tentativi: {len(attempts)}' if isinstance(attempts, list) else ''), period])
    return lines


def status(payload):
    if not isinstance(payload, dict) or payload.get('success') is not True:
        raise ValueError('Stato Vaonis non disponibile.')
    data = unpack(payload.get('result'))
    if not isinstance(data, dict) or data.get('model') != 'vespera1ed':
        raise ValueError('Could not confirm Vespera Passengers')
    return data


def summarize(data, plan=None, refs=None):
    zone = timezone_for(plan['timezone']) if plan else timezone.utc
    store = unpack(data.get('captureStore'))
    captures = unpack(store.get('storedCaptures')) if isinstance(store, dict) else None
    captures = captures if isinstance(captures, list) else []
    ops = unpack(data.get('otherCurrentOperations'))
    previous = unpack(data.get('previousOperations'))
    filt = data.get('filter')
    filt = filt if isinstance(filt, str) and filt in FILTERS else '?'
    lines = ['Passengers · firmware ' + label(data.get('version')) + ' · Read only',
             'Filtro: ' + filt + ' · ' + stamp(int(time.time()*1000), zone)]
    current = None
    if not isinstance(ops, list) or not all(isinstance(op, dict) and isinstance(op.get('type'), str) for op in ops):
        lines.append('Piano corrente: stato non disponibile.')
    else:
        plans = [op for op in ops if op['type'] == 'PLAN']
        if len(plans) == 1:
            current = plans[0]
            lines.extend(describe(current, captures, zone, True))
        elif plans:
            lines.append('Più piani correnti: verifica in Singularity.')
        else:
            lines.append('Nessun piano corrente segnalato.')
        if len(ops) > len(plans) or data.get('currentOperation') is not None:
            lines.append('Altre operazioni in corso.')
    if isinstance(previous, dict) and isinstance(previous.get('plan'), dict):
        lines.extend(describe(previous['plan'], captures, zone, False))
    if plan:
        if (current and current.get('stopped') is False and current.get('error') is None
                and isinstance(current.get('state'), str) and current['state'] in STATES - {'FINISHED'}):
            lines.append(compare(current, captures, plan, refs or {}))
        else:
            lines.append('Confronto non disponibile: manca un piano corrente valido.')
        try:
            check_test_window(data, plan, int(time.time()*1000))
        except ValueError as exc:
            lines.append(str(exc))
        else:
            lines.append('Margine di prova ≥ 60 min sui due orologi. Nessun invio.')
    result = dict(message='\n'.join(lines))
    wifi = passenger_wifi(data.get('telescopeId'))
    if wifi:
        result.update(instrument=wifi, mountedFilter=filt)
    return result


def bounds(block):
    """Round inward to preserve the clear interval, identically on readback."""
    return math.ceil(block['startUTC']*1000), math.floor(block['endUTC']*1000)


def compare(op, captures, plan, refs):
    rows = op.get('targets')
    if not isinstance(rows, list) or len(rows) != len(plan['blocks']):
        return 'Confronto: numero di blocchi diverso o non disponibile.'
    for row, block in zip(rows, plan['blocks']):
        if not isinstance(row, dict):
            return 'Confronto incompleto.'
        if (row.get('startTime'), row.get('endTime')) != bounds(block):
            return 'Confronto: orari diversi dalla selezione.'
        target = resolve(row, captures).get('target')
        ref = refs.get(block['id'])
        if not ref or not isinstance(target, dict) or target.get('type') != 'CATALOG':
            return 'Confronto parziale: identità non verificabile.'
        if target.get('objectId') != ref['id']:
            return 'Confronto: oggetto diverso.'
    return 'ID catalogo e orari coincidono. Inquadratura, impostazioni e versione non verificate.'


def check_test_window(data, plan, now_ms):
    """Indoor rehearsal only. Never reinterpret the observation's start as the clock."""
    clock = data.get('timestamp')
    if not milliseconds(now_ms) or not milliseconds(clock) or abs(clock-now_ms) > 30000:
        raise ValueError('Test bloccato: orologio assente o non allineato.')
    if not plan['blocks'] or not all(math.isfinite(b['startUTC']) for b in plan['blocks']):
        raise ValueError('Orari mancanti o non validi.')
    if min(b['startUTC'] for b in plan['blocks'])*1000 < max(now_ms, clock)+MIN_TEST_DELAY_MS:
        raise ValueError('Test bloccato: meno di 60 minuti di anticipo.')


def candidate(block, ref, plan):
    """Translate a single native catalogue field, never an inferred mosaic."""
    if (not ref or not ref.get('id') or not ref.get('type') or block['members']
            or block['panels'] != 1 or block['crop']):
        raise ValueError('campo senza ID nativo o inquadratura da verificare')
    a, b = bounds(block)
    if b-a < 300000:
        raise ValueError('meno di 5 min nell’editor')
    params = dict(objectId=ref['id'], objectName=block['name'], targetType='CATALOG',
                  observationType='STANDARD', algorithm='AUTO', doStacking=True,
                  store={'state': 'NON_RESUMABLE'}, ra=block['raDeg'], de=block['decDeg'])
    if plan['gain'] is not None:
        params.update(gain=plan['gain']*10, exposureMicroSec=round(plan['frame']*1000000))
    return dict(startTime=a, endTime=b, params=params)


def preview(plan, refs):
    """Offline target candidates only. No account data, control or executable request."""
    lines = ['Vaonis · simulazione locale · nessun invio',
             'Parametri parziali: non importare questo testo in Singularity.']
    for block in plan['blocks']:
        try:
            row = candidate(block, refs.get(block['id']), plan)
        except ValueError as exc:
            lines.append(f"#{block['id']} · {exc}")
        else:
            lines.append(f"#{block['id']} · " + json.dumps(row, allow_nan=False, ensure_ascii=False))
    return '\n'.join(lines)
