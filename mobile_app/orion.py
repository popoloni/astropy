"""Opt-in Singularity draft transfer. No instrument commands, file imports or stored login."""
from contextlib import closing
from datetime import datetime
from http.client import HTTPException
try:
    import ssl
    from http.client import HTTPSConnection
except ImportError:  # Keep local planning available on reduced Python hosts.
    HTTPSConnection = None
import json
import math
import secrets
from threading import Lock, Timer
import time
from uuid import UUID

from analysis import plan_export
from analysis.orion_plan import FILTERS, FILTER_LABELS, classify, check_draft, filter_mode, make_draft
from analysis.orion_manual import resolve_manuals, same_target
from astronomy.time_utils import timezone_for
from mobile_app.vaonis import passenger_wifi
from mobile_app import orion_library

# Singularity Android 1.40.7, AppModule.provideMainApi. Not user configurable.
HOST = 'vaonis-back-prod-eu.herokuapp.com'
MAX_BYTES = 4 * 1024 * 1024
SESSION_SECONDS = 900
REVIEW_SECONDS = 300


class OrionError(ValueError):
    """Safe, user-facing message. No server text, token or account data."""


def _http(method, path, *, token=None, data=None, ignore_body=False):
    if HTTPSConnection is None:
        raise OrionError('Questo host non dispone di HTTPS. La pianificazione offline resta disponibile.')
    headers = {'User-Agent': 'AstroScope/1.5 (Singularity draft sync)',
               'Accept': 'application/json', 'Cache-Control': 'no-cache, no-store'}
    if token:
        headers['Authorization'] = 'token ' + token
    body = None
    if data is not None:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(data, allow_nan=False, separators=(',', ':')).encode('utf-8')
    try:
        # Verified TLS, no system proxy, redirects, cookies or automatic retries.
        with closing(HTTPSConnection(HOST, timeout=9, context=ssl.create_default_context())) as conn:
            conn.request(method, path, body=body, headers=headers)
            with conn.getresponse() as res:
                code = res.status
                if code in (401, 403):
                    raise OrionError(f'Accesso non autorizzato (HTTP {code}). Verifica l’account in Singularity.')
                if code == 429:
                    raise OrionError('Vaonis ha limitato le richieste. Attendi prima di riprovare.')
                if not 200 <= code < 300:
                    if path == '/auth/login/' and code == 400:
                        raise OrionError('Accesso rifiutato. Verifica e-mail e password in Singularity.')
                    if code in (400, 422) and path.endswith(('/plans/', '/manualTargets/')):
                        fields = _invalid_fields(res.read(32768))
                        raise OrionError(f'Dati rifiutati da Vaonis (HTTP {code}).' + fields)
                    raise OrionError(f'Richiesta non accettata da Vaonis (HTTP {code}).')
                if ignore_body:
                    return None  # ResponseBody is unspecified; verify via the plans list.
                raw = res.read(MAX_BYTES + 1)
    except OrionError:
        raise
    except (HTTPException, OSError, UnicodeError, ValueError):
        raise OrionError('Connessione HTTPS a Vaonis non riuscita. Usa una rete Internet e verifica l’ora.') from None
    if len(raw) > MAX_BYTES:
        raise OrionError('Risposta Vaonis troppo grande. Nessuna verifica possibile.')
    try:
        result = json.loads(raw)
    except (ValueError, RecursionError):
        raise OrionError('Risposta Vaonis non leggibile.') from None
    if not isinstance(result, dict):
        raise OrionError('Formato della risposta Vaonis non riconosciuto.')
    return result


def _invalid_fields(raw):
    """Only print recognized field names. Responses may contain personal data."""
    try:
        errors = json.loads(raw)
    except (ValueError, RecursionError):
        return ''
    allowed = {'id', 'version', 'name', 'profile', 'night_date', 'observatory', 'observatory_name',
               'instrument', 'filter', 'targets', 'plan', 'object', 'start_date', 'end_date',
               'resumable', 'right_ascension', 'declination', 'gain', 'exposure', 'non_field_errors',
               'manual_target','object_type','ra','de','rotation','pointing_algorithm','bright_zone_offset','device'}
    names = set()
    def visit(value, depth):
        if depth > 4:
            return
        if isinstance(value, dict):
            names.update(allowed.intersection(value))
            for item in value.values():
                visit(item, depth+1)
        elif isinstance(value, list):
            for item in value:
                visit(item, depth+1)
    visit(errors, 0)
    return ' Campi: ' + ', '.join(sorted(names)) + '.' if names else ''


class _Profile:
    def __init__(self, email, password):
        if not (isinstance(email, str) and '@' in email and isinstance(password, str) and password):
            raise OrionError('Inserisci e-mail e password di Singularity.')
        result = _http('POST', '/auth/login/', data={'email': email.strip(), 'password': password})
        user = result.get('user')
        uid = user.get('id') if isinstance(user, dict) else None
        token = result.get('token')
        if (type(uid) is not int or uid <= 0 or not isinstance(token, str) or not token
                or not token.isascii() or not token.isprintable() or any(c.isspace() for c in token)):
            raise OrionError('Accesso non confermato: risposta del profilo non riconosciuta.')
        self.uid = uid
        self._token = token

    def _list(self, key):
        data = _http('GET', f'/profiles/{self.uid}/{key}/', token=self._token)
        items = data.get('manual_targets' if key == 'manualTargets' else key)
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise OrionError('Formato della libreria non riconosciuto. Nessuna conferma possibile.')
        if any(item.get('profile', self.uid) != self.uid for item in items):
            raise OrionError('Profilo non coerente nella risposta Vaonis.')
        return items

    def observatories(self):
        sites = {}
        for item in self._list('observatories'):
            try:
                key = str(UUID(str(item.get('id'))))
                lat, lon = float(item['latitude']), float(item['longitude'])
                name = item['name']
                if not isinstance(name, str) or not name.strip() or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    continue
            except (TypeError, KeyError, ValueError, OverflowError):
                continue
            if key in sites:
                raise OrionError('Identificativo osservatorio ambiguo.')
            sites[key] = dict(id=key, profile=self.uid, name=name, latitude=lat, longitude=lon)
        if not sites:
            raise OrionError('Non trovo osservatori sincronizzati. Apri Singularity con Internet e verifica il profilo.')
        return sites

    def plans(self):
        return self._list('plans')

    def remove_plan(self, pid):
        # A specific existing plan in the logged-in profile only.
        _http('DELETE', f'/profiles/{self.uid}/plans/{UUID(pid)}/', token=self._token, ignore_body=True)

    def update_filter(self, pid, changes):
        if set(changes) != {'filter','version'} or changes['filter'] not in ('NONE','DUAL'):
            raise OrionError('Correzione non valida.')
        _http('PATCH', f'/profiles/{self.uid}/plans/{UUID(pid)}/', token=self._token,
              data=changes, ignore_body=True)

    def manuals(self):
        return self._list('manualTargets')

    def create_manual(self, target):
        if target['profile'] != self.uid:
            raise OrionError('Account cambiato.')
        _http('POST', f'/profiles/{self.uid}/manualTargets/', token=self._token, data=target, ignore_body=True)

    def create(self, draft):
        if draft['profile'] != self.uid:
            raise OrionError('Account cambiato.')
        _http('POST', f'/profiles/{self.uid}/plans/', token=self._token, data=draft, ignore_body=True)


def _distance_km(site, obs):
    lat1, lon1 = map(math.radians, site[:2])
    lat2, lon2 = map(math.radians, (obs['latitude'], obs['longitude']))
    h = (math.sin((lat2-lat1)/2)**2 +
         math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2)
    return 12742 * math.asin(math.sqrt(min(1, h)))


def _link_fields(item):
    """Keep the original presence, spelling and case of both fields."""
    return {k: item[k] for k in ('instrument', 'filter') if k in item}


def _filter_code(item):
    if 'filter' not in item:
        return 'assente'
    return json.dumps(item['filter'], ensure_ascii=False)


def _reference_options(plans):
    """Build opaque choices from linked plans. Don't learn the fallback from our V2."""
    previous = [_link_fields(p) for p in plans if str(p.get('name','')).casefold().startswith('astroscope ')
                and str(p.get('name','')).casefold().endswith(' v2') and p.get('instrument')]
    sources, choices, codes = {}, [], {}
    for item in plans:
        name, instrument = item.get('name'), item.get('instrument')
        mode = filter_mode(item.get('filter'))
        if (not instrument or passenger_wifi(instrument) != instrument
                or not isinstance(name, str) or not name.strip() or name.strip().casefold().startswith('astroscope')):
            continue
        # Show unknown iOS spellings locally too, but never offer an unknown
        # filter as a compatible binding. Never expose the rest of the record.
        value = item.get('filter')
        if value is None or (isinstance(value, str) and len(value)<=64 and value.isprintable()):
            codes.setdefault(instrument, {}).setdefault(mode or 'other', set()).add(_filter_code(item))
        if (not mode or value not in (None, FILTERS[mode])
                or not item.get('id') or not item.get('version')):
            continue
        key = secrets.token_urlsafe(16)
        link = _link_fields(item)
        sources[key] = dict(link, id=item['id'], version=item['version'])
        choices.append(dict(key=key, instrument=instrument, mode=mode, name=name,
                            date=str(item.get('night_date') or '')[:10],
                            code=_filter_code(item), sameAsV2=link in previous))
    labels = {device: {m:sorted(values) for m,values in groups.items()} for device,groups in codes.items()}
    return sources, sorted(choices, key=lambda x:x['date'], reverse=True), labels


def _summary(draft, plan, distance, manuals, new, reference=None):
    zone = timezone_for(plan['timezone'])

    def local(value):
        return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(zone).isoformat(
            sep=' ', timespec='milliseconds')

    count = len(draft['targets'])
    lines = [draft['name'], f"{draft['observatory_name']} · {distance:.2f} km dal sito AstroScope",
             f"{plan['evening']} · {plan['timezone']} · {count} " + ('oggetto' if count == 1 else 'oggetti')]
    lines.append('Inizio notte iOS: ' + local(draft['night_date']))
    if draft.get('instrument'):
        lines.append(f"Advanced observation · {draft['instrument']} / {FILTER_LABELS[plan['filter']]}")
        if reference:
            lines.append(f"Collegamento da {reference['name']} · valore del filtro nel profilo: {reference['code']}")
            if reference['sameAsV2']:
                lines.append('Stessa coppia della V2. Verifica la connessione al Passenger in Singularity.')
        else:
            lines.append('Codice filtro nel profilo: ' + _filter_code(draft))
        if draft['targets'][0]['resumable']:
            lines.append(f"Nuove acquisizioni multi-notte: {count}. Verifica gli slot liberi in Singularity.")
        else:
            lines.append('Singola notte · nessuna ripresa archiviata richiesta.')
    else:
        lines.append('A · Generico · nessun vincolo di strumento o filtro. Singola notte.')
    if plan.get('deep'):
        lines.append(f"Minimo {plan['deep']['minMinutes']} min netti · massimo {plan['deep']['maxObjects']} campi.")
    for block, row in zip(plan['blocks'],draft['targets']):
        manual = manuals.get(block['id'])
        label = manual['name'] if manual else row['object']
        seconds = round(block['endUTC']-block['startUTC'])
        minutes, sec = divmod(seconds,60)
        lines.append(f"#{block['id']} · {label} · {minutes} min {sec:02d} s\n"
                     f"{local(row['start_date'])} → {local(row['end_date'])}")
        if manual:
            mode = 'Nuovo' if manual['id'] in new else 'Esistente'
            lines.append(f"{mode} · target manuale {manual['object_type']} · campo singolo · "
                         f"J2000 {manual['ra']:.7f}° / {manual['de']:+.7f}° · "
                         f"{manual['exposure']/1e6:g} s · {manual['gain']/10:g} dB")
    if len(manuals) < count:
        lines.append('Catalogo: camera automatica di Singularity, controlla posa e gain.' if plan['gain'] is None
                     else f"Posa {plan['frame']:g} s · gain {plan['gain']} dB.")
    if new:
        lines.append(f"Nuovi target manuali: {len(new)}. Rimarranno nel profilo anche se la bozza non viene creata.")
    lines.append('Controlla orari, visibilità e campo in Singularity. Non avvia il telescopio.')
    return '\n'.join(lines)


def _same_id(item, draft):
    try:
        return UUID(str(item.get('id'))) == UUID(draft['id'])
    except (ValueError, TypeError):
        return False


def _duplicate(items, draft):
    # A name alone is not a receipt. Do not silently duplicate after a timeout/relaunch.
    return any(_same_id(item, draft) or
               (item.get('name') == draft['name'] and item.get('observatory') == draft['observatory']
                and str(item.get('night_date'))[:10] == draft['night_date'][:10])
               for item in items)


def _now():
    return int(time.time()*1000)


def _manual_found(record, library):
    rows = [item for item in library if _same_id(item, record)]
    return (len(rows) == 1 and rows[0].get('name') == record['name']
            and same_target(record, rows[0]))


class OrionBridge:
    """One local session; the browser never receives an Orion token, profile or library."""
    def __init__(self):
        self.lock = Lock()
        self.timer = None
        self._clear()

    def _clear(self):
        if self.timer:
            self.timer.cancel()
        self.timer = self.key = self.profile = self.pending = self.last = None
        self.sites = {}
        self.repairs = {}
        self.repair_deadline = 0
        self.audit_plans = self.audit_time = self.audit_key = None
        self.removal = None
        self.references = []
        self.bindings, self.binding_choices = {}, []
        self.last_manuals = {}
        self.uncertain = {}
        self.until = 0

    def _expire(self, key):
        with self.lock:
            if key == self.key:
                self._clear()

    def close(self):
        with self.lock:
            self._clear()

    def _login(self, body):
        self._clear()
        profile = _Profile(body.pop('email', ''), body.pop('password', ''))
        sites = profile.observatories()
        items = profile.plans()
        # A reference ID/version is used for readback only, never for a new plan.
        self.references = [dict(observatory=p.get('observatory'), night_date=p.get('night_date'))
                           for p in items if not str(p.get('name','')).casefold().startswith('astroscope')]
        instruments = sorted({p['instrument'] for p in items if p.get('instrument')
                              and passenger_wifi(p['instrument']) == p['instrument']})
        self.bindings, self.binding_choices, filter_codes = _reference_options(items)
        self.sites = {secrets.token_urlsafe(12): obs for obs in sites.values()}
        self.profile = profile
        self.key = secrets.token_urlsafe(24)
        self.until = time.monotonic() + SESSION_SECONDS
        self.timer = Timer(SESSION_SECONDS, self._expire, (self.key,))
        self.timer.daemon = True
        self.timer.start()
        return dict(connection=self.key, count=len(items), instruments=instruments, bindings=self.binding_choices,
                    filterCodes=filter_codes,
                    sites=[dict(key=k, name=v['name']) for k, v in self.sites.items()])

    def _verify(self, failure=None):
        if not self.last:
            raise OrionError('Nessuna bozza inviata in questa sessione.')
        try:
            rows = [p for p in self.profile.plans() if _same_id(p, self.last)]
            if len(rows) == 1:
                differences = check_draft(self.last, rows[0])
                if self.last_manuals:
                    library = self.profile.manuals()
                    if not all(_manual_found(item, library) for item in self.last_manuals.values()):
                        differences.append('riferimenti ai target manuali')
                if not differences:
                    mode = 'legata al Passenger' if self.last.get('instrument') else 'generica'
                    return dict(verified=True, message=f"Bozza {mode} presente sul server Vaonis: "
                                + self.last['name'] + '. Verifica la presenza in Singularity. Nessuna attivazione.')
                return dict(verified=False, message='Bozza presente ma differente: ' +
                            ', '.join(differences) + '. Controlla in Singularity. Non reinviare.')
        except (ValueError, TypeError, KeyError, OverflowError):
            pass
        reason = str(failure) + ' ' if failure else ''
        return dict(verified=False, message=reason + 'Bozza non confermata. Usa Rileggi senza ripetere l’invio.')

    def _audit(self):
        self.removal = None
        self.repairs = {}
        self.pending = None
        items = self.profile.plans()
        sites = self.profile.observatories()
        manuals = []
        if any(isinstance(row,dict) and row.get('manual_target') for item in items
               for row in (item.get('targets') if isinstance(item.get('targets'),list) else [])):
            try:
                manuals = self.profile.manuals()
            except OrionError:
                manuals = None
        report, self.repairs = orion_library.inspect_library(items,self.profile.uid,sites.values(),manuals)
        report['comparison'] = orion_library.compare_readings(self.audit_plans, items)
        report['comparedWith'] = self.audit_time
        self.audit_key = secrets.token_urlsafe(24)
        self.audit_plans, self.audit_time = items, report['checked']
        report['snapshot'] = self.audit_key
        self.repair_deadline = time.monotonic() + REVIEW_SECONDS
        return report

    def _backup_reading(self, body):
        if (not self.audit_plans or self.audit_key != body.get('snapshot')
                or body.get('confirm') is not True):
            raise OrionError('Lettura vuota o non più corrente. Ripeti la diagnosi.')
        path = orion_library.backup(dict(checked=self.audit_time, plans=self.audit_plans), library=True)
        return dict(message=f'Copia locale di {len(self.audit_plans)} piani: {path}. Nessuna modifica al profilo.')

    def _prepare_removal(self, body):
        self.removal = self.pending = None
        self.repairs = {}
        if not self.audit_key or self.audit_key != body.get('snapshot'):
            raise OrionError('Ripeti la diagnosi prima della selezione.')
        before, ids, path = orion_library.prepare_removal(
            self.profile, self.audit_plans, self.audit_time, body.get('selection'))
        key = secrets.token_urlsafe(24)
        self.removal = key, time.monotonic()+180, before, ids, path
        names = [str(before[pid].get('name') or '(senza nome)')[:96] for pid in ids]
        labels = [f"{name} · {orion_library._tag(pid)} · {str(before[pid].get('night_date') or '')[:10]} UTC"
                  for name, pid in zip(names, ids)]
        return dict(ticket=key, names=names, labels=labels, backup=path, remaining=len(before)-len(ids))

    def _remove(self, body):
        pending,self.removal = self.removal,None
        if not pending or pending[0] != body.get('ticket') or body.get('confirm') is not True:
            raise OrionError('Conferma mancante o non valida. Nessuna cancellazione.')
        _, expiry, before, ids, path = pending
        if body.get('phrase') != f'ELIMINA {len(ids)}':
            raise OrionError('Conferma non corrispondente. Nessuna cancellazione.')
        stop_at = min(self.until,expiry,time.monotonic()+34)
        def guard():
            if time.monotonic() >= stop_at:
                raise OrionError('Conferma scaduta.')
        guard()
        self.audit_key = self.last = self.pending = None
        self.last_manuals = {}
        self.references = []
        self.bindings, self.binding_choices = {}, []
        return orion_library.remove_selected(self.profile, before, ids, path, guard)

    def _repair(self, body):
        before = self.repairs.get(body.get('ticket'))
        self.repairs = {}
        self.pending = None
        def guard():
            if not before or body.get('confirm') is not True or time.monotonic() >= min(self.repair_deadline,self.until):
                raise OrionError('Conferma scaduta o mancante. Ripeti la diagnosi.')
        guard()
        result = orion_library.repair(self.profile, before, guard)
        if result['verified'] and self.last and _same_id(before, self.last):
            self.last = None
            self.last_manuals = {}
        return result

    def _review(self, body, plan, refs, site):
        self.pending = None
        obs = self.sites.get(body.get('observatory'))
        if not obs:
            raise OrionError('Scegli un osservatorio del profilo.')
        name = body.get('name')
        if not isinstance(name, str) or not name.strip() or not name.isprintable():
            raise OrionError('Inserisci un nome per il piano.')
        if type(body.get('advanced',False)) is not bool:
            raise OrionError('Tipo di piano non valido.')
        if not body.get('advanced') and (body.get('instrument') or body.get('binding')):
            raise OrionError('Il piano generico non può avere un collegamento. Ripeti la selezione.')
        instrument = body.get('instrument') if body.get('advanced') is True else None
        if body.get('advanced') is True and (not instrument or passenger_wifi(instrument) != instrument):
            raise OrionError('Advanced observation: seleziona il Passenger o inserisci il nome Wi-Fi esatto.')
        key = body.get('binding') or None
        source = self.bindings.get(key)
        if key and (not source or not instrument or source['instrument'] != instrument
                    or filter_mode(source.get('filter')) != plan['filter']):
            raise OrionError('Seleziona un riferimento dello stesso Passenger e filtro.')
        resumable = body.get('resumable') is True
        manuals, new = {}, {}
        if body.get('manual') is True and any(refs.get(b['id']) is None for b in plan['blocks']):
            _, issues = classify(plan, refs, _now(), True, obs)
            if issues:
                raise OrionError('Blocchi da rivedere:\n' + '\n'.join(issues.values()))
            manuals, new = resolve_manuals(plan, refs, self.profile.uid, self.profile.manuals())
        draft = make_draft(plan, refs, site, name.strip(), self.profile.uid, obs, now_ms=_now(), manuals=manuals,
                           instrument=instrument, references=self.references, resumable=resumable, binding=source)
        reference = next((choice for choice in self.binding_choices if choice['key'] == key), None)
        summary = _summary(draft, plan, _distance_km(site, obs), manuals, new, reference)
        ticket = secrets.token_urlsafe(24)
        self.pending = (ticket, time.monotonic()+REVIEW_SECONDS, draft, plan, body['job'], manuals, new, key)
        return dict(ticket=ticket, message=summary, newManuals=len(new))

    def _ensure_manuals(self, manuals, new, check):
        """Check all reused IDs and name collisions before the first write."""
        library = self.profile.manuals()
        for item in manuals.values():
            if item['id'] not in new:
                if not _manual_found(item, library):
                    raise OrionError('Target manuale cambiato. Ripeti l’anteprima.')
            elif any(_same_id(r,item) or r.get('name') == item['name'] or same_target(item,r)
                     for r in library):
                raise OrionError('Elenco manuali cambiato. Ripeti l’anteprima.')
            elif item['name'] in self.uncertain:
                raise OrionError('Esito precedente incerto. Controlla prima i target manuali in Singularity.')
        for item in new.values():
            check()
            self.uncertain[item['name']] = item['id']
            failure = None
            try:
                self.profile.create_manual(item)
            except OrionError as exc:
                failure = exc
            library = self.profile.manuals()
            if not _manual_found(item,library):
                detail = str(failure) if failure else 'Rilettura senza corrispondenza.'
                raise OrionError(f"{item['name']}: {detail}")
            self.uncertain.pop(item['name'],None)
        if not all(_manual_found(item,library) for item in manuals.values()):
            raise OrionError('Target manuali non più corrispondenti.')

    def _create(self, body, plan, revision):
        pending, self.pending = self.pending, None
        if not pending or body.get('confirm') is not True:
            raise OrionError('Anteprima necessaria.')
        ticket, deadline, draft, original, job, manuals, new, key = pending
        if (manuals and body.get('manual') is not True) or (new and body.get('confirmManual') is not True):
            raise OrionError('Conferma i target manuali in anteprima.')
        if (ticket != body.get('ticket') or job != body['job'] or original != plan
                or body.get('name') != draft['name']
                or (body.get('binding') or None) != key
                or (body.get('advanced') is True) != bool(draft.get('instrument'))
                or (draft.get('instrument') and body.get('instrument') != draft['instrument'])
                or (body.get('resumable') is True) != draft['targets'][0]['resumable']
                or time.monotonic() >= deadline):
            raise OrionError('Anteprima scaduta o selezione modificata. Riesamina il piano.')
        if self.last and _duplicate([self.last], draft):
            raise OrionError('Questo nome è già stato usato per la notte. Rileggi ultimo invio.')
        # Count preflight requests too. Reserve 3 x 9 s for create + two
        # readbacks (plans and manual targets) inside the 55 s UI timeout.
        stop_at = time.monotonic() + (26 if manuals else 35)
        latest = self.profile.observatories().get(draft['observatory'])
        if not latest or latest != self.sites.get(body.get('observatory')) or latest['id'] != draft['observatory']:
            raise OrionError('Osservatorio cambiato. Ricollega il profilo.')
        plans = self.profile.plans()
        if key:
            source = self.bindings[key]
            matching = [p for p in plans if _same_id(p,source)]
            if (len(matching) != 1 or matching[0].get('version') != source['version']
                    or _link_fields(matching[0]) != _link_fields(source)):
                raise OrionError('Collegamento del piano di riferimento cambiato. Ricollega il profilo.')
        if _duplicate(plans, draft):
            raise OrionError('Bozza già presente per questo nome, sito e data. Controlla Plan My Night.')
        # Stop between writes before the browser's request timeout. A fresh
        # preview will reuse successfully created targets instead of resending.
        def check():
            if time.monotonic() >= stop_at:
                raise OrionError('Connessione lenta. Ripeti l’anteprima.')
            if (time.monotonic() >= min(self.until, deadline) or revision() != plan['revision']
                    or plan['blocks'][0]['startUTC'] <= time.time()):
                raise OrionError('Anteprima scaduta o dati cambiati. Ricalcola la notte.')
        try:
            if manuals:
                self._ensure_manuals(manuals, new, check)
            check()
        except OrionError as exc:
            if not manuals:
                raise
            raise OrionError(f'{exc} Bozza non inviata. Controlla i target manuali già salvati.') from None
        self.last = draft
        self.last_manuals = manuals
        failure = None
        try:
            self.profile.create(draft)  # exactly one POST; recovery always reads
        except OrionError as exc:
            failure = exc
        return self._verify(failure)

    def handle(self, body, plan=None, refs=None, site=None, revision=None):
        if not self.lock.acquire(blocking=False):
            raise OrionError('Operazione Singularity in corso.')
        try:
            action = body['action']
            if action == 'orion-login':
                return self._login(body)
            if action == 'orion-selection' and plan and plan['scope'] == plan_export.PASSENGER:
                obs = self.sites.get(body.get('observatory')) if self.key and body.get('connection') == self.key else None
                _, problems = classify(plan, refs, _now(), body.get('manual') is True, obs)
                allowed = [b['id'] for b in plan['blocks'] if b['id'] not in problems]
                return dict(allowed=allowed, manualCount=sum(refs.get(key) is None for key in allowed),
                            excluded=list(problems.values()))
            if not self.key or time.monotonic() >= self.until or body.get('connection') != self.key:
                raise OrionError('Sessione locale scaduta. Ricollega Singularity.')
            if action == 'orion-disconnect':
                self._clear()
                return dict(message='Sessione locale chiusa.')
            if action == 'orion-verify':
                return self._verify()
            if action == 'orion-audit':
                return self._audit()
            if action == 'orion-backup':
                return self._backup_reading(body)
            if action == 'orion-prepare-removal':
                return self._prepare_removal(body)
            if action == 'orion-remove':
                return self._remove(body)
            self.removal = None
            if action == 'orion-repair':
                return self._repair(body)
            if not plan or plan.get('scope') != plan_export.PASSENGER:
                raise OrionError('Seleziona Vespera Passengers.')
            if action == 'orion-review':
                return self._review(body, plan, refs, site)
            if action == 'orion-create':
                return self._create(body, plan, revision)
            raise OrionError('Azione non disponibile.')
        finally:
            self.lock.release()
