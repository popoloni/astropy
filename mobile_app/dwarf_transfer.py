"""Experimental Mini scheduling. Never replace, cancel, unlock or drive the mount."""
import json
import math
from datetime import datetime
from astronomy.time_utils import localize, timezone_for
from analysis.plan_export import FILTERS, MINI, SHUTTER, review
from mobile_app.dwarf_wire import check, fields, one, pack


def native(plan, site, identifier, hardware, now):
    if (plan['scope'] != MINI or not plan['blocks'] or
            any(row['issues'] for row in review(plan))):
        raise ValueError('Resolve the selected blocks before scheduling.')
    latitude, longitude, city = site
    options = dict(cityName=city, latitude=latitude, longitude=longitude,
                   focusMode=0, calibrationMode=0)
    mode, label = FILTERS[plan['filter']]
    frame = plan['frame']
    tasks = []
    for row in plan['blocks']:
        a = math.ceil(row['startUTC'])
        # Whole shutter cycles ending inside the original visibility window.
        cycle = round(frame * 10)
        quantum = cycle // math.gcd(cycle, 10)
        z = a + (math.floor(row['endUTC']) - a) // quantum * quantum
        if z-a < 600:
            raise ValueError('Less than 10 min after rounding to whole cycles.')
        task = dict(startTime=a, endTime=z, ra=row['raDeg']/15, dec=row['decDeg'],
                    name='Manual', wellknownName='', atlasSortTypeValue=-6, cometQueryName='',
                    shutterName=f'{frame:g}', shutterIndex=SHUTTER[frame],
                    filterModeName=label, filterModeIndex=mode, gainIndex=plan['gain'],
                    gainName=str(plan['gain']), count=0, stacked=0, rotation=-1,
                    horizontalScale=100, verticalScale=100, isMosaicMode=False)
        tasks.append((identifier + '-' + str(row['id']), task))
    midnight = localize(datetime.fromisoformat(plan['evening']), timezone_for(plan['timezone']))
    return dict(id=identifier, scheduleTime=int(midnight.timestamp()), name='AstroScope ' + plan['evening'] + ' ' + identifier[-6:],
                start=tasks[0][1]['startTime'], end=tasks[-1][1]['endTime'],
                created=now, hardware=hardware, params=options, tasks=tasks)


def encode(schedule):
    sid = schedule['id']
    items = [(13, pack((1, sid), (2, json.dumps(params, allow_nan=False)),
                       (7, tid), (9, 1), (10, 2))) for tid, params in schedule['tasks']]
    return pack((1, sid), (2, schedule['name']), (3, 4), (5, schedule['start']),
                (6, schedule['end']), (8, schedule['created']), (9, schedule['created']),
                (10, 1), *items, (15, 1), (16, json.dumps(schedule['params'], allow_nan=False)),
                (17, schedule['scheduleTime']), (19, schedule['hardware']))


def summary(raw):
    msg = fields(raw)
    return dict(id=one(msg, 1, b'').decode(), name=one(msg, 2, b'').decode(),
                start=one(msg, 5), end=one(msg, 6), state=one(msg, 10),
                hardware=one(msg, 19, -1), model=one(msg, 3),
                synced=one(msg, 18), mac=one(msg, 4, b'').decode())


def detail(link, sid):
    response = link.request(16103, pack((1, sid)))
    check(response, 2)
    raw = one(response, 1, b'')
    if not sid or summary(raw)['id'] != sid:
        raise ValueError('Schedule not found on this device')
    return raw


def inspect(link):
    state = link.request(16405)
    check(state, 7)
    connection = fields(one(state, 8, b''))
    role = fields(one(connection, 1, b''))
    host = 1 in connection and one(role, 1) == 0 and not one(role, 2)
    response = link.request(16102)
    check(response, 2)
    plans = [summary(raw) for raw in response.get(1, [])]
    # Require a known, non-empty native identity before enabling an experimental write.
    identity = None
    if plans:
        raw = detail(link, plans[0]['id'])
        ref = summary(raw)
        import re
        mac = ref['mac'].replace(':', '').replace('-', '').upper()
        if (ref['id'] == plans[0]['id'] and re.fullmatch('[0-9A-F]{12}', mac) and mac != '0'*12 and
                ref['model'] == 4 and ref['hardware'] >= 0 and one(fields(raw), 15) == 1):
            identity = (mac, ref['hardware'])
    return host, identity, plans


def available(schedule, plans, now):
    if not 0 < schedule['start'] - now <= 43200:
        raise ValueError('Sync within 12 hours before the first block, not after it starts.')
    for other in plans:
        if (other['id'] == schedule['id'] or other['state'] == 2 or
                other['end'] <= other['start'] or
                other['start'] < schedule['end'] and schedule['start'] < other['end']):
            raise ValueError('Busy or conflicting schedule. No replacement allowed.')


def verify(link, schedule):
    response = link.request(16102)
    check(response, 2)
    if not any(summary(raw)['id'] == schedule['id'] for raw in response.get(1, [])):
        raise ValueError('Not found in device list')
    raw = detail(link, schedule['id'])
    saved = summary(raw)
    msg = fields(raw)
    if (saved['model'] != 4 or saved['synced'] != 1 or saved['state'] not in (1, 2, 3)
            or one(msg, 17) != schedule['scheduleTime'] or one(msg, 15) != 1
            or any(saved[k] != schedule[k] for k in ('name', 'start', 'end', 'hardware'))
            or json.loads(one(msg, 16, b'')) != schedule['params']):
        raise ValueError('Device schedule differs')
    actual = []
    for item in msg.get(13, []):
        task = fields(item)
        if one(task, 1, b'').decode() != schedule['id'] or one(task, 9) != 1:
            raise ValueError('Unexpected task parent or version')
        actual.append((one(task, 7, b'').decode(), json.loads(one(task, 2, b''))))
    if actual != schedule['tasks']:
        raise ValueError('Device task settings differ')


def sync(link, schedule):
    reply = link.request(16100, pack((1, encode(schedule))))
    if one(reply, 3) or reply.get(2):
        return 'refused'
    if summary(one(reply, 1, b''))['id'] != schedule['id']:
        raise ValueError('Unconfirmed schedule')
    verify(link, schedule)
    return 'verified'
