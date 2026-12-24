"""Local-only night archive and single-use device confirmations."""
from datetime import datetime, timezone
from http.client import HTTPConnection
from contextlib import closing
import json
import math
import os
import re
import secrets
import tempfile
import threading
import uuid

from mobile_app import mini_sync, vaonis, orion

from analysis import plan_export as export
from config import session
from astronomy.time_utils import timezone_for

MAX_BYTES = 512000


def save(path, data, *, backup=False):
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=None if backup else 2).encode()
    if len(raw) > (orion.MAX_BYTES * 2 if backup else MAX_BYTES):
        raise ValueError('Backup troppo grande: nessuna modifica al profilo.' if backup else 'Night file too large')
    path.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = out.name
        try:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def validate(plan):
    if (not isinstance(plan, dict) or plan.get('schema') != export.SCHEMA
            or plan.get('scope') not in (export.MINI, export.PASSENGER)
            or not isinstance(plan.get('blocks'), list) or not plan['blocks']):
        raise ValueError('Not an AstroScope night')
    json.dumps(plan, allow_nan=False)
    for k in ('site','position','balcony','timezone','strategy','mount','evening','filter'):
        if not isinstance(plan[k], str) or not plan[k]:
            raise ValueError('Invalid night header')
    def number(x):
        return type(x) in (float, int) and math.isfinite(x)
    if not number(plan['frame']) or not 0 < plan['frame'] <= 180 or not number(plan['overhead']):
        raise ValueError('Invalid camera settings')
    if plan['timezone'].startswith(('/', '.')) or '..' in plan['timezone']:
        raise ValueError('Invalid time zone')
    if plan['gain'] is not None and type(plan['gain']) != int:
        raise ValueError('Invalid gain')
    prev, end = plan['nightUTC']
    if not number(prev) or not number(end) or prev >= end:
        raise ValueError('Invalid night window')
    zone = timezone_for(plan['timezone'])
    ids = set()
    for b in plan['blocks']:
        if (type(b['id']) != int or b['id'] in ids or not isinstance(b['name'], str)
                or not all(number(b[k]) for k in ('startUTC','endUTC','raDeg','decDeg','sunMaxEndpointDeg'))
                or not 0 <= b['raDeg'] < 360 or not -90 <= b['decDeg'] <= 90
                or not prev <= b['startUTC'] < b['endUTC'] <= end):
            raise ValueError('Invalid or overlapping block')
        if (not isinstance(b['fieldDeg'], list) or len(b['fieldDeg']) != 2
                or not all(number(x) and x > 0 for x in b['fieldDeg'])
                or not isinstance(b['members'], list) or not all(isinstance(s, str) for s in b['members'])):
            raise ValueError('Invalid framing')
        # Never trust a second, possibly edited representation of the same instant.
        b_local = [datetime.fromtimestamp(b[k], zone).isoformat(timespec='seconds')
                   for k in ('startUTC', 'endUTC')]
        if b_local != b['local']:
            raise ValueError('Local and UTC times disagree')
        prev = b['endUTC']
        ids.add(b['id'])


def passenger(host, plan=None, refs=None):
    from mobile_app.dwarf_wire import local_address
    with closing(HTTPConnection(local_address(host), 8082, timeout=4)) as http:
        http.request('GET', '/v1/app/status')
        with http.getresponse() as res:
            if res.status != 200:
                raise ValueError('Status unavailable. Use Singularity.')
            raw = res.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Status too large')
    try:
        return vaonis.summarize(vaonis.status(json.loads(raw)), plan, refs)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('Risposta Vaonis non leggibile.') from None


class Transfers(mini_sync.MiniTransfers):
    def __init__(self):
        self.lock = threading.Lock()
        self.pending = None
        self.client = str(uuid.uuid4())
        self.orion = orion.OrionBridge()

    def handle(self, body, jobs, decode):
        action = body['action']
        if action in ('orion-login', 'orion-disconnect', 'orion-verify', 'orion-audit', 'orion-repair',
                      'orion-backup', 'orion-prepare-removal', 'orion-remove'):
            return self.orion.handle(body)
        if action == 'passenger-status':
            return passenger(body['host'])
        # Recovery is read-only and available without the original job.
        if body.get('action') in ('recover','queue'):
            mini_sync.need(self.lock.acquire(blocking=False), 'Operazione in corso.')
            try:
                snapshot = None
                if body['action'] == 'queue':
                    with jobs.lock:
                        job = jobs.jobs.get(body.get('job'))
                        if job and job[1].is_set():
                            snapshots = getattr(job[2][0], 'snapshots', None)
                            if snapshots:
                                snapshot = snapshots.get(body.get('strategy'))
                return self.mini(body['action'], body, snapshot, None, decode)
            finally:
                self.lock.release()
        folder = session.STORE.parent / 'Exports'
        if folder.is_symlink():
            raise ValueError('Use a regular Exports folder')
        if action == 'files':
            return dict(files=sorted(p.name for p in folder.glob('*.json') if not p.is_symlink())[::-1])
        if action == 'open':
            name = body['file']
            if not re.fullmatch(r'[A-Za-z0-9._-]+\.json', name):
                raise ValueError('Invalid filename')
            path = folder / name
            if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                raise ValueError('Invalid file')
            plan = decode(path.read_bytes())
            validate(plan)
            # A disk file never supplies wire data. Only restore matching row IDs
            # from the current, independently computed, server-side snapshot.
            with jobs.lock:
                job = jobs.jobs.get(body.get('job'))
                live = getattr(job[2][0], 'snapshots', None) if job and job[1].is_set() else None
            match = live and live.get(body.get('strategy'))
            ids = [row['id'] for row in plan['blocks']]
            if match and match['revision'] == session.read_store()['revision']:
                current = dict(match, blocks=[b for b in match['blocks'] if b['id'] in ids])
                archived = {k:v for k,v in plan.items() if k not in ('id', 'generatedUTC')}
                if json.dumps(archived, sort_keys=True) == json.dumps(current, sort_keys=True):
                    return dict(text=mini_sync.sheet(current), restore=ids,
                                message='Matches Tonight. Selection restored. Review before transfer.')
            return dict(text=mini_sync.sheet(plan), message='Saved draft · read only. Recalculate the same night and strategy to restore.')
        with jobs.lock:
            job = jobs.jobs.get(body['job'])
            if not job or not job[1].is_set():
                raise ValueError('Recalculate this night first')
            result = job[2][0]
        if not getattr(result, 'snapshots', None):
            raise ValueError('No transferable night')
        original = result.snapshots[body['strategy']]
        selected = body.get('selected')
        if selected is not None and (not isinstance(selected, list) or not selected
                or any(type(i) != int or not 1 <= i <= len(original['blocks']) for i in selected)
                or len(set(selected)) != len(selected)):
            raise ValueError('Choose at least one valid block.')
        plan = dict(original, blocks=[b for b in original['blocks']
                                      if selected is None or b['id'] in selected])
        validate(plan)
        if session.read_store()['revision'] != plan['revision']:
            raise ValueError('Setup changed. Recalculate this night.')
        refs = getattr(result, 'vaonis_refs', {}).get(body['strategy'], {})
        if action in ('orion-review', 'orion-create', 'orion-selection'):
            kinds = getattr(result, 'member_kinds', {}).get(body['strategy'], {})
            plan = dict(plan, blocks=[dict(b, memberKinds=kinds.get(b['id'], []))
                                      for b in plan['blocks']])
            return self.orion.handle(body, plan, refs, result.site,
                                     lambda: session.read_store()['revision'])
        if action == 'preview':
            rows = export.review(plan)
            text = mini_sync.sheet(plan)
            if plan['scope'] == export.PASSENGER:
                text += '\n\n' + vaonis.preview(plan, refs)
            return dict(text=text, warnings=sum(bool(b['issues']) for b in rows),
                        count=len(rows), eligible=not any(b['issues'] for b in rows))
        if action == 'save':
            key = secrets.token_hex(8)
            name = f"{plan['evening']}_{plan['scope']}_{key}.json"
            save(folder/name, dict(plan, id=key, generatedUTC=datetime.now(timezone.utc).isoformat()))
            return dict(message='Saved in Exports/' + name)
        if action == 'inspect' and plan['scope'] == export.PASSENGER:
            return passenger(body['host'], plan, refs)
        if plan['scope'] != export.MINI or action not in ('inspect','sync'):
            raise ValueError('Unsupported action')
        if not self.lock.acquire(blocking=False):
            raise ValueError('Transfer already in progress')
        try:
            return self.mini(action, body, plan, result.site, decode)
        finally:
            self.lock.release()
