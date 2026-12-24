"""Mini Sync RC4 and continuous integration profiles for the mobile planner.

Device operations are DWARF Mini Alt/Az only. A write
requires a fresh preview, a matching device check and one explicit approval.
See documentation/night-plans/ for the protocol and field-test limits.
"""
from contextlib import contextmanager
from functools import wraps
from datetime import date, datetime, timedelta
import hashlib
import json
import math
import re
import secrets
import socket
import threading
import time

VERSION = 'Mini Sync · RC4'
REVIEW_TTL = 180
MAX_WAIT = 43200
MSG = {
    -16300: 'modello incompatibile', -16301: 'controlla durata e orologio',
    -16302: 'conflitto con un piano esistente', -16307: 'ripresa in corso',
    -16308: 'controlla la finestra di 12 ore', -16309: 'Mini occupato'
}


class Problem(ValueError):
    """Short, displayable failure. Never include a raw packet or location."""


def need(ok, message):
    if not ok:
        raise Problem(message)


def stamp(t, zone):
    return datetime.fromtimestamp(t, zone).strftime('%d/%m/%Y %H:%M %Z')


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def coordinates(params):
    return digest('{:.5f}/{:.5f}'.format(float(params['latitude']), float(params['longitude'])))


def clean_mac(value):
    mac = value.upper().replace(':', '').replace('-', '')
    need(re.fullmatch('[A-F0-9]{12}', mac) and mac not in ('0'*12, 'F'*12),
         'Identità del Mini non verificabile nel piano di riferimento.')
    return mac


def reason(exc):
    if isinstance(exc, Problem):
        return str(exc)
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return 'tempo scaduto'
    if isinstance(exc, OSError):
        return 'connessione interrotta o archivio locale non disponibile'
    return 'dati inattesi (' + type(exc).__name__ + ')'


def error_code(value):
    return (value + 2**31) % 2**32 - 2**31


def note(code):
    return f'codice Mini {code} · ' + MSG.get(code, 'consulta DWARFLAB')


# Schedule construction. These functions run during the actual night
# calculation, before the iOS payload, the report and the export are frozen.
MIN_BLOCK = 600
MINUTE = timedelta(minutes=1)
DEPTHS = ('auto', '60', '90', '120', '150', '180', '240')
CAPS = tuple(str(i) for i in range(1,7))
PASSENGER_LEADS = ('0', '15', '30', '60', '90', '120')
_planning = threading.local()
_sessions = {}
_session_lock = threading.Lock()


def depth_policy():
    """Resolve once inside session.selection, with the actual site and log.

    The SNR model already includes sky brightness. This is a minimum useful
    session length, not another multiplier on the estimated integration.
    """
    from config import settings
    from config.exposure import ZENITH
    current = getattr(_planning, 'limits', None)
    if current is not None:
        return current
    choice, cap = getattr(_planning, 'choices', None) or ('auto', '6')
    need(choice in DEPTHS and cap in CAPS, 'Controlla i limiti di integrazione e il numero di oggetti.')
    camera = settings.IMAGING['exposure']
    if camera['measured']:
        bright = camera['sqm'] <= ZENITH[7]
        sky = f"SQM {camera['sqm']:g}"
    else:
        bright = camera['bortle'] >= 8
        sky = f"Bortle {camera['bortle']}"
    minimum = (max(90 if bright else 60, math.ceil(settings.VISIBILITY_LIST_THRESHOLD_HOURS * 60 - 1e-9))
               if choice == 'auto' else int(choice))
    booked = (getattr(_planning,'prior',None) or {}).get('booked',0)
    policy = dict(minMinutes=minimum, maxObjects=int(cap), booked=booked, sky=sky,
                  auto=choice=='auto', available=max(0,int(cap)-booked))
    if getattr(_planning,'choices',None):
        _planning.limits = policy
    return policy


def min_seconds():
    # Keep the separate technical minimum for standalone legacy utilities.
    limits = getattr(_planning, 'limits', None)
    if limits is None:
        from config import settings
        if (settings.DEFAULT_SCOPE_ID == 'dwarf_mini' and
                (getattr(settings,'IMAGING',None) or {}).get('mount') == 'altaz'):
            limits = depth_policy()
    return limits['minMinutes']*60 if limits else MIN_BLOCK


def depth_text(policy):
    return (f"{policy['sky']} · {'Auto · ' if policy['auto'] else ''}"
            f"min. {policy['minMinutes']} min netti per oggetto · max {policy['maxObjects']} a notte"
            + (f" · {policy['booked']} già sul Mini" if policy['booked'] else '')
            + (f" · anticipo {policy['leadMinutes']} min" if policy.get('leadMinutes') else '')
            + (f" · {policy['reason']}" if policy.get('reason') else ''))


def current_plans(plans, snapshot):
    lo, hi = snapshot['nightUTC']
    if snapshot.get('timezone') and snapshot.get('evening'):
        # A change in the twilight cutoff cannot reset the counter. Use local
        # noon to local noon even on a night crossing a daylight-saving change.
        from astronomy.time_utils import localize, timezone_for
        zone = timezone_for(snapshot['timezone'])
        eve = date.fromisoformat(snapshot['evening'])
        lo, hi = (localize(datetime(day.year,day.month,day.day,12),zone).timestamp()
                  for day in (eve,eve+timedelta(days=1)))
    return [p for p in plans if p['state'] in (1,2,3) and p['start'] < hi and lo < p['end']]


def field_count(active):
    # A single schedule may contain several pointings.
    need(all(p.get('fields') for p in active),
         'Numero di oggetti sul Mini non verificabile. Controlla il programma in DWARFLAB.')
    return sum(len(p['fields']) for p in active)


def queue_stamp(active, host):
    # Bind this result to one queue, without putting the IP or identifiers
    # in the saved night file. No dependency on list order or battery status.
    rows = sorted((p['id'],p['name'],p['mac'],p['start'],p['end'],p['anchor'],
                   p['state'],p['synced'],sorted(hashlib.sha256(raw).hexdigest()
                                               for raw in p['fields'])) for p in active)
    return digest(json.dumps([host,rows],separators=(',',':')))


def remember_queue(plans, snapshot, wire, host):
    """Offer a new local calculation only for this site's observed night."""
    if not snapshot or snapshot['scope'] != 'dwarf_mini' or snapshot['mount'] != 'altaz':
        return {}
    active = current_plans(plans,snapshot)
    if not active:
        return {}
    end = max(p['end'] for p in active)
    limits = snapshot.get('deep',{})
    booked = field_count(active)
    if booked >= limits.get('maxObjects',6):
        return dict(full=True, reason=f"Limite della notte raggiunto · {booked} oggetti già sul Mini.")
    if end + snapshot['overhead'] + limits.get('minMinutes',10)*60 > snapshot['nightUTC'][1]:
        return dict(full=True, reason='Dopo l’ultimo piano resta troppo poco tempo per un nuovo blocco.')
    # Only match J2000 pointings we can identify. An opaque app-generated
    # plan still reserves its entire time, even if its targets are unknown.
    pointings, labels = set(), set()
    for p in active:
        match = re.match(r'^AstroScope (.+?) (?:\+\d+ )?\d{4}-\d{2}-\d{2} \d+$',p['name'])
        if match:
            labels.add(match[1].upper().replace(' ',''))
        for raw in p['fields']:
            try:
                task = json.loads(wire.one(wire.fields(raw),2,b''))
                pointings.add((round(task['ra']*15 % 360,5),round(task['dec'],5)))
            except (TypeError,KeyError,ValueError,OverflowError):
                continue
    key = secrets.token_urlsafe(16)
    with _session_lock:
        if len(_sessions) >= 12:
            _sessions.pop(next(iter(_sessions)))
        _sessions[key] = dict(end=end, booked=booked, labels=labels, pointings=pointings,
            stamp=queue_stamp(active,host),
            site=snapshot['site'], position=snapshot['position'], evening=snapshot['evening'])
    return dict(afterKey=key, afterUTC=end, booked=booked)


def already_planned(obj):
    prior = getattr(_planning,'prior',None)
    if not prior:
        return False
    label = re.match(r'^(?:M|NGC|IC|SH2[- ]?|C) *[0-9]+[A-Za-z]?\b',obj.name,re.I)
    if label and label.group().upper().replace(' ','') in prior['labels']:
        return True
    return (round(math.degrees(obj.ra)%360,5),round(math.degrees(obj.dec),5)) in prior['pointings']


def mini_quantum(cycle):
    # The supported Mini shutters are in tenths of a second. Choose an
    # integral number of minutes containing an integral number of frames.
    # E.g. 10 s -> 1 min, 8 s -> 2 min, 3.2 s -> 4 min.
    from analysis.plan_export import SHUTTER
    if cycle not in SHUTTER:
        # Keep the planner usable for custom shutters. Transfer still rejects
        # such a setting and asks for a supported value, never changes it.
        return MINUTE
    return timedelta(seconds=math.lcm(600, round(cycle*10)) // 10)


def _duration(curve, remaining, step, a, b, partial=False, backwards=False):
    """Reserve time for the exposure goal, rounded *up* within a free window."""
    capacity = (b-a) // step
    floor = math.ceil(min_seconds() / step.total_seconds())
    if capacity < floor or not remaining:
        return None
    if curve is not None:
        count = curve.cycles(a, b, step, backwards=backwards)
    else:
        count = math.ceil(remaining / step.total_seconds())
    if not count or count > capacity:
        return capacity * step if partial else None
    return max(floor, count) * step


class _DepthProfile:
    """Shared slot allocation; each instrument owns its time grid and framing."""

    def __init__(self, passenger):
        self.passenger = passenger
        self.label = 'Vespera Passengers' if passenger else 'Mini Sync'
        self.tick = timedelta(milliseconds=1) if passenger else MINUTE
        self.window = None

    def prepare_night(self, evening, now):
        """Constrain bookings, not the full-night sky, chart and visibility data."""
        if not self.passenger:
            return
        from analysis.orion_plan import _night
        from astronomy.time_utils import UTC, as_utc, get_local_timezone
        from config import settings
        from utilities import time_sim

        limits = depth_policy()
        lead = getattr(_planning, 'lead', '0')
        need(lead in PASSENGER_LEADS, "Controlla l'anticipo per Vespera Passengers.")
        limits['leadMinutes'] = int(lead)
        zone = get_local_timezone()
        try:
            dusk, dawn = _night(evening, zone, settings.LATITUDE, settings.LONGITUDE)
        except ValueError as exc:
            # At high latitudes the requested twilight can exist without both
            # Singularity crossings. Keep the sky usable, but book no fields.
            limits['reason'] = str(exc)
            return
        start = datetime.fromtimestamp(dusk / 1000, UTC)
        finish = datetime.fromtimestamp(dawn / 1000, UTC)
        current = as_utc(now or time_sim.SIMULATED_DATETIME or datetime.fromtimestamp(time.time(), UTC))
        local = current.astimezone(zone)
        # Today's plan, including the hours after midnight, must leave enough
        # time to prepare. A deliberately historical night remains reproducible.
        if local.date() == evening or (local.date() == evening + timedelta(days=1) and local.hour < 12):
            # One absolute lower bound, not a penalty between every pair of fields.
            start = max(start, current + timedelta(minutes=limits['leadMinutes'],
                                                    seconds=settings.IMAGING['overhead']))
        self.window = start, finish

    def keep_group(self, group):
        return not self.passenger or bool(group.imaging.get('best'))

    def single_field(self, obj):
        from astronomy.visibility import panel_plan
        members = getattr(obj, 'objects', ())
        if not self.passenger and (getattr(obj, 'is_mosaic_group', False) or members):
            return False
        info = getattr(obj, 'imaging', None) or {}
        grid = info.get('grid') or panel_plan(obj.fov)
        if info.get('crop') or grid.get('crop') or grid.get('panels') != 1:
            return False
        if not self.passenger or getattr(obj, 'vaonis_ref', None):
            return True
        # A synthetic group may still fit one native frame. Use the same
        # class/footprint rules as Orion, never a made-up catalogue ID.
        from analysis.orion_plan import manual_kind
        return manual_kind(dict(requestedDeg=grid.get('target'), kind=obj.object_type,
                                members=[m.name for m in members],
                                memberKinds=[m.object_type for m in members])) is not None

    def quantum(self, cycle):
        # A Passengers booking of 90 min 40 s at 10 s/frame really is 544 frames.
        return timedelta(seconds=cycle) if self.passenger else mini_quantum(cycle)

    def floor(self, t):
        if self.passenger:
            return t.replace(microsecond=t.microsecond // 1000 * 1000)
        return t.replace(second=0, microsecond=0)

    def ceil(self, t):
        cut = self.floor(t)
        return cut if cut == t else cut + self.tick

    def free(self, periods):
        """Intersect each UTC gap separately and align only its inner boundaries."""
        if self.passenger and self.window is None:
            return
        for a, b in periods:
            if self.passenger:
                a, b = max(a, self.window[0]), min(b, self.window[1])
            start, stop = self.ceil(a), self.floor(b)
            if (stop-start).total_seconds() >= min_seconds():
                yield start, stop

    def describe(self, obj):
        floor = depth_policy()['minMinutes']
        if not self.passenger and already_planned(obj):
            reason = 'already scheduled'
        elif not self.single_field(obj):
            reason = ('field not supported in a single-frame plan' if self.passenger
                      else 'crop or mosaic excluded from automatic plans')
        elif 0 < obj.imaging.get('remaining', 0) < floor * 60:
            reason = f'remaining integration below {floor} min'
        elif obj.imaging.get('remaining') and not obj.imaging.get('best'):
            reason = f'no compatible continuous window for this goal (min. {floor} min)'
        else:
            return
        obj.imaging['reason'] = f'{self.label} · {reason}'

    def best_slot(self, obj, periods, remaining, cycle, partial=False):
        """Use the beta's scoring model on feasible placements, including lunar edges."""
        from analysis import imaging as im
        from astronomy.time_utils import as_utc
        if (remaining < depth_policy()['minMinutes']*60 or not self.single_field(obj)
                or (not self.passenger and already_planned(obj))):
            return None
        weights = im.imaging_options().get('weights', im.DEFAULT_WEIGHTS)
        total = sum(weights)
        need(len(weights) == 6 and min(weights) >= 0 and math.isfinite(total) and total > 0,
             'Controlla i pesi della strategia.')
        curve, step = im._curve(obj), self.quantum(cycle)
        moon = [(as_utc(x), as_utc(y)) for x,y in getattr(obj,'moon_influence_periods', ())]
        priority = (im._priority(obj) - 1) / 4
        best = None
        prior = getattr(_planning,'prior',None)
        if prior:
            from astronomy.time_utils import UTC
            cutoff = datetime.fromtimestamp(prior['end'],UTC) + timedelta(seconds=im.imaging_options()['overhead'])
            periods = ((max(a,cutoff),b) for a,b in periods)
        for a, b in self.free(periods):
            tail = _duration(curve,remaining,step,a,b,partial,backwards=True)
            if not tail:
                continue
            last = b-tail
            span = (last-a)//self.tick
            starts = {a, last, a + (span//2)*self.tick, a + ((span+1)//2)*self.tick}
            for x,y in moon:
                after = self.ceil(y)
                if a <= after < b:
                    starts.add(after)
                until = self.floor(x)
                if a < until <= b:
                    before = _duration(curve,remaining,step,a,until,False,backwards=True)
                    if before:
                        starts.add(until-before)
            for start in sorted(starts):
                duration = _duration(curve,remaining,step,start,b,partial)
                if not duration:
                    continue
                end = start + duration
                seconds = duration.total_seconds()
                interference = sum(max(0,(min(end,y)-max(start,x)).total_seconds()) for x,y in moon)
                heights = [im.calculate_altaz(obj,start+duration*k)[0] for k in (0,0.5,1)]
                components = (
                    im._unit((b-a).total_seconds()/14400),
                    im._unit(curve.fraction(start,end) if curve else seconds/remaining),
                    im._unit(sum(heights)/270),
                    im._unit(1-interference/seconds),
                    1.0 if obj.fov else 0.5,
                    priority,
                )
                score = 100 * sum(w*v for w,v in zip(weights,components))/total
                if best is None or score > best[0]:
                    best = (score,start,end)
        return best

    def schedule(self, objects, start_time, end_time, strategy=None, min_duration=None,
                 max_overlap=None, use_margins=True, multi_night=True):
        """Book a field only if its final, device-aligned time is available.

        Respect the complete-goal policies of the six legacy strategies. The
        weighted window strategy may use partial integrations in multi-night mode.
        """
        from analysis import imaging as im, scheduling as sched
        from analysis.object_selection import calculate_object_score
        from astronomy.time_utils import as_utc
        from config import settings
        from models import SchedulingStrategy as Mode
        opts = im.imaging_options()
        limits = depth_policy()
        available = limits['available']
        if not available:
            return []
        strategy = strategy or settings.SCHEDULING_STRATEGY
        if min_duration is None:
            min_duration = settings.VISIBILITY_LIST_THRESHOLD_HOURS
        setup = timedelta(seconds=opts.get('overhead',0))
        ready = as_utc(start_time) + setup
        finish = as_utc(end_time)
        prior = getattr(_planning,'prior',None)
        if prior:
            ready = max(ready, datetime.fromtimestamp(prior['end'],ready.tzinfo) + setup)
        weighted = strategy == Mode.BEST_IMAGING_WINDOW
        partial = weighted and multi_night and opts.get('multi_night',True)
        candidates = []
        seen = set()
        for obj in objects:
            if not im.has_signal(obj) or not self.single_field(obj) or (not self.passenger and already_planned(obj)):
                continue
            _, _, remaining, cycle = im.exposure_budget(obj)
            if remaining < limits['minMinutes'] * 60 or obj.name in seen:
                continue
            raw = sched.find_visibility_window(obj,start_time,end_time,use_margins=use_margins)
            if sched.calculate_visibility_duration(raw) < min_duration:
                continue
            periods = list(self.free((max(as_utc(a),ready),min(as_utc(b),finish)) for a,b in raw))
            if not periods:
                continue
            curve, step = im._curve(obj), self.quantum(cycle)
            rank = None
            if not weighted:
                if not any(_duration(curve,remaining,step,a,b) for a,b in periods):
                    continue
                # A clear field takes priority, but does not suppress every other
                # candidate in unrelated intervals for the rest of the night.
                rank = (bool(getattr(obj,'near_moon',False)),
                        -calculate_object_score(obj,periods,strategy))
            seen.add(obj.name)
            candidates.append((rank,obj,periods,remaining,cycle,curve,step))

        booked = []
        if strategy == Mode.MAX_OBJECTS:
            cursor = ready
            while candidates and len(booked) < available:
                options = []
                for index,(rank,obj,periods,remaining,cycle,curve,step) in enumerate(candidates):
                    for a,b in periods:
                        start = max(self.ceil(cursor),a)
                        duration = _duration(curve,remaining,step,start,b)
                        if duration:
                            options.append((start+duration,rank,index,start))
                            break
                if not options:
                    break
                end,_,index,start = min(options)
                booked.append((start,end,candidates.pop(index)[1]))
                cursor = end + setup
        elif weighted:
            # Once another field takes part of an opening, its old score no
            # longer describes the integration that can actually be scheduled.
            # Re-evaluate only changed gaps, at most six passes on the phone.
            cache = {}
            while candidates and len(booked) < available:
                best = None
                for index,(_,obj,periods,remaining,cycle,_,_) in enumerate(candidates):
                    gaps = tuple(self.free(sched._free_intervals(periods,booked,setup)))
                    if not gaps:
                        continue
                    previous,slot = cache.get(obj.name,(None,None))
                    if previous != gaps:
                        slot = self.best_slot(obj,gaps,remaining,cycle,partial)
                        cache[obj.name] = (gaps,slot)
                    if slot and (best is None or slot[0] > best[0]):
                        best = (*slot,index)
                if best is None:
                    break
                _,start,end,index = best
                booked.append((start,end,candidates.pop(index)[1]))
                booked.sort(key=lambda slot:slot[0])
        else:
            for rank,obj,periods,remaining,cycle,curve,step in sorted(candidates,key=lambda x:x[0]):
                if len(booked) >= available:
                    break
                gaps = sched._free_intervals(periods,booked,setup)
                for start,limit in self.free(gaps):
                    duration = _duration(curve,remaining,step,start,limit)
                    if duration:
                        end = start + duration
                        break
                else:
                    continue
                booked.append((start,end,obj))
                booked.sort(key=lambda slot:slot[0])
        return [(a.astimezone(start_time.tzinfo),b.astimezone(start_time.tzinfo),obj)
                for a,b,obj in booked]


@contextmanager
def profile():
    """Select the mobile strategy only while the matching site is active."""
    from analysis import imaging
    from analysis.plan_export import MINI, PASSENGER
    from config import settings
    scope = settings.DEFAULT_SCOPE_ID
    passenger = scope == PASSENGER and getattr(_planning, 'requested', False)
    active = (scope == MINI or passenger) and imaging.imaging_options().get('mount') == 'altaz'
    token = imaging.planning_profile.set(_DepthProfile(passenger) if active else None)
    try:
        yield
    finally:
        imaging.planning_profile.reset(token)


def with_planning(original_calculate):
    """Bind the settings and Mini queue to one request and its frozen snapshots."""
    from analysis.plan_export import MINI, PASSENGER

    @wraps(original_calculate)
    def calculate(params):
        # A local user action can constrain the planning horizon. It never
        # sets a send token or changes the observatory, ledger or telescope.
        key = params.get('miniafter')
        with _session_lock:
            prior = _sessions.get(key) if key else None
        if key and (not prior or params.get('scope') != MINI or params.get('mount') != 'altaz'
                    or prior['site'] != params.get('location') or prior['position'] != params.get('position')
                    or params.get('date') not in ('', None, prior['evening'])):
            raise Problem('Riferimento scaduto o configurazione cambiata. Ricalcola la notte e rileggi Piani sul Mini.')
        _planning.prior = prior
        _planning.requested = 'deepmin' in params
        _planning.lead = str(params.get('passengerlead', '0'))
        _planning.choices = (str(params.get('deepmin','auto')),str(params.get('deepmax','6')))
        _planning.limits = None
        try:
            result = original_calculate(params)
            mini = result.get('scopeId') == MINI and result.get('mount') == 'altaz'
            passenger = (_planning.requested and result.get('scopeId') == PASSENGER
                         and result.get('mount') == 'altaz')
            if mini or passenger:
                limits = _planning.limits
                need(limits is not None, 'Ricalcola la notte con il profilo selezionato.')
                result['deep'] = limits
                prefix = 'Mini Sync' if mini else 'Vespera Passengers'
                result['report'] = prefix + ' · ' + depth_text(limits) + '\n' + result['report']
                for snapshot in result.snapshots.values():
                    snapshot['deep'] = dict(limits)
            if mini:
                # Derive calendar labels from the same site-local instants
                # as the export, even when the phone uses another time zone.
                result['miniDays'] = {
                    mode: [[date.fromisoformat(t[:10]).strftime('%d/%m') for t in row['local']]
                           for row in snap['blocks']]
                    for mode,snap in result.snapshots.items()}
            if prior:
                need(result['date'] == prior['evening'],
                     'La notte è cambiata. Ricalcola la notte e rileggi Piani sul Mini.')
                from astronomy.time_utils import timezone_for
                suffix = stamp(prior['end'],timezone_for(result['timezone']))
                for snapshot in result.snapshots.values():
                    snapshot['miniQueue'] = prior['stamp']
                result['miniAfter'] = suffix
                result['report'] = 'Mini Sync · after the existing schedule ending ' + suffix + '\n' + result['report']
            return result
        finally:
            _planning.requested = False
            _planning.lead = '0'
            _planning.prior = _planning.limits = _planning.choices = None

    return calculate


def minute_bounds(row):
    # Stay entirely within the approved window, including across midnight/DST.
    return math.ceil(row['startUTC']/60)*60, math.floor(row['endUTC']/60)*60


def observing_date(t, zone):
    # Civil-date check for the planner's noon-to-noon search interval.
    # Exact eligibility is governed by the computed, site-specific nightUTC.
    local = datetime.fromtimestamp(t, zone)
    return local.date() - timedelta(days=int(local.hour < 12))


def night_label(night):
    evening = date.fromisoformat(night['evening'])
    morning = evening + timedelta(days=1)
    return f"Notte {evening:%d/%m/%Y} → {morning:%d/%m/%Y} · {night['timezone']}"


def check_night(night, zone, anchor, start, end):
    """Validate the actual dates independently of an echoed scheduleTime."""
    evening = date.fromisoformat(night['evening'])
    lo, hi = night['nightUTC']
    need(lo <= anchor <= start < end <= hi and
         all(observing_date(t, zone) == evening for t in (lo, anchor, start, end-1)),
         'Riferimento o orari fuori dalla notte scelta. Ricalcola la notte.')
    if datetime.fromtimestamp(lo, zone).date() == evening:
        need(datetime.fromtimestamp(anchor, zone).date() == evening,
             'Il riferimento del piano deve cadere nella sera scelta.')


def night_reference(plan, zone):
    # Field 17 identifies the observing night, independently of fields 5/6.
    # Midnight at the start of the evening date is part of the preceding night.
    # For post-midnight-only selections retain a point in the original evening,
    # even when the first target of the full plan has been deselected.
    first = minute_bounds(plan['blocks'][0])[0]
    evening = date.fromisoformat(plan['evening'])
    anchor = first
    if datetime.fromtimestamp(first, zone).date() != evening:
        lo = plan['nightUTC'][0]
        candidate = math.ceil(lo/60)*60
        if datetime.fromtimestamp(candidate, zone).date() == evening:
            anchor = candidate
        elif datetime.fromtimestamp(lo, zone).date() == evening:
            anchor = math.ceil(lo)
    for row in plan['blocks']:
        check_night(plan, zone, anchor, *minute_bounds(row))
    return anchor


def check_rows(plan, export):
    notes = []
    policy = plan.get('deep')
    if policy:
        names = [b['name'] for b in plan['blocks']]
        if len(set(names)) != len(names):
            notes.append('Oggetto duplicato. Ricalcola la notte.')
        if len(names) + policy['booked'] > policy['maxObjects']:
            notes.append('Superato il limite di oggetti per notte.')
    for row in export.review(plan):
        a, b = minute_bounds(row)
        issues = [i for i in row['issues'] if i not in ('Under 10 min','Under 10 min after conversion')]
        if b-a < MIN_BLOCK:
            issues.append('servono 10 minuti interi')
        elif policy and b-a < policy['minMinutes']*60:
            issues.append(f"servono almeno {policy['minMinutes']} minuti netti")
        if b>a and not (row.get('windowUTC') and row['windowUTC'][0] <= a < b <= row['windowUTC'][1]):
            issues.append('fuori dalla finestra di visibilità')
        if not (math.isfinite(row['sunMaxEndpointDeg']) and row['sunMaxEndpointDeg'] < 0):
            issues.append('controlla gli orari del Sole')
        if issues:
            notes.append(f"{row['name']} · " + ', '.join(issues))
    return notes


def summary(plan, nf):
    zone = nf.timezone_for(plan['timezone'])
    label = nf.export.FILTERS.get(plan['filter'], (0, plan['filter']))[1]
    gain = 'Auto' if plan['gain'] is None else str(plan['gain'])
    lines = [night_label(plan),
             f"{plan['site']} · {plan['mount']} · {label} · {plan['frame']:g} s · Gain {gain}"]
    if plan.get('deep'):
        lines.append(depth_text(plan['deep']))
    for row in plan['blocks']:
        a, b = minute_bounds(row)
        lines.append(row['name'] + ' · ' + str(max(0,(b-a)//60)) + ' min')
        lines.append(stamp(a, zone) + ' → ' + stamp(b, zone))
    return '\n'.join(lines)


def make_schedule(plan, site, ident, client, nf, dt):
    need(plan['scope'] == nf.export.MINI and plan['mount'] == 'altaz',
         'Seleziona DWARF mini in Alt/Az.')
    issues = check_rows(plan, nf.export)
    need(not issues, 'Da correggere prima di inviare\n' + '\n'.join(issues))
    need(-90 <= site[0] <= 90 and -180 <= site[1] <= 180, 'Verifica la posizione.')
    ms = time.time_ns() // 1000000
    schedule = dt.native(plan, site, client+str(ms), ident[1], int(time.time()))
    tasks = []
    for i, (row, (_, task)) in enumerate(zip(plan['blocks'], schedule['tasks']), 1):
        a, b = minute_bounds(row)
        task.update(startTime=a, endTime=b)
        tasks.append((client+str(ms+i), task))
    need(tasks and len(tasks) == len(plan['blocks']), 'Numero di campi inatteso.')
    # Preserve the exact UTC boundaries of the approved minute-aligned tasks.
    # 'night' stays on the phone for independent checks after a restart.
    anchor = night_reference(plan, nf.timezone_for(plan['timezone']))
    schedule.update(start=tasks[0][1]['startTime'], end=tasks[-1][1]['endTime'], tasks=tasks,
                    setup=plan['overhead'],
                    scheduleTime=anchor, night=dict(evening=plan['evening'],
                        timezone=plan['timezone'], nightUTC=list(plan['nightUTC'])))
    # Put the catalogue label in the plan name; individual exposures use
    # the native manual-coordinate path, so no atlas ID is fabricated.
    label = re.match(r'^(?:M|NGC|IC|SH2[- ]?|C) *[0-9]+[A-Za-z]?\b',plan['blocks'][0]['name'],re.I)
    if label:
        title = label.group().upper()
        if len(tasks) > 1:
            title += ' +' + str(len(tasks)-1)
        schedule['name'] = "AstroScope " + title + " " + plan['evening'] + ' ' + schedule['id'][-6:]
    return schedule


def encode(schedule, w):
    # device_id = 4. No top-level MAC, password or lock. Keep an absent
    # optional hardware_version absent. Explicit 0 is a different case.
    p, sid = w.pack, schedule['id']
    def js(obj):
        return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    tasks = [(13, p((1, sid), (2, js(task)), (7, tid), (9, 1), (10, 2)))
             for tid, task in schedule['tasks']]
    hardware = [] if schedule['hardware'] is None else [(19, schedule['hardware'])]
    data = p((1, sid), (2, schedule['name']), (3, 4), (5, schedule['start']),
             (6, schedule['end']), (8, schedule['created']), (9, schedule['created']),
             (10, 1), *tasks, (15, 1), (16, js(schedule['params'])),
             (17, schedule['scheduleTime']), *hardware)
    return p((1, data))


class Mini:
    """One sequential DWARF connection. Only create is a mutating operation."""
    def __init__(self, link, wire, dt):
        self.link, self.w, self.dt = link, wire, dt
        self.lost_control = self.attempted = False
        self.profile = ''
        self.stage = 'connessione'

    def exchange(self, cmd, payload=b''):
        w, link = self.w, self.link
        p, one, fields = w.pack, w.one, w.fields
        self.stage = {16405:'stato Mini', 16102:'elenco piani', 16103:'dettaglio piano',
                      16100:'invio del nuovo piano'}[cmd]
        if cmd == 16100:
            need(not self.attempted and not self.lost_control, 'Invio non consentito.')
            self.attempted = True
        mod = 14 if cmd == 16405 else 13
        need(time.monotonic() < link.deadline, 'Sessione scaduta.')
        link.send(p((1,3), (2,2), (3,4), (4,mod), (5,cmd), (6,0),
                    (7,payload), (8,link.client)))
        for _ in range(160):
            packet = link.receive()
            a,b,d,m,c,t = (one(packet, n) for n in range(1,7))
            if t == 2:
                if d == 4 and c == 15223:
                    role = fields(one(packet, 7, b''))
                    if one(role, 1) or one(role, 2):
                        self.lost_control = True
                continue
            if (m,c) != (mod,cmd):
                continue
            need(d == 4, 'Il dispositivo non è un DWARF mini.')
            need((t in (1,3) and (a,b) == (1,8)) or (t == 1 and a == 3),
                 f'Risposta non riconosciuta · T{t} v{a}.{b}')
            need(one(packet,8,b'') in (b'',link.client.encode()), 'Risposta per un altro client.')
            self.profile = f'T{t} v{a}.{b}'
            reply = fields(one(packet,7,b''))
            if cmd != 16100:
                code = error_code(one(reply, 7 if cmd == 16405 else 2))
                need(code == 0, self.stage + ' · ' + note(code))
            return reply
        raise Problem('Nessuna risposta pertinente per ' + self.stage)

    def control(self):
        state = self.exchange(16405)
        one, fields = self.w.one, self.w.fields
        conn = fields(one(state,8,b''))
        role = fields(one(conn,1,b''))
        need(1 in conn and one(role,1) == 0 and not one(role,2) and not self.lost_control,
             'Controllo non disponibile. Verifica gli altri client collegati e il blocco in DWARFLAB.')
        # When reported, test the exclusive activity of both cameras,
        # motors and focus. Absent sensors never certify an idle telescope.
        for key in (2,3,4,5,10,11):
            subsystem = fields(one(state,key,b''))
            exclusive = fields(one(subsystem,1,b''))
            if not exclusive:
                continue
            need(len(exclusive) == 1, 'Stato attività ambiguo.')
            variant = next(iter(exclusive))
            max_tag = 8 if key in (2,3,5) else 4
            need(1 <= variant <= max_tag, 'Attività Mini non riconosciuta.')
            current = fields(one(exclusive,variant,b''))
            if key == 5 and variant == 5:
                if current:
                    sub = next(iter(current))
                    need(len(current) == 1 and 1 <= sub <= 4, 'Stato puntamento non riconosciuto.')
                    goto = fields(one(current, sub, b''))
                    need(one(goto,1) in (0,3), 'Puntamento in corso. Attendi prima di sincronizzare.')
                continue
            sentry = (key in (2,3) and variant == 8) or (key == 5 and variant == 7)
            need(one(current,1) in ((0,) if sentry else (0,3)),
                 f'Mini occupato · attività {key}/{variant}. Attendi la fine e ricontrolla.')

    def listing(self):
        reply = self.exchange(16102)
        need(not (set(reply) - {1,2}) or 1 in reply, 'Elenco piani non riconosciuto.')
        plans = []
        for raw in reply.get(1, []):
            tags = self.w.fields(raw)
            plans.append(dict(self.dt.summary(raw), anchor=self.w.one(tags,17), fields=tags.get(13,())))
        ids = [row['id'] for row in plans]
        need(len(set(ids)) == len(ids) and all(0 < len(i.encode()) <= 256 for i in ids),
             'ID dei piani assenti o duplicati.')
        return plans

    def complete_counts(self, plans, snapshot):
        if not snapshot or not snapshot.get('deep'):
            return
        for p in current_plans(plans,snapshot):
            if not p.get('fields'):
                row, data = self.detail(p['id'])
                need(all(row[k]==p[k] for k in ('start','end','state')),
                     'Coda cambiata. Rileggi Piani sul Mini.')
                p['fields'] = data.get(13,())

    def queue(self, zone, zone_name, snapshot=None, host=None):
        plans = sorted(self.listing(), key=lambda p:p['start'], reverse=True)
        states = {0:'iniziale', 1:'in attesa di scatto', 2:'in ripresa',
                  3:'completato', 4:'scaduto'}
        lines = [f"Piani sul Mini · {len(plans)} · sola lettura", 'Orari in ' + zone_name]
        for p in plans:
            state = states.get(p['state'], 'stato sconosciuto')
            sync = 'sincronizzato' if p['synced'] == 1 else 'sincronizzazione non confermata'
            name = ' '.join(p['name'].split())[:100] or 'Piano senza nome'
            lines.extend(['', name, state + ' · ' + sync])
            if not 0 < p['start'] < p['end']:
                lines.append('Orari da verificare in DWARFLAB.')
                continue
            lines.append(stamp(p['start'],zone) + ' → ' + stamp(p['end'],zone))
            if p['anchor']:
                lines.append('Riferimento piano · ' + stamp(p['anchor'],zone))
                if name.startswith('AstroScope ') and (observing_date(p['anchor'],zone)
                                                       != observing_date(p['start'],zone)):
                    lines.append('Attenzione · riferimento e ripresa su notti diverse.')
        if any(p['state'] in (1,2) for p in plans):
            lines.append('\nNon reinviare i piani in attesa o in corso. Controlla la notte in DWARFLAB.')
        lines.append('Nessuna modifica al Mini.')
        try:
            self.complete_counts(plans,snapshot)
            extra = remember_queue(plans,snapshot,self.w,host)
        except Problem as exc:
            return dict(message='\n'.join(lines+[str(exc)]))
        if extra.get('full'):
            lines.append(extra['reason'])
        elif extra.get('booked'):
            lines.append(f"Oggetti già sul Mini per questa notte · {extra['booked']}. Ricalcola per includerli nel limite.")
        return dict(message='\n'.join(lines), **extra)

    def detail(self, sid):
        raw = self.w.one(self.exchange(16103, self.w.pack((1,sid))),1,b'')
        row = self.dt.summary(raw)
        need(row['id'] == sid and row['model'] == 4, 'ID o modello del piano diverso.')
        data = self.w.fields(raw)
        need(self.w.one(data,15) == 1, 'Versione parametri non supportata.')
        return row, data

    def inspect(self):
        self.control()
        plans = self.listing()
        need(plans, 'Serve un piano di riferimento sincronizzato in DWARFLAB.')
        macs, versions = set(), set()
        for row in plans:
            need(row['model'] in (0,4), 'Modelli discordanti nello storico.')
            if row['mac']:
                macs.add(clean_mac(row['mac']))
            if row['hardware'] != -1:
                versions.add(row['hardware'])
        # Check both native references in the observed setup, even when
        # their list entries carry a MAC. Do not copy any old task into a plan.
        ordered = sorted(plans, key=lambda x:(x['state'] == 3, x['start']), reverse=True)
        for ref in ordered[:2]:
            row, _ = self.detail(ref['id'])
            need(row['synced'] == 1, 'Il piano di riferimento non risulta sincronizzato.')
            macs.add(clean_mac(row['mac']))
            if row['hardware'] != -1:
                versions.add(row['hardware'])
        need(len(macs) == 1 and len(versions) <= 1 and all(0 <= v < 2**31 for v in versions),
             'Identità o hardware discordanti. Verifica il Mini in DWARFLAB.')
        need(not self.lost_control, 'Controllo del Mini cambiato.')
        return (next(iter(macs)), next(iter(versions), None)), plans

    def verify(self, receipt):
        """Neither an ACK nor a matching time window is evidence of a match."""
        wanted = receipt['schedule']
        sid = wanted['id']
        listing = self.listing()
        matching = [p for p in listing if p['id'] == sid]
        need(len(matching) == 1, 'ID non trovato nella lista del Mini.')
        saved, data = self.detail(sid)
        need(digest(clean_mac(saved['mac'])) == receipt['fingerprint'],
             'Dispositivo diverso da quello confermato.')
        for key in ('name','start','end'):
            need(saved[key] == wanted[key], 'Piano presente, campo diverso · ' + key)
        need(saved['state'] in (1,2,3) and saved['synced'] == 1,
             'Piano presente ma il Mini non conferma lo stato sincronizzato.')
        if wanted['hardware'] is not None:
            need(saved['hardware'] == wanted['hardware'], 'Versione hardware diversa.')
        one = self.w.one
        need(one(data,14) == 0 and one(data,17) == wanted['scheduleTime'],
             'Piano presente, modalità o data della notte diverse.')
        if 'night' in wanted:
            night = wanted['night']
            zone = self.dt.timezone_for(night['timezone'])
            check_night(night, zone, one(data,17), saved['start'], saved['end'])
            row = matching[0]
            need(row['start'] == saved['start'] and row['end'] == saved['end'] and
                 (not row['anchor'] or row['anchor'] == one(data,17)),
                 'Elenco e dettaglio del Mini riportano date diverse.')
        params = json.loads(one(data,16,b''))
        need(coordinates(params) == receipt['location'], 'Piano presente, posizione diversa.')
        for key, value in wanted['params'].items():
            need(params.get(key) == value, 'Piano presente, impostazione diversa · ' + key)
        tasks = {}
        for raw in data.get(13, []):
            task = self.w.fields(raw)
            tid = one(task,7,b'').decode()
            need(tid and tid not in tasks and one(task,1,b'').decode() == sid
                 and one(task,8) == 0 and one(task,9) == 1, 'Riferimento attività diverso.')
            tasks[tid] = json.loads(one(task,2,b''))
        need(len(tasks) == len(wanted['tasks']), 'Numero di campi diverso.')
        for tid, expected in wanted['tasks']:
            need(tid in tasks, 'ID del campo non trovato.')
            for key, val in expected.items():
                if key in ('count','stacked'):  # progress, not exposure requests
                    continue
                actual = tasks[tid].get(key)
                if key in ('ra','dec'):
                    valid = type(actual) in (float,int) and math.isclose(actual,val,rel_tol=0,abs_tol=1e-6)
                else:
                    valid = actual == val and (type(actual) == bool) == (type(val) == bool)
                need(valid, 'Piano presente, parametro diverso · ' + key)
        return saved['state']


def ready(schedule, plans, current, zone):
    delay = schedule['start'] - current
    need(delay > 0, 'Orario di inizio trascorso. Ricalcola la notte.')
    need(delay <= MAX_WAIT, 'Troppo presto. Ripeti Check device dalle ' +
         stamp(schedule['start']-MAX_WAIT, zone) + '.')
    for p in plans:
        need(p['id'] != schedule['id'], 'ID già presente sul Mini.')
        need(p['state'] != 2, 'Ripresa in corso. Attendi la conclusione.')
        need(p['end'] > p['start'], 'Orari incoerenti in un piano esistente.')
        need(not (p['start'] < schedule['end'] and schedule['start'] < p['end']),
             'Conflitto con un piano già presente. Apri Piani sul Mini per ricalcolare. Nessun piano sostituito.')
        if p['state'] == 1:
            gap = max(schedule['start']-p['end'],p['start']-schedule['end'])
            need(gap >= schedule.get('setup',0),
                 'Tempo di preparazione insufficiente fra i due piani. Apri Piani sul Mini per ricalcolare.')


def receipt_for(schedule, ident):
    # Re-open after restarting Pythonista, including if tonight's plan changed.
    # No raw MAC, telescope IP or site coordinates are needed for verification.
    params = schedule['params']
    redacted = {k:v for k,v in params.items() if k not in ('latitude','longitude')}
    return dict(status='uncertain', timeUTC=time.time(), device=ident[0][-6:],
                fingerprint=digest(ident[0]), location=coordinates(params),
                schedule=dict(schedule, params=redacted), format='mini-sync-1')


def waiting(old):
    if old.get('status') != 'uncertain':
        return False
    # An unconfirmed upload may have started. Keep the guard until the
    # end of its full interval, even if an earlier read returned no record.
    return time.time() <= old.get('schedule',{}).get('end',float('inf'))


def verified_text(old, state):
    label = {1:'in attesa di scatto',2:'ripresa in corso',3:'completato'}[state]
    schedule = old['schedule']
    if 'night' not in schedule:
        return ('Piano RC1 presente sul Mini · ' + label + '\n' + schedule['name'] +
                '\nNotte non convalidata. Controlla le date in DWARFLAB. Non reinviare.')
    night = schedule['night']
    morning = date.fromisoformat(night['evening']) + timedelta(days=1)
    from astronomy.time_utils import timezone_for
    zone = timezone_for(night['timezone'])
    count = len(schedule['tasks'])
    return ('VERIFICATO SUL MINI · dati riletti · ' + label + '\n' + schedule['name'] +
            '\n' + night_label(night) +
            ('\n1 oggetto' if count == 1 else f'\n{count} oggetti') +
            ' · ' + stamp(schedule['start'],zone) + ' → ' + stamp(schedule['end'],zone) +
            f'\nControlla in DWARFLAB la mezzanotte del {morning:%d/%m}, senza modificare il piano.' +
            '\nNon inviare una seconda volta.')


def uncertain(old, detail):
    return ('ESITO INCERTO · ' + old.get('schedule',{}).get('name','ultimo invio') + '\n' + detail +
            '\nNon reinviare. Ricollega il Mini e premi Verifica ultimo invio. Controlla anche DWARFLAB.')


def sheet(plan):
    from mobile_app import night_files as nf
    if plan['scope'] != nf.export.MINI:
        return nf.export.sheet(plan)
    zone = nf.timezone_for(plan['timezone'])
    first = minute_bounds(plan['blocks'][0])[0]
    notes = check_rows(plan, nf.export)
    lines = ['MINI SYNC · anteprima ai minuti interi', summary(plan,nf),
             'Invio dalle ' + stamp(first-MAX_WAIT,zone)]
    lines.extend(notes)
    return '\n'.join(lines)+ '\n\nCalcolo originale di AstroScope\n' + nf.export.sheet(plan)

class MiniTransfers:
    """Supervised Mini operations shared by a single mobile server."""

    def mini(self, action, body, plan, site, decode):
        try:
            return self.perform(action, body, plan, site, decode)
        except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
            return dict(message='Controllo interrotto · ' + reason(exc) +
                        ('\nVerifica ultimo invio prima di riprovare.' if action == 'sync' else ''))

    def persist(self, path, receipt, status, message):
        from mobile_app import night_files as nf
        try:
            nf.save(path, dict(receipt, status=status))
        except (OSError,ValueError):
            message += '\nRicevuta locale non aggiornata. Usa Verifica ultimo invio.'
        return dict(message=message)

    def read_again(self, host, rec, path, context=''):
        from mobile_app import dwarf_wire as w, dwarf_transfer as dt
        # A fresh connection. This function can only read the device.
        try:
            with w.connect(host,self.client) as link:
                state = Mini(link,w,dt).verify(rec)
        except Exception as exc:
            return dict(message=uncertain(rec,context+reason(exc)))
        return self.persist(path, rec, 'verified', verified_text(rec,state))

    def perform(self, action, body, plan, site, decode):
        from mobile_app import night_files as nf, dwarf_wire as w, dwarf_transfer as dt
        pending, self.pending = self.pending, None
        try:
            host = w.local_address(body['host'])
        except (ValueError, KeyError):
            raise Problem('Inserisci l’IPv4 locale del tuo Mini.') from None
        if action == 'queue':
            # Read only. No site, approval, receipt, camera or control needed.
            tz = body.get('timezone') or 'UTC'
            need(isinstance(tz,str) and re.fullmatch(r'[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*', tz),
                 'Fuso orario non valido.')
            zone = nf.timezone_for(tz)
            with w.connect(host,self.client) as link:
                return Mini(link,w,dt).queue(zone,tz,plan,host)
        path = nf.session.STORE.parent / '.night-transfer' / 'latest.json'
        need(not path.is_symlink() and not path.parent.is_symlink(), 'Cartella ricevute non valida.')
        old = decode(path.read_bytes()) if path.exists() else {}
        need(isinstance(old,dict), 'Ricevuta locale non valida.')
        if action == 'recover':
            need(old.get('format') == 'mini-sync-1' and old.get('status') in ('uncertain','verified'),
                 'Nessun invio Mini Sync da verificare.')
            return self.read_again(host,old,path)
        need(action in ('inspect','sync'), 'Azione non supportata.')
        if action == 'sync':
            need(pending and pending['token'] == body.get('token') and pending['host'] == host
                 and pending['plan'] == plan and pending['site'] == tuple(site)
                 and pending['job'] == body['job'] and body.get('confirm') is True
                 and time.monotonic() < pending['expiry'], 'Conferma scaduta o modificata. Ripeti Check device.')
        if waiting(old):
            return dict(message=uncertain(old,'È presente una ricevuta in sospeso.'))
        zone = nf.timezone_for(plan['timezone'])
        with w.connect(host,self.client) as link:
            device = Mini(link,w,dt)
            ident, plans = device.inspect()
            device.complete_counts(plans,plan)
            if 'miniQueue' in plan:
                need(plan['miniQueue'] == queue_stamp(current_plans(plans,plan),host),
                     'Coda o Mini cambiati. Rileggi Piani sul Mini e ricalcola. Nessun invio.')
            if plan.get('deep'):
                count = field_count(current_plans(plans,plan))
                need(count+len(plan['blocks']) <= plan['deep']['maxObjects'],
                     f"Limite della notte superato · {count} già sul Mini. Apri Piani sul Mini e ricalcola.")
            if action == 'inspect':
                info = [f"Mini …{ident[0][-6:]} · {device.profile} · {len(plans)} piani presenti"]
                try:
                    schedule = make_schedule(plan,site,ident,self.client,nf,dt)
                    info.extend([schedule['name'],summary(plan,nf),
                                 'Riferimento piano · ' + stamp(schedule['scheduleTime'],zone)])
                    ready(schedule, plans, time.time(), zone)
                except (ValueError,TypeError,KeyError) as exc:
                    return dict(message='\n'.join(info+[reason(exc),'Nessun invio.']))
                token = secrets.token_urlsafe(24)
                self.pending = dict(token=token, expiry=time.monotonic()+REVIEW_TTL,
                    host=host, ident=ident, site=tuple(site), job=body['job'],
                    plan=plan, schedule=schedule)
                info.append('Pronto per la conferma · 3 minuti. Nessun invio automatico.')
                return dict(message='\n'.join(info), token=token)
            need(ident == pending['ident'], 'Mini diverso da quello confermato.')
            schedule = pending['schedule']
            payload = encode(schedule,w)
            need(len(payload) < w.LIMIT-512, 'Piano troppo grande.')
            # Re-read host/idle flags immediately before committing.
            device.control()
            need(time.monotonic() < pending['expiry'], 'Conferma scaduta. Ripeti Check device.')
            need(not device.lost_control, 'Controllo del Mini cambiato.')
            check_night(plan, zone, schedule['scheduleTime'], schedule['start'], schedule['end'])
            ready(schedule,plans,time.time(),zone)
            rec = receipt_for(schedule,ident)
            with nf.session.LOCK:
                need(nf.session.read_store()['revision'] == plan['revision'],
                     'Configurazione aggiornata. Ricalcola la notte.')
                # Never send if the durable receipt cannot be written.
                nf.save(path,rec)
                try:
                    ready(schedule,plans,time.time(),zone)
                    reply = device.exchange(16100,payload)
                    code = error_code(w.one(reply,3))
                    if code or reply.get(2):
                        failure = note(code) if code else 'conflitto con un altro piano'
                        return self.persist(path,rec,'refused','RIFIUTATO · '+failure+
                            '\nNessun piano sostituito. Verifica gli orari in DWARFLAB.')
                    # ID-less ACKs and T3 notifications never prove success.
                    state = device.verify(rec)
                except Exception as exc:
                    if not device.attempted:
                        return self.persist(path,rec,'not_sent','Invio non eseguito · '+reason(exc))
                    context = device.stage + ' · ' + reason(exc) + '\nRilettura · '
                else:
                    return self.persist(path,rec,'verified',verified_text(rec,state))
        time.sleep(0.45)
        return self.read_again(host,rec,path,context)
