"""
Object visibility and imaging calculations for astronomical observations.
"""

import math
import os
from datetime import timedelta
from .celestial import TWILIGHT_ALTITUDES, calculate_altaz, calculate_sun_position
from .time_utils import as_utc


def get_twilight_angle():
    """Get twilight angle from configuration"""
    from config.settings import TWILIGHT_TYPE
    
    return TWILIGHT_ALTITUDES[TWILIGHT_TYPE]


def is_visible(alt, az, use_margins=True):
    """Check if object is within visibility limits"""
    # Import here to avoid circular imports during refactoring
    from config.settings import MIN_ALT, MAX_ALT, MIN_AZ, MAX_AZ

    from config import settings
    balcony = getattr(settings, 'BALCONY', None)
    if balcony is not None:
        return balcony.classify(alt, az)[0] == 'clear'

    margin = 5 if use_margins else 0
    alt_ok = (MIN_ALT - margin) <= alt <= (MAX_ALT + margin)

    # Extend both ends on the circle, including near-north margins on a
    # non-wrapping window. A 0–360 window must still cover the whole sky.
    span = MAX_AZ - MIN_AZ
    if span < 0:
        span += 360
    return alt_ok and (az - MIN_AZ + margin) % 360 <= span + 2 * margin


def _instant(dt):
    return as_utc(dt) if dt.tzinfo else dt


def _visibility_key(obj, start, end, margins):
    from config import settings

    site = settings.OBSERVER
    return (
        _instant(start),
        _instant(end),
        margins,
        site.lat,
        site.lon,
        site.elevation,
        settings.TWILIGHT_TYPE,
        settings.MIN_ALT,
        settings.MAX_ALT,
        settings.MIN_AZ,
        settings.MAX_AZ,
        getattr(obj, 'ra', None),
        getattr(obj, 'dec', None),
        getattr(obj, 'name', ''),
        getattr(settings, 'BALCONY', None),
        settings.SCOPE_FOV_WIDTH,
        settings.SCOPE_FOV_HEIGHT,
        settings.MOSAIC_ENABLED,
        settings.MOSAIC_FOV_WIDTH,
        settings.MOSAIC_FOV_HEIGHT,
        getattr(obj, 'fov', None),
    )


def _scan_balcony(obj, a, b, balcony, fov, sunlight=None):
    """Refine irregular mask crossings inside a single half-open interval.

    Use absolute time throughout. Between minute samples near a notch or
    exclusion, look for a short interruption even if both endpoints pass.
    """
    start, end = _instant(a), _instant(b)
    if start >= end:
        return []

    def local(t):
        return t.astimezone(a.tzinfo) if a.tzinfo else t

    def test(t, aligned=False):
        if sunlight and sunlight(t, aligned):
            return False, False
        state, reason, edge = balcony.sample(*calculate_altaz(obj, t), fov)
        return state == 'clear', edge

    periods = []
    t = start
    clear, near = test(t, True)
    opened = t if clear else None
    last = end - timedelta(microseconds=1)
    while t < last:
        nxt = min(t + _MINUTE, last)
        state, edge = test(nxt, nxt < last)
        n = 8 if (edge or near) and (clear or state) else 1
        left = t
        for i in range(1, n + 1):
            right = nxt if i == n else t + (nxt - t) * i / n
            step = state if i == n else test(right)[0]
            if step != clear:
                lo, hi = left, right
                while hi - lo > _CROSSING_PRECISION:
                    mid = lo + (hi - lo) / 2
                    if test(mid)[0] == step:
                        hi = mid
                    else:
                        lo = mid
                if step:
                    opened = hi
                elif opened < lo:
                    # Only include time up to the last verified clear frame.
                    periods.append((local(opened), local(lo)))
                clear = step
            left = right
        t, near = nxt, edge
    if clear:
        periods.append((local(opened), local(end)))
    return periods


def clip_balcony_periods(obj, periods, fov):
    """Clip the common windows to the complete multi-panel camera envelope."""
    from config import settings

    balcony = getattr(settings, 'BALCONY', None)
    if balcony is None:
        return periods
    return [window for a, b in periods for window in _scan_balcony(obj, a, b, balcony, fov)]


def exit_reason(obj, end, balcony, fov, default='Dawn'):
    # Conservative endpoints precede the obstruction by at most 125 ms.
    instant = _instant(end) + _CROSSING_PRECISION
    return balcony.classify(*calculate_altaz(obj, instant), fov)[1] or default


def find_visibility_window(obj, start_time, end_time, use_margins=True, *, _dark_times=None):
    """Return disjoint half-open periods in the input zone, refining bracketed crossings.

    Work on a UTC time line. A local wall clock can skip or repeat an hour.
    For legacy naive inputs keep the original naive UTC convention.
    """
    start, end = _instant(start_time), _instant(end_time)
    if start >= end:
        return []

    def local(t):
        return t.astimezone(start_time.tzinfo) if start_time.tzinfo else t

    if getattr(obj, 'is_mosaic_group', False):
        # The centre may be visible even when one member is outside the field.
        clipped = []
        for a, b in obj.overlap_periods:
            lo, hi = max(start, _instant(a)), min(end, _instant(b))
            if lo < hi:
                clipped.append((local(lo), local(hi)))
        return clipped

    if getattr(obj, '_visibility_key', None) == _visibility_key(
        obj, start_time, end_time, use_margins
    ):
        return [(local(_instant(a)), local(_instant(b))) for a, b in obj.visibility_periods]

    twilight = get_twilight_angle()
    from config import settings
    balcony = getattr(settings, 'BALCONY', None)
    if balcony is not None:
        def daylight(t, aligned):
            if aligned and _dark_times is not None:
                return t not in _dark_times
            return calculate_sun_position(t)[0] >= twilight
        return _scan_balcony(obj, start_time, end_time, balcony,
                             imaging_field(getattr(obj,'fov',None)), daylight)

    def test(t, sampled=False):
        dark = (t in _dark_times if sampled and _dark_times is not None
                else calculate_sun_position(t)[0] < twilight)
        return dark and is_visible(*calculate_altaz(obj, t), use_margins=use_margins)

    periods = []
    opened = start if test(start, True) else None
    t = start
    # Include the partial minute immediately before dawn. The supplied
    # interval is half-open, so "end" itself is not a visibility sample.
    last = end - timedelta(microseconds=1)
    while t < last:
        nxt = min(t + _MINUTE, last)
        state = test(nxt, nxt < last)
        if state != (opened is not None):
            lo, hi = t, nxt
            while hi - lo > timedelta(milliseconds=125):
                mid = lo + (hi - lo) / 2
                if test(mid) == state:
                    hi = mid
                else:
                    lo = mid
            if state:
                opened = hi
            else:
                periods.append((local(opened), local(hi)))
                opened = None
        t = nxt
    if opened is not None:
        periods.append((local(opened), local(end)))
    return periods


_MINUTE = timedelta(minutes=1)
_CROSSING_PRECISION = timedelta(milliseconds=125)


def calculate_visibility_duration(visibility_periods):
    """Elapsed hours, independent of DST or the time zone implementation."""
    return sum((_instant(b) - _instant(a)).total_seconds()
               for a, b in visibility_periods) / 3600


def find_sunset_sunrise(date):
    """Approximate apparent sunset and sunrise including refraction and solar radius."""
    from .celestial import solar_night
    return solar_night(date, -0.833)


def find_best_objects(visibility_periods, max_overlapping=None):
    """Select objects with longest visibility periods and minimal overlap"""
    # Import here to avoid circular imports during refactoring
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


def _round_up_count(value):
    """Round up without adding a panel or frame for floating-point noise."""
    nearest = round(value)
    if math.isclose(value, nearest, rel_tol=2e-15, abs_tol=1e-12):
        return nearest
    return math.ceil(value)


def panel_plan(obj_fov):
    """Plan a centred, axis-aligned field. All dimensions are in degrees.

    required* describes the full target, even if the mount cannot acquire it.
    columns, rows, panels and field describe the actual exposure budget and
    conservative balcony clearance. Overlap is a minimum fraction per axis.
    """
    from config import settings
    from .coordinates import parse_fov_dimensions

    imaging = getattr(settings, 'IMAGING', None) or {}
    scope = imaging.get('instrument', {})
    native = [settings.SCOPE_FOV_WIDTH, settings.SCOPE_FOV_HEIGHT]
    limits = [settings.MOSAIC_FOV_WIDTH, settings.MOSAIC_FOV_HEIGHT]
    # DWARFLAB Astro Mosaic uses two views for a span above 1× and up to
    # 1.8× on either axis. Thus even the widest pair shares 20% of a field.
    dwarf = scope.get('scope_type') == 'dwarflab' and scope.get('has_mosaic_mode')
    overlap = .2 if dwarf else .1
    fields = parse_fov_dimensions(obj_fov)
    if not fields or len(fields) != obj_fov.count(',') + 1:
        # A missing dimension or a partially parsed list cannot establish fit.
        return dict(columns=1, rows=1, panels=1, field=native, target=None,
                    requiredColumns=None, requiredRows=None, requiredPanels=None,
                    overlap=overlap, crop='', known=False,
                    note='Size unknown. One native field assumed. Check framing.')

    def count(size, span):
        # The first tile covers a full field. Each additional tile only
        # contributes the part beyond the previous one.
        return 1 + _round_up_count(max(0, size - span) / (span * (1 - overlap)))

    grids = [(count(w, native[0]), count(h, native[1])) for w, h in fields]
    required = sum(c * r for c, r in grids)
    single = len(fields) == 1
    crop = ''
    if imaging and not single:
        crop = 'Multiple fields without pointing offsets'
    elif imaging and required > 1:
        if scope.get('mosaic_requires_eq') and imaging.get('mount') != 'eq':
            crop = 'Mosaic requires EQ'
        elif not settings.MOSAIC_ENABLED or not scope.get('has_mosaic_mode', False):
            crop = 'Mosaic mode unavailable'
        elif any(size > limit + 1e-12 for size, limit in zip(fields[0], limits)):
            crop = 'Larger than the configured mosaic'

    columns, rows = grids[0] if single else (None, None)
    if crop:
        columns, rows = 1, 1
    panels = 1 if crop else required
    field = native[:]
    note = ''
    if panels > 1:
        # Where the preset is narrower than the regular grid, panels overlap
        # more. Never reject a balcony window based on a sweep beyond the preset.
        for axis in (0, 1):
            steps = max(grid[axis] for grid in grids) - 1
            span = native[axis] * (1 + steps * (1 - overlap))
            field[axis] = min(span, limits[axis]) if imaging else span
        if scope.get('scope_type') == 'vaonis':
            note = 'CovalENS scans continuously. The grid estimates equivalent panel time.'
        elif scope.get('scope_type') == 'zwo':
            note = 'Star Framing uses automatic capture. The grid estimates equivalent panel time.'
    return dict(columns=columns, rows=rows, panels=panels, field=field,
                target=list(fields[0]) if single else None,
                requiredColumns=grids[0][0] if single else None,
                requiredRows=grids[0][1] if single else None,
                requiredPanels=required, overlap=overlap, crop=crop, known=True, note=note)


def calculate_required_panels(obj_fov):
    """Geometric full-target count, falling back to one if size is unknown."""
    return panel_plan(obj_fov)['requiredPanels'] or 1


def mosaic_restriction(obj_fov):
    """Explain a native crop, or return an empty string if no crop is planned."""
    return panel_plan(obj_fov)['crop']


def imaging_field(obj_fov):
    """Full sensor envelope in degrees, centred on the aiming point."""
    return tuple(panel_plan(obj_fov)['field'])


def optical_time_factor():
    """Relative time to collect the same photons per pixel on a uniform sky.

    In the small-angle limit, pixel solid angle scales with (pitch / focal
    length)^2 and collecting area with aperture^2. The reference has f/5
    optics and 2.9 µm pixels. Transmission, quantum efficiency, read noise,
    point-source PSFs, filters and processing differ, so this is a planning
    adjustment for extended objects, not a calibrated exposure prediction.
    """
    from config import settings
    scope = (getattr(settings, 'IMAGING', None) or {}).get('instrument', {})
    return ((scope.get('focal_ratio', 5) / 5) * (2.9 / scope.get('pixel_size_um', 2.9))) ** 2


def estimated_seconds_per_panel(magnitude, bortle_index):
    """Unrounded estimate so previously accepted integration is credited first."""
    # Reference exposure of one hour per panel at magnitude 10 and Bortle 4.
    magnitude_factor = 2 ** ((magnitude - 10) / 2.5)
    bortle_factor = (bortle_index / 4) ** 2
    return 3600 * magnitude_factor * bortle_factor * optical_time_factor()


def calculate_required_exposure(magnitude, bortle_index, obj_fov, single_exposure=None):
    """Return estimated integration hours, total whole frames and panel count.

    Without coordinates or time, use a continuum source at zenith in a
    moonless sky. Night plans use the full sampled model in analysis.imaging.
    The original centre-only comparison mode retains its reference formula.
    """
    from config.settings import SINGLE_EXPOSURE

    if single_exposure is None:
        single_exposure = SINGLE_EXPOSURE
    if not math.isfinite(single_exposure) or single_exposure <= 0:
        raise ValueError("Frame duration must be positive and finite")

    from config import settings
    active = settings.IMAGING or {}
    if 'exposure' in active:
        from config.exposure import ZENITH
        from types import SimpleNamespace
        from .exposure import estimate
        prefs = active['exposure']
        if bortle_index != prefs['bortle']:
            if bortle_index not in range(1,10):
                raise ValueError('Choose Bortle 1 to 9.')
            prefs = dict(prefs, sqm=ZENITH[int(bortle_index)-1])
        source = SimpleNamespace(name='', magnitude=magnitude, fov=obj_fov)
        seconds_per_panel = estimate(source,dict(active,exposure=prefs),single_exposure)[0]['raw']
    else:
        seconds_per_panel = estimated_seconds_per_panel(magnitude, bortle_index)
    frames_per_panel = max(1, _round_up_count(seconds_per_panel / single_exposure))
    panels = 1 if mosaic_restriction(obj_fov) else calculate_required_panels(obj_fov)
    frames = frames_per_panel * panels
    return frames * single_exposure / 3600, frames, panels


def is_object_imageable(obj, visibility_duration, bortle_index):
    """
    Determine if object can be imaged successfully given conditions.
    """
    if getattr(obj, 'imaging', {}).get('exposure'):
        return visibility_duration*3600 >= obj.imaging['remaining']
    if not hasattr(obj, 'magnitude') or obj.magnitude is None:
        return False
        
    required_exposure = calculate_required_exposure(obj.magnitude, bortle_index, obj.fov)
    return visibility_duration >= required_exposure[0]


def filter_visible_objects(objects, start_time, end_time, exclude_insufficient=None, use_margins=True):
    """Filter objects based on visibility and exposure requirements"""
    # Import here to avoid circular imports during refactoring
    from config.settings import (
        EXCLUDE_INSUFFICIENT_TIME,
        MIN_VISIBILITY_HOURS,
        VISIBILITY_LIST_THRESHOLD_HOURS,
        BORTLE_INDEX,
    )

    if exclude_insufficient is None:
        exclude_insufficient = EXCLUDE_INSUFFICIENT_TIME

    # Keep compatibility with older wrapper scripts.
    if os.environ.get('FORCE_MULTI_NIGHT_MODE', '').lower() == 'true':
        exclude_insufficient = False

    filtered_objects = []
    insufficient_objects = []
    
    # Reuse the solar mask for every target. The schedule, reports and plots
    # can also reuse the same windows without re-scanning the entire catalog.
    dark_times = set()
    t, end = _instant(start_time), _instant(end_time)
    twilight = get_twilight_angle()
    while t < end:
        if calculate_sun_position(t)[0] < twilight:
            dark_times.add(t)
        t += _MINUTE

    from config import settings

    balcony = getattr(settings, 'BALCONY', None)
    for obj in objects:
        obj.field_size = imaging_field(getattr(obj, 'fov', None))
        periods = find_visibility_window(
            obj, start_time, end_time, use_margins=use_margins, _dark_times=dark_times
        )
        obj.visibility_periods = periods
        obj.exit_reasons = (
            [exit_reason(obj, b, balcony, obj.field_size) for _, b in periods]
            if balcony is not None
            else []
        )
        obj._visibility_key = _visibility_key(obj, start_time, end_time, use_margins)
        obj.visibility_hours = calculate_visibility_duration(periods)
        obj.required_exposure = None
        obj.sufficient_time = obj.is_multi_night_candidate = False
        if not periods or obj.visibility_hours < VISIBILITY_LIST_THRESHOLD_HOURS:
            continue

        required = MIN_VISIBILITY_HOURS
        if 'exposure' in (settings.IMAGING or {}):
            from analysis.imaging import exposure_budget, has_signal
            if has_signal(obj):
                goal, _, remaining, cycle = exposure_budget(obj)
                obj.required_exposure = (goal/3600, round(goal/settings.SINGLE_EXPOSURE),
                                         round(cycle/settings.SINGLE_EXPOSURE))
                required = max(required, remaining/3600)
            else:
                required = math.inf
        elif getattr(obj, 'magnitude', None) is not None:
            obj.required_exposure = calculate_required_exposure(obj.magnitude, BORTLE_INDEX, obj.fov)
            required = max(required, obj.required_exposure[0])

        obj.sufficient_time = obj.visibility_hours >= required
        obj.is_multi_night_candidate = not obj.sufficient_time and not exclude_insufficient
        if obj.sufficient_time or not exclude_insufficient:
            filtered_objects.append(obj)
        else:
            insufficient_objects.append(obj)

    return filtered_objects, insufficient_objects
