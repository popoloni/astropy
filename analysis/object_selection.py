"""
Object selection and scoring functions for astronomical observation planning.
"""

from datetime import timedelta
from models import SchedulingStrategy
from .imaging import has_signal, best_slot, exposure_budget, imaging_options
from astronomy import calculate_altaz


def calculate_object_score(obj, periods, strategy=SchedulingStrategy.LONGEST_DURATION):
    """Heuristic scheduling priorities, using the same frames as the schedule."""
    from astronomy import calculate_visibility_duration

    duration = calculate_visibility_duration(periods)
    group = getattr(obj, 'is_mosaic_group', False)
    if strategy == SchedulingStrategy.LONGEST_DURATION:
        return duration

    if strategy == SchedulingStrategy.MOSAIC_GROUPS:
        return obj.object_count * duration * 10 if group else duration * 0.1

    if not has_signal(obj) or not periods:
        return 0.0

    if strategy == SchedulingStrategy.BEST_IMAGING_WINDOW:
        from astronomy.time_utils import as_utc
        _, _, remaining, cycle = exposure_budget(obj)
        utc = [(as_utc(a), as_utc(b)) for a, b in periods]
        opts = imaging_options()
        slot = best_slot(obj, utc, remaining, cycle, bool(opts) and opts.get('multi_night', True))
        return slot[0] if slot else 0.0

    if strategy == SchedulingStrategy.OPTIMAL_SNR:
        result = getattr(obj, 'imaging', {}).get('exposure')
        if result:
            # Expected SNR² per second of camera time, including tiling.
            return 1 / (result['raw'] * obj.imaging['grid']['panels'])
        # Legacy ranking without detector information.
        alt_score = max(30, max(calculate_max_altitude(obj, a, b) for a, b in periods)) / 90
        mag_score = (20 - obj.magnitude) / 20
        return alt_score * mag_score

    _, _, seconds, cycle = exposure_budget(obj)
    if not seconds:
        return 0.0
    from config import settings
    exposure_time = seconds / 3600
    panels = max(1, round(cycle / settings.SINGLE_EXPOSURE))

    if strategy == SchedulingStrategy.MAX_OBJECTS:
        if group:
            return obj.object_count * duration
        return 1.0 / max(abs(duration - exposure_time), 1e-9)

    if strategy == SchedulingStrategy.MINIMAL_MOSAIC:
        return 1.0 / panels

    if strategy == SchedulingStrategy.DIFFICULTY_BALANCED:
        # Very bright objects can have negative magnitude. Keep at least
        # the panel cost to avoid zero or negative difficulty.
        difficulty = max(0, obj.magnitude if obj.magnitude is not None else 10) / 20 + panels / 10
        feasibility = duration / exposure_time
        return feasibility / difficulty

    return duration


def calculate_max_altitude(obj, start_time, end_time):
    """Calculate maximum altitude during visibility period"""
    from config.settings import TRAJECTORY_INTERVAL_MINUTES
    from astronomy.time_utils import as_utc

    step = timedelta(minutes=max(1, TRAJECTORY_INTERVAL_MINUTES))
    current_time, end = as_utc(start_time), as_utc(end_time)
    max_alt = -90
    while current_time < end:
        alt, _ = calculate_altaz(obj, current_time)
        max_alt = max(max_alt, alt)
        current_time += step
    return max(max_alt, calculate_altaz(obj, end)[0])


def find_best_objects(visibility_periods, max_overlapping=None):
    """Select objects with longest visibility periods and minimal overlap"""
    from config.settings import MAX_OBJECTS_OPTIMAL
    
    if max_overlapping is None:
        max_overlapping = MAX_OBJECTS_OPTIMAL
    
    sorted_periods = []
    for obj_name, period in visibility_periods.items():
        duration = period['duration']
        sorted_periods.append((obj_name, period['start'], period['end'], duration))
    
    sorted_periods.sort(key=lambda x: x[3], reverse=True)
    
    selected_objects = []
    for obj_data in sorted_periods:
        overlap = False
        for selected in selected_objects:
            if not (obj_data[2] <= selected[1] or obj_data[1] >= selected[2]):
                overlap = True
                break
        if not overlap and len(selected_objects) < max_overlapping:
            selected_objects.append(obj_data)
    
    return selected_objects 