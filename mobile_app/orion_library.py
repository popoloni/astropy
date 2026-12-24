"""Read-only checks, local backups and separately confirmed library operations."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
import secrets
from uuid import UUID, uuid4

from analysis.orion_plan import _instant, _uuid, check_draft
from config import session
from mobile_app.vaonis import FILTERS as DEVICE_CODES, passenger_wifi


# Only the two display labels emitted by the V2.1 fallback. Do not repair
# arbitrary user records or infer that a null/missing filter is malformed.
LABEL_FIXES = {'No filter': 'NONE', 'Dual': 'DUAL'}
GENERATED = re.compile(r'AstroScope \d{4}-\d{2}-\d{2} V2[.][12](?:[ _-].{1,32})?')


def plan_type(plan):
    """Classify the cloud record itself, independently of its name or current device."""
    instrument = plan.get('instrument')
    if isinstance(instrument, str) and instrument.strip():
        return 'linked'
    if instrument is None and plan.get('filter') is None:
        return 'generic'
    return 'inconsistent'


def _ab_report(plans):
    """Check that the A/B control varies only the name, identities and binding."""
    pairs = {}
    for p in plans:
        match = re.fullmatch(r'AstroScope (\d{4}-\d{2}-\d{2}) V2[.]([56]) ([AB])', str(p.get('name','')))
        if match:
            pairs.setdefault(match[1]+' V2.'+match[2],{}).setdefault(match[3],[]).append(p)
    lines = []
    for day, group in sorted(pairs.items(), reverse=True):
        prefix = f'Prova A/B {day}: '
        if any(len(rows) != 1 for rows in group.values()):
            lines.append(prefix+'nomi duplicati, confronto ambiguo.')
            continue
        if len(group) < 2:
            lines.append(prefix+'solo '+next(iter(group))+' sul server.')
            continue
        a, b = group['A'][0], group['B'][0]
        if plan_type(a) != 'generic' or plan_type(b) != 'linked':
            lines.append(prefix+'associazioni diverse da quelle attese.')
            continue
        # Substitute only per-draft identity; keep time, location and camera data intact.
        def control(item):
            rows = item.get('targets')
            if not isinstance(rows,list) or not rows or not all(
                    isinstance(r,dict) and _instant(r.get('start_date')) and
                    _uuid(r.get('plan')) == _uuid(item.get('id')) for r in rows):
                return None
            blocks = sorted((dict(row,plan=a.get('id')) for row in rows),
                            key=lambda row:_instant(row['start_date']))
            return dict(item, id=a.get('id'), version=a.get('version'), name=a.get('name'),
                        instrument=None, filter=None, targets=blocks)
        first, second = control(a), control(b)
        if not first or not second:
            lines.append(prefix+'blocchi non confrontabili.')
        elif check_draft(first,second):
            lines.append(prefix+'presenti entrambe, ma contenuto diverso. Non è una prova a parità di dati.')
        else:
            lines.append(prefix+'entrambe sul server · stesso sito, orari, target e impostazioni.')
    return lines


def _tag(value):
    """Display-only tag for comparing UUIDs without exposing them in screenshots."""
    return sha256(value.encode('ascii')).hexdigest()[:10] if value else '?'


def _index(plans):
    by_id = {}
    for item in plans:
        pid, version = _uuid(item.get('id')), _uuid(item.get('version'))
        if not pid or not version or pid in by_id:
            return None
        by_id[pid] = (version, str(item.get('name') or '(senza nome)')[:96])
    return by_id


def compare_readings(previous, current):
    """Compare complete server reads by UUID, never by title, order or row count."""
    after = _index(current)
    if after is None:
        return dict(state='ambiguous', changes=[])
    # No account data, targets or times in this fingerprint. Compare full IDs
    # in memory; a short tag is only a convenience when comparing two screens.
    code = _tag('|'.join(pid+':'+after[pid][0] for pid in sorted(after))) if after else 'vuoto'
    if previous is None:
        return dict(state='first', code=code, changes=[])
    before = _index(previous)
    if before is None:
        return dict(state='ambiguous', code=code, changes=[])
    changes = []
    for pid in sorted(before.keys() | after.keys()):
        if pid not in before:
            kind = 'presente ora'
        elif pid not in after:
            kind = 'non più restituito'
        elif before[pid][0] != after[pid][0]:
            kind = 'versione diversa'
        elif before[pid][1] != after[pid][1]:
            kind = 'nome diverso, stessa versione'
        else:
            continue
        changes.append(f'{kind}: {(after.get(pid) or before[pid])[1]} · {_tag(pid)}')
    return dict(state='changed' if changes else 'same', code=code, changes=changes)


def _structure(plan, site_ids, manual_ids):
    problems = []
    pid = _uuid(plan.get('id'))
    if not pid or not _uuid(plan.get('version')):
        problems.append('ID o versione non validi')
    if not _instant(plan.get('night_date')):
        problems.append('data della notte non valida')
    if _uuid(plan.get('observatory')) not in site_ids:
        problems.append('osservatorio assente dal profilo')
    if not isinstance(plan.get('observatory_name'), str):
        problems.append('nome osservatorio mancante')
    rows = plan.get('targets')
    if not isinstance(rows, list) or not rows:
        return problems + ['nessun blocco leggibile']
    for i, row in enumerate(rows,1):
        if not isinstance(row, dict):
            problems.append(f'#{i} blocco illeggibile')
            continue
        start = _instant(row.get('start_date'))
        end = _instant(row.get('end_date'))
        if not start or not end or start >= end:
            problems.append(f'#{i} orari non validi')
        if not pid or _uuid(row.get('plan')) != pid:
            problems.append(f'#{i} riferimento al piano non valido')
        if not any(row.get(k) for k in ('object','manual_target','store')):
            problems.append(f'#{i} target senza riferimento')
        if row.get('manual_target') and manual_ids is not None and _uuid(row['manual_target']) not in manual_ids:
            problems.append(f'#{i} target manuale assente dal profilo')
    return problems


def inspect_library(plans, uid, sites, manuals):
    """Report all suspect rows, including drafts excluded by the reference picker."""
    site_ids = {_uuid(s.get('id')) for s in sites} - {None}
    manual_ids = None if manuals is None else {_uuid(m.get('id')) for m in manuals} - {None}
    counts = Counter(_uuid(p.get('id')) for p in plans)
    native = [(p.get('instrument'),p.get('filter')) for p in plans
              if not str(p.get('name','')).strip().casefold().startswith('astroscope')]
    reports, repairs = [], {}
    for plan in plans:
        name = plan.get('name')
        name = name if isinstance(name,str) and name else '(senza nome)'
        issues = _structure(plan, site_ids, manual_ids)
        if counts[_uuid(plan.get('id'))] != 1:
            issues.append('ID ripetuto')
        if plan.get('profile') != uid:
            issues.append('profilo non confermato')
        instrument = plan.get('instrument')
        mode = plan_type(plan)
        if mode == 'inconsistent':
            issues.append('strumento assente o non valido con filtro associato')
        code = plan.get('filter')
        raw = json.dumps(code,ensure_ascii=False)[:64] if 'filter' in plan else 'assente'
        correction = LABEL_FIXES.get(code) if isinstance(code,str) else None
        if correction and GENERATED.fullmatch(name) and (instrument,code) in native:
            issues.append('stesso valore anche in un piano non AstroScope: verificare prima di correggere')
        if (correction and GENERATED.fullmatch(name) and not issues and instrument
                and passenger_wifi(instrument) == instrument and manual_ids is not None):
            key = secrets.token_urlsafe(24)
            repairs[key] = plan
        else:
            key = None
        if code is not None and (not isinstance(code,str) or code not in DEVICE_CODES):
            issues.insert(0,'filtro non riconosciuto dal client Android')
        rows = plan.get('targets')
        starts = [_instant(row.get('start_date')) for row in rows if isinstance(row, dict)] if isinstance(rows,list) else []
        first = min((t for t in starts if t is not None), default=None)
        reports.append(dict(name=name[:96], filter=raw, mode=mode, device=passenger_wifi(instrument),
                            issues=issues, start=first.isoformat() if first else None,
                            tag=_tag(_uuid(plan.get('id'))), versionTag=_tag(_uuid(plan.get('version'))),
                            count=len(rows) if isinstance(rows,list) else 0,
                            ticket=key, replacement=correction if key else None))
    reports.sort(key=lambda item:(not item['issues'],not item['name'].startswith('AstroScope'),item['name']))
    checked = datetime.now(timezone.utc).isoformat(timespec='seconds')
    return dict(checked=checked, count=len(plans), rows=reports, manualCheck=manual_ids is not None,
                modes=dict(Counter(row['mode'] for row in reports)), pairs=_ab_report(plans),
                astroCount=len(plans)-len(native)), repairs


def backup(plan, *, library=False):
    """Explicit local backup of plan data only. No account session or credentials."""
    from mobile_app.night_files import save
    folder = session.STORE.parent
    for name in ('Exports','OrionBackups'):
        folder = folder / name
        if folder.is_symlink():
            raise ValueError('Cartella di backup non sicura.')
        folder.mkdir(exist_ok=True)
    file = folder / (('library-' if library else 'plan-') + secrets.token_hex(10) + '.json')
    save(file, plan, backup=True)
    if json.loads(file.read_bytes()) != plan:
        raise ValueError('Verifica della copia locale fallita.')
    return 'Exports/OrionBackups/' + file.name


def _records(plans, uid):
    """Compare complete records, not just titles or the display fingerprint."""
    records = {}
    for row in plans:
        pid = _uuid(row.get('id'))
        if not pid or pid in records or not _uuid(row.get('version')) or row.get('profile') != uid:
            raise ValueError('Piano non identificabile in modo univoco. Nessuna altra operazione.')
        records[pid] = row
    return records


def prepare_removal(profile, plans, checked, selected):
    """Bind the on-screen selection to a fresh server snapshot and verified backup."""
    if (not isinstance(selected, list) or not selected or not all(isinstance(k,str) for k in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError('Seleziona le bozze da rimuovere.')
    before = _records(plans, profile.uid)
    by_tag = {_tag(pid):pid for pid in before}
    if len(by_tag) != len(before) or not set(selected).issubset(by_tag):
        raise ValueError('Selezione non valida. Rileggi la libreria.')
    if _records(profile.plans(),profile.uid) != before:
        raise ValueError('Il profilo è cambiato. Ripeti la diagnosi.')
    ids = tuple(by_tag[k] for k in selected)
    path = backup(dict(checked=checked,plans=plans), library=True)
    return before,ids,path


def remove_selected(profile, before, ids, path, guard):
    """No bulk endpoint, no retry. Stop on any unexpected change or lost read."""
    expected = before.copy()
    confirmed = 0
    reason = ''
    try:
        file = session.STORE.parent / path
        if file.is_symlink() or _records(json.loads(file.read_bytes()).get('plans',[]),profile.uid) != before:
            raise ValueError('Backup non disponibile.')
        current = _records(profile.plans(),profile.uid)
        for pid in ids:
            if current != expected or pid not in expected:
                reason = 'La libreria è cambiata.'
                break
            guard()
            error = None
            try:
                profile.remove_plan(pid)
            except ValueError as exc:
                error = str(exc)
            # Also read back after a lost response. Never replay a DELETE.
            current = _records(profile.plans(),profile.uid)
            del expected[pid]
            if current != expected:
                reason = error or 'Rilettura diversa dal risultato previsto.'
                break
            confirmed += 1
            if error:
                reason = 'Risposta persa; assenza della bozza confermata in lettura.'
                break
    except (ValueError, OSError):
        reason = 'Verifica interrotta o sessione scaduta.'
    complete = confirmed == len(ids)
    message = (f'Assenza confermata sul server: {confirmed} di {len(ids)}. '
               + (f'Piani rimasti: {len(expected)}. ' if complete else
                  'Operazione interrotta. Ripeti la diagnosi prima di fare altro. ')
               + (reason+' ' if reason else '') + 'Backup: '+path)
    return dict(verified=complete, removed=confirmed, message=message)


def repair(profile, before, guard):
    """The selected record must still be identical. No creation, retry or deletion."""
    pid = str(UUID(before['id']))
    def matching():
        return [p for p in profile.plans() if _uuid(p.get('id')) == pid]
    if before.get('profile') != profile.uid or matching() != [before]:
        raise ValueError('La bozza è cambiata o non è più presente. Ripeti la diagnosi.')
    changes = dict(filter=LABEL_FIXES[before['filter']], version=str(uuid4()))
    expected = dict(before, **changes)
    filename = backup(before)
    guard()
    failure = None
    try:
        profile.update_filter(pid, changes)
    except ValueError as exc:
        failure = str(exc)
    try:
        result = matching()
        if len(result) == 1 and not check_draft(expected, result[0]):
            return dict(verified=True,message='Filtro corretto e bozza riletta sul profilo. '
                        'Verifica ora Plan My Night in Singularity. Backup: '+filename)
        if len(result) == 1 and result[0] == before:
            return dict(verified=False,message=(failure or '')+' Modifica non rilevata. Backup: '+filename)
    except (ValueError, KeyError, TypeError, OverflowError):
        pass
    return dict(verified=False,message='Esito incerto. Non ripetere la modifica: rileggi la libreria. Backup: '+filename)
