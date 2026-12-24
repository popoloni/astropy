"""One exposure budget, used by all strategies and both user interfaces.

Logged integration is accepted light-frame time at the same pointing. For
mosaics the ledger assumes equal time per tile. The score is a relative
planning preference, not a measured SNR or a weather prediction.
"""
from contextvars import ContextVar
from datetime import timedelta
import math

from astronomy import calculate_altaz, calculate_required_exposure
from astronomy.time_utils import as_utc, utc_to_local
from astronomy.visibility import (estimated_seconds_per_panel, panel_plan, mosaic_restriction,
                                  _round_up_count)
from astronomy.exposure import IntegrationCurve, estimate
from config import settings


DEFAULT_WEIGHTS = (30, 25, 15, 15, 10, 5)


def imaging_options():
    return getattr(settings, 'IMAGING', None) or {}


def has_signal(obj):
    surfaces = imaging_options().get('surfaces', {})
    return (obj.magnitude is not None or obj.name in surfaces
            or any(member.name in surfaces for member in getattr(obj, 'objects', ())))


def _integration(obj):
    """Reuse a single sampled sky per target for this selection only."""
    opts = imaging_options()
    if 'exposure' not in opts or not has_signal(obj):
        return None
    cache = opts.setdefault('_models', {})
    frame = settings.SINGLE_EXPOSURE
    logged = max(0, opts.get('progress', {}).get(obj.name, 0))
    key = (obj, obj.fov, obj.magnitude, frame, logged, tuple(getattr(obj,'visibility_periods', ())),
           opts['surfaces'].get(obj.name))
    if key not in cache:
        grid = panel_plan(obj.fov)
        model, rates = estimate(obj, opts, frame)
        raw, panels = model['raw'], grid['panels']
        count = max(1, _round_up_count(raw/frame))
        model.update(perPanel=count*frame, framesPerPanel=count)
        cycle = round(frame*panels, 6)
        left = max(0, _round_up_count((raw*panels-logged)/cycle))
        budget = (round(count*cycle,6), logged, round(left*cycle,6), cycle)
        curve = IntegrationCurve(rates, panels, raw, logged) if rates[0][0] else None
        cache[key] = model, curve, budget
    return cache[key]


def exposure_budget(obj):
    """Clear-window average goal, accepted seconds, remaining, one panel cycle."""
    opts = imaging_options()
    frame = settings.SINGLE_EXPOSURE
    if not has_signal(obj):
        return 0, 0, 0, frame
    result = _integration(obj)
    if result:
        return result[2]
    # Original centre-only comparisons and synthetic cameras without a model.
    _, frames, panels = calculate_required_exposure(obj.magnitude, settings.BORTLE_INDEX, obj.fov)
    goal = round(frames * frame, 6)
    logged = max(0, opts.get('progress', {}).get(obj.name, 0))
    cycle = round(frame * panels, 6)
    raw = estimated_seconds_per_panel(obj.magnitude, settings.BORTLE_INDEX) * panels
    cycles_left = max(0, math.ceil((raw - logged) / cycle - 1e-10))
    return goal, logged, round(cycles_left * cycle, 6), cycle


def _curve(obj):
    data = _integration(obj)
    return data[1] if data else None


def slot_progress(obj, start, end):
    """Fraction of the outstanding SNR² goal provided by this block."""
    curve = _curve(obj)
    if curve:
        value = curve.fraction(start, end)
        return 1. if value >= 1 - 1e-11 else value
    need = getattr(obj, 'imaging', {}).get('remaining', 0)
    return _unit((as_utc(end)-as_utc(start)).total_seconds()/need) if need else 1.


def complete_duration(obj, start, end, need, cycle):
    """Actual elapsed time from a given start or None when it cannot fit."""
    curve = _curve(obj)
    if not curve:
        return need if need and end-start >= need else None
    step = timedelta(seconds=cycle)
    count = curve.cycles(start, end, step)
    return count*step if count else None


def _priority(obj):
    levels = imaging_options().get('priorities', {})
    members = [levels[o.name] for o in getattr(obj, 'objects', ()) if o.name in levels]
    return levels.get(obj.name, max(members, default=3))


def _unit(value):
    return min(1.0, max(0.0, value))


# Optional device constraints are scoped to one calculation. Concurrent
# requests, desktop callers and other instruments keep the generic planner.
planning_profile = ContextVar('planning_profile', default=None)


def best_slot(obj, periods, remaining, cycle, partial=False):
    """Highest-scoring unsplit block among feasible candidate integrations.

    For each available interval consider earliest, middle, latest and Moon
    boundary placements. Compare complete panel cycles only. Splitting a
    mosaic cycle would silently give some tiles more integration than others.
    """
    profile = planning_profile.get()
    if profile is not None:
        return profile.mini_best_slot(obj, periods, remaining, cycle, partial)
    if not remaining:
        return None
    opts = imaging_options()
    weights = opts.get('weights', DEFAULT_WEIGHTS)
    total = sum(weights)
    if len(weights) != 6 or min(weights) < 0 or not math.isfinite(total) or total <= 0:
        raise ValueError('Choose six nonnegative weights with a positive total.')
    curve = _curve(obj)
    step = timedelta(seconds=cycle)
    need = None if curve else timedelta(seconds=remaining)
    moon = [(as_utc(a), as_utc(b)) for a, b in getattr(obj, 'moon_influence_periods', ())]
    crop = bool(mosaic_restriction(obj.fov))
    # Prefer fields that fit a single pointing to equal opportunities that
    # require stitching. A crop is always identified separately in the UI.
    framing = (0.25 if crop else 0.5 if not obj.fov else
               1.0 / math.sqrt(max(1, cycle / settings.SINGLE_EXPOSURE)))
    priority = (_priority(obj) - 1) / 4
    best = None
    for a, b in periods:
        length = b - a
        capacity = length // step
        if not capacity:
            continue
        if curve:
            n = curve.cycles(a,b,step,backwards=True)
            last = b - n*step if n else a
        else:
            last = b - min(capacity*step, need)
        starts = {a, last, a + (last - a) / 2}
        for lo, hi in moon:
            if a.tzinfo is None:  # Older wrappers pass naive UTC windows.
                lo, hi = lo.replace(tzinfo=None), hi.replace(tzinfo=None)
            if a <= hi <= last:
                starts.add(hi)
            if curve:
                n = curve.cycles(a,lo,step,backwards=True) if a < lo <= b else None
                if n:
                    starts.add(lo - n*step)
            elif a <= lo - need <= last:
                starts.add(lo - need)
        for start in sorted(starts):
            duration = complete_duration(obj, start, b, need, cycle)
            if duration is None:
                if not partial:
                    continue
                duration = ((b - start) // step) * step
                if duration < timedelta(minutes=5):
                    continue
            end = start + duration
            # UTC operations avoid gaps and folds when clocks change.
            lo, hi = as_utc(start), as_utc(end)
            interference = sum(max(0, (min(hi, y) - max(lo, x)).total_seconds())
                               for x, y in moon)
            heights = [calculate_altaz(obj, lo + duration * offset)[0]
                       for offset in (0, 0.5, 1)]
            components = (
                _unit(length.total_seconds() / (4 * 3600)),
                _unit(curve.fraction(start,end) if curve else duration / need),
                _unit(sum(heights) / 270),
                _unit(1 - interference / duration.total_seconds()),
                framing,
                priority,
            )
            score = 100 * sum(w * v for w, v in zip(weights, components)) / total
            if best is None or score > best[0]:
                best = (score, start, end)
    return best


def describe_imaging(obj, night_start, multi_night):
    """Attach the same recommendation and progress used by the scheduler."""
    opts = imaging_options()
    goal, logged, remaining, cycle = exposure_budget(obj)
    earliest = as_utc(night_start) + timedelta(seconds=opts.get('overhead', 0))
    periods = [(max(earliest, as_utc(a)), as_utc(b)) for a, b in obj.visibility_periods
               if as_utc(b) > earliest]
    longest = max(((b - a).total_seconds() for a, b in periods), default=0)
    allow_partial = bool(opts) and multi_night and opts.get('multi_night', True)
    slot = best_slot(obj, periods, remaining, cycle, allow_partial)
    grid = panel_plan(obj.fov)
    crop = grid['crop']
    reason = ''
    if not has_signal(obj):
        reason = 'Magnitude unknown'
    elif not remaining:
        reason = 'Integration complete'
    elif not slot:
        reason = 'No uninterrupted block for the required frames'
    best = None
    if slot:
        instants = slot[1:]
        best = [round((as_utc(t) - as_utc(night_start)).total_seconds() / 60, 7) for t in instants]
        best.extend(utc_to_local(t).strftime('%H:%M:%S %Z') for t in instants)
    obj.imaging = dict(best=best, score=round(slot[0], 2) if slot else 0.0,
                       longest=round(longest, 3), goal=goal, logged=logged,
                       remaining=remaining, priority=_priority(obj), reason=reason,
                       crop=('Native crop · ' + crop) if crop else '',
                       field=tuple(grid['field']), grid=grid)
    result = _integration(obj)
    if result:
        model = result[0]
        obj.imaging['exposure'] = model
        panels = obj.imaging['grid']['panels']
        obj.required_exposure = goal / 3600, model['framesPerPanel']*panels, panels
        if slot:
            obj.imaging['bestProgress'] = slot_progress(obj, *slot[1:])
    if opts:
        complete = not remaining or (slot is not None and slot_progress(obj, *slot[1:]) == 1.)
        if not complete and allow_partial:
            # A better-scored partial slot need not rule out a complete one.
            complete = best_slot(obj, periods, remaining, cycle, False) is not None
        obj.sufficient_time = complete and has_signal(obj)
        obj.is_multi_night_candidate = bool(multi_night and not complete)
    profile = planning_profile.get()
    if profile is not None:
        profile.describe(obj)
