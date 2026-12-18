"""Plan nearby targets that share actual observing windows."""

import math
from itertools import combinations

from astronomy import calculate_visibility_duration, find_visibility_window
from astronomy.time_utils import as_utc
from config import settings
from models import MosaicGroup
from models.mosaic_groups import mosaic_bounds


def minimum_mosaic_hours():
    """Apply the selected threshold to shared fields and individual targets."""
    if getattr(settings, 'IMAGING', None):
        return settings.VISIBILITY_LIST_THRESHOLD_HOURS
    return max(0.8, settings.MIN_VISIBILITY_HOURS * 0.5)


def calculate_angular_separation(obj1, obj2):
    """Great-circle separation in degrees, given RA and declination in radians."""
    cos_d = (math.sin(obj1.dec) * math.sin(obj2.dec)
             + math.cos(obj1.dec) * math.cos(obj2.dec) * math.cos(obj2.ra - obj1.ra))
    return math.degrees(math.acos(min(1.0, max(-1.0, cos_d))))


def can_objects_fit_in_mosaic(objects, fov_width=None, fov_height=None):
    """Check target footprints against the configured field with a 2% margin."""
    if len(objects) < 2:
        return True
    if fov_width is None:
        fov_width = settings.MOSAIC_FOV_WIDTH
    if fov_height is None:
        fov_height = settings.MOSAIC_FOV_HEIGHT
    _, _, width, height = mosaic_bounds(objects)
    return width <= fov_width * .98 and height <= fov_height * .98


def analyze_mosaic_compatibility(objects, fov_width=None, fov_height=None):
    """Return pairs of targets that fit the requested field spatially."""
    if isinstance(objects, MosaicGroup):
        objects = objects.objects
    return [list(pair) for pair in combinations(objects, 2)
            if can_objects_fit_in_mosaic(pair, fov_width, fov_height)]


def _intersection(left, right):
    """Intersect disjoint intervals without filling gaps or changing local labels."""
    result = []
    for a, b in left:
        for c, d in right:
            start = max(a, c, key=as_utc)
            end = min(b, d, key=as_utc)
            if as_utc(start) < as_utc(end):
                result.append((start, end))
    return result


def objects_visible_simultaneously(objects_list, start_time, end_time, use_margins=True):
    """Return only periods when every group member is visible."""
    if not objects_list:
        return None
    periods = [(start_time, end_time)]
    for obj in objects_list:
        windows = find_visibility_window(obj, start_time, end_time, use_margins=use_margins)
        periods = _intersection(periods, windows)
        if not periods:
            return None
    return periods


def analyze_object_groups(objects, start_time, end_time, use_margins=True):
    """Build disjoint groups of up to four targets, closest pairs first."""
    minimum = minimum_mosaic_hours()
    # The same target can be passed by both the visible and short-exposure lists.
    targets = {obj.name: obj for obj in objects}
    windows = {}

    def visible(obj):
        if obj.name not in windows:
            windows[obj.name] = find_visibility_window(
                obj, start_time, end_time, use_margins=use_margins)
        return windows[obj.name]

    pairs = []
    for first, second in combinations(targets.values(), 2):
        if not can_objects_fit_in_mosaic((first, second)):
            continue
        overlap = _intersection(visible(first), visible(second))
        if overlap and calculate_visibility_duration(overlap) >= minimum:
            pairs.append((calculate_angular_separation(first, second), first, second, overlap))

    groups = []
    used = set()
    for _, first, second, overlap in sorted(pairs, key=lambda pair: pair[0]):
        if first.name in used or second.name in used:
            continue
        members = [first, second]
        used.update((first.name, second.name))
        for candidate in targets.values():
            if candidate.name in used or not can_objects_fit_in_mosaic(members + [candidate]):
                continue
            common = _intersection(overlap, visible(candidate))
            if common and calculate_visibility_duration(common) >= minimum:
                members.append(candidate)
                used.add(candidate.name)
                overlap = common
                if len(members) == 4:
                    break
        groups.append((members, overlap))
    return groups


def create_mosaic_groups(objects, start_time, end_time, use_margins=True):
    """Build mosaic targets using the same scope and margins as the night plan."""
    if not settings.MOSAIC_ANALYSIS_AVAILABLE or not settings.MOSAIC_ENABLED:
        return []
    imaging = getattr(settings, 'IMAGING', None) or {}
    scope = imaging.get('instrument', {})
    if not scope.get('has_mosaic_mode', True) or (
            scope.get('mosaic_requires_eq') and imaging.get('mount') != 'eq'):
        return []

    # Preserve a partial integration at its actual centre. A new group with a
    # different pointing cannot complete or claim an individual exposure.
    progress = imaging.get('progress', {})
    objects = [obj for obj in objects if not progress.get(obj.name, 0)]
    if imaging:
        # A missing size or a list of fields without offsets cannot prove
        # joint coverage. Keep those targets as independent opportunities.
        from astronomy.visibility import panel_plan
        objects = [obj for obj in objects
                   if panel_plan(getattr(obj, 'fov', None))['target'] is not None]
    groups = analyze_object_groups(objects, start_time, end_time, use_margins=use_margins)
    balcony = getattr(settings, 'BALCONY', None)
    from astronomy.visibility import imaging_field
    result = []
    for i, (members, periods) in enumerate(groups, 1):
        group = MosaicGroup(members, periods, f"Group_{i}")
        group.field_size = imaging_field(group.fov)
        group.exit_reasons = []
        if balcony is not None:
            from astronomy.visibility import clip_balcony_periods, exit_reason
            # The common member windows alone cannot prove that the corners
            # of the camera sweep clear the ceiling at the group centre.
            periods = clip_balcony_periods(group, periods, group.field_size)
            if not periods or calculate_visibility_duration(periods) < minimum_mosaic_hours():
                continue
            group.overlap_periods = group.visibility_periods = periods
            group.visibility_hours = calculate_visibility_duration(periods)
            group.exit_reasons = [
                exit_reason(group, b, balcony, group.field_size, 'Member visibility or dawn')
                for _, b in periods]
        result.append(group)
    return result
