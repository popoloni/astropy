"""Plan My Night references for single-frame deep-sky fields outside the catalogue."""
from uuid import UUID, uuid4

from analysis.orion_plan import manual_kind, same_center


def _template(block, plan, uid):
    kind = manual_kind(block)
    if not kind or block['panels'] != 1 or block['crop'] or block.get('rotationDeg'):
        raise ValueError(f"#{block['id']} · {block['name']}: campo non adatto a un target manuale.")
    frame = plan['frame']
    gain = plan['gain'] if plan['gain'] is not None else (15 if plan['filter'] == 'dual' else 20)
    if not (1 <= frame <= 15 and int(frame) == frame and 1 <= gain <= 27):
        raise ValueError('Per i target manuali servono una posa intera 1–15 s e gain 1–27 dB.')
    title = block['name'].removeprefix('Mosaic: ').replace(', ', ' + ')
    return dict(id=str(uuid4()), profile=uid, name='AS '+title, object_type=kind,
                ra=round(block['raDeg'],7) % 360, de=round(block['decDeg'],7),
                rotation=0.0, pointing_algorithm='DEEP_SKY', bright_zone_offset='AUTO',
                exposure=int(frame)*1000000, gain=int(gain)*10)


def same_target(wanted, actual):
    """IDs and names are checked separately; never change an existing user target."""
    return (all(actual.get(k) == wanted[k] for k in ('profile','object_type','rotation',
                                                     'pointing_algorithm','bright_zone_offset','gain','exposure'))
            and same_center(actual, wanted['ra'], wanted['de']))


def resolve_manuals(plan, refs, uid, existing):
    """Return original block ID -> record, plus the distinct records needing creation."""
    targets, new = {}, {}
    for block in plan['blocks']:
        if refs.get(block['id']) is not None:
            continue
        wanted = _template(block, plan, uid)
        pool = existing + list(new.values())
        matches = [item for item in pool if same_target(wanted, item)]
        by_name = [item for item in matches if item.get('name') == wanted['name']]
        if by_name:
            matches = by_name
        if len(matches) > 1:
            raise ValueError(f"#{block['id']} · {block['name']}: più target manuali corrispondenti.")
        if matches:
            record = matches[0]
            try:
                UUID(str(record.get('id')))
            except ValueError:
                raise ValueError('Target manuale senza identificativo valido.') from None
            if not isinstance(record.get('name'), str) or not record['name'].strip():
                raise ValueError('Target manuale senza nome.')
        else:
            if any(item.get('name') == wanted['name'] for item in pool):
                raise ValueError(f"{wanted['name']}: nome già presente con centro o parametri diversi. Nessuna modifica.")
            record = wanted
            new[record['id']] = record
        targets[block['id']] = record
    return targets, new
