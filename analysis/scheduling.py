"""
Observation scheduling and object combination functions.
"""

from datetime import timedelta
from astronomy.time_utils import as_utc
from models import SchedulingStrategy
from astronomy import find_visibility_window, calculate_visibility_duration
from .imaging import best_slot, complete_duration, has_signal, exposure_budget, imaging_options


def _free_intervals(periods, scheduled, overhead):
    """Subtract booked slots plus one changeover allowance on either side."""
    for start, end in periods:
        for a, b, _ in scheduled:
            if b + overhead <= start:
                continue
            if a - overhead >= end:
                break
            if a - overhead > start:
                yield start, a - overhead
            start = max(start, b + overhead)
            if start >= end:
                break
        if start < end:
            yield start, end


def generate_observation_schedule(objects, start_time, end_time,
                                  strategy=SchedulingStrategy.LONGEST_DURATION,
                                  min_duration=None, max_overlap=None, use_margins=True,
                                  multi_night=True):
    """Schedule disjoint exposures in UTC, including setup and transfer time.

    max_overlap remains accepted for compatibility. A single telescope
    cannot expose two distinct targets simultaneously. The six original
    strategies require the complete remaining integration. Best imaging
    window also accepts useful partial integrations in multi-night mode.
    """
    from config import settings
    from .object_selection import calculate_object_score
    from .imaging import planning_profile

    profile = planning_profile.get()
    if profile is not None:
        return profile.mini_schedule(objects, start_time, end_time, strategy, min_duration,
                                     max_overlap, use_margins, multi_night)
    opts = imaging_options()
    if strategy is None:
        strategy = settings.SCHEDULING_STRATEGY
    if min_duration is None:
        min_duration = (settings.VISIBILITY_LIST_THRESHOLD_HOURS if opts
                        else settings.MIN_VISIBILITY_HOURS)
    overhead = timedelta(seconds=opts.get('overhead', 0))
    partial = bool(opts) and multi_night and opts.get('multi_night', True)
    optimize = strategy == SchedulingStrategy.BEST_IMAGING_WINDOW

    def instant(t):
        return as_utc(t) if t.tzinfo else t

    def local(t):
        return t.astimezone(start_time.tzinfo) if start_time.tzinfo else t

    ready, finish = instant(start_time) + overhead, instant(end_time)
    object_data = []
    for obj in objects:
        if not has_signal(obj):
            continue
        periods = [(instant(a), instant(b)) for a, b in
                   find_visibility_window(obj, start_time, end_time, use_margins=use_margins)]
        if not periods or calculate_visibility_duration(periods) < min_duration:
            continue
        periods = [(max(a, ready), min(b, finish)) for a, b in periods
                   if max(a, ready) < min(b, finish)]
        _, _, remaining, cycle = exposure_budget(obj)
        if not remaining or not periods:
            continue
        if optimize:
            slot = best_slot(obj, periods, remaining, cycle, partial)
            if slot:
                object_data.append((obj, periods, slot[0], remaining, cycle))
            continue
        # A very faint object can require more than timedelta.max. Only a
        # model that resamples the actual block can finish before this value.
        exposure = (timedelta(seconds=remaining) if remaining <= (finish-ready).total_seconds()
                    else None)
        if any(complete_duration(obj,a,b,exposure,cycle) for a,b in periods):
            score = calculate_object_score(obj, periods, strategy)
            object_data.append((obj, periods, score, exposure, cycle))

    # The window strategy compares actual Moon overlaps per candidate slot.
    # Preserve the other strategies' preference for unaffected alternatives.
    if not optimize:
        clear = [row for row in object_data if not getattr(row[0], 'near_moon', False)]
        object_data = clear or object_data

    scheduled = []
    if strategy == SchedulingStrategy.MAX_OBJECTS:
        # Earliest finish first, with transition time after the last choice.
        cursor = ready
        while object_data:
            options = []
            for index, (obj, periods, score, exposure, cycle) in enumerate(object_data):
                for a, b in periods:
                    start = max(cursor, a)
                    actual = complete_duration(obj,start,b,exposure,cycle) if start < b else None
                    if actual:
                        options.append((start + actual, -score, index, start))
                        break
            if not options:
                break
            end, _, index, start = min(options)
            scheduled.append((start, end, object_data.pop(index)[0]))
            cursor = end + overhead
    else:
        # Rank once for predictable speed on a phone. After every booking
        # rescore each target's remaining windows without crossing any gap.
        for obj, periods, _, need, cycle in sorted(object_data, key=lambda x: -x[2]):
            free = _free_intervals(periods, scheduled, overhead)
            if optimize:
                slot = best_slot(obj, free, need, cycle, partial)
                if slot is None:
                    continue
                _, start, end = slot
            else:
                for start, limit in free:
                    actual = complete_duration(obj,start,limit,need,cycle)
                    if actual:
                        end = start + actual
                        break
                else:
                    continue
            scheduled.append((start, end, obj))
            scheduled.sort(key=lambda slot: slot[0])

    return [(local(a), local(b), obj) for a, b, obj in scheduled]


def combine_objects_and_groups(individual_objects, mosaic_groups, strategy=SchedulingStrategy.LONGEST_DURATION, no_duplicates=False):
    """Combine individual objects and mosaic groups based on strategy"""
    # Find objects that are in mosaic groups
    grouped_object_names = set()
    for group in mosaic_groups:
        for obj in group.objects:
            grouped_object_names.add(obj.name)
    
    if strategy == SchedulingStrategy.MOSAIC_GROUPS or no_duplicates:
        # Prioritize mosaic groups, add individual objects only if they don't conflict
        combined = list(mosaic_groups)
        
        # Add ungrouped individual objects only
        filtered_objects = []
        for obj in individual_objects:
            if obj.name not in grouped_object_names:
                filtered_objects.append(obj)
        
        combined.extend(filtered_objects)
        
        return combined
    else:
        # For other strategies without no_duplicates, include all objects and groups
        return individual_objects + mosaic_groups 