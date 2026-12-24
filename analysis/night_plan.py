"""One observing night shared by the console and the iOS app.

Dates refer to the evening at the observing site. Keep the public intervals
in site time and do arithmetic, iteration and comparisons in UTC.
"""
from dataclasses import dataclass
from typing import Optional
from datetime import date, datetime, timedelta

from astronomy import (
    calculate_altaz, calculate_moon_phase, calculate_moon_position,
    calculate_required_exposure, filter_visible_objects, find_configured_twilight,
    find_sunset_sunrise, get_local_timezone, is_near_moon,
)
from astronomy.celestial import observing_night, NoSolarEventError, moon_upper_limb_altitude
from astronomy.time_utils import as_utc, utc_to_local
from catalogs import get_objects_from_catalog, get_object_by_name
from config import settings
from models import SchedulingStrategy
from utilities.time_sim import get_current_datetime
from .imaging import describe_imaging, imaging_options, planning_profile
from .mosaic_analysis import create_mosaic_groups
from .reporting import ReportGenerator
from .scheduling import combine_objects_and_groups, generate_observation_schedule


@dataclass
class NightPlan:
    evening: date
    start: datetime
    end: datetime
    sunset: Optional[datetime]
    sunrise: Optional[datetime]
    moon_rise: Optional[datetime]
    moon_set: Optional[datetime]
    moon_phase: float
    visible: list
    insufficient: list
    groups: list
    targets: list
    schedules: dict
    report: str


def _moon_events(start, end):
    """Conventional upper-limb events within the observing window."""
    rise = setting = None
    t, finish = as_utc(start), as_utc(end)
    up = moon_upper_limb_altitude(t) >= 0
    while t < finish:
        lo = t
        t = min(t + timedelta(minutes=1), finish)
        now_up = moon_upper_limb_altitude(t) >= 0
        if now_up != up:
            hi = t
            while hi-lo > timedelta(milliseconds=125):
                mid = lo + (hi-lo)/2
                if (moon_upper_limb_altitude(mid) >= 0) == now_up:
                    hi = mid
                else:
                    lo = mid
            if now_up:
                rise = utc_to_local(hi)
            else:
                setting = utc_to_local(hi)
            up = now_up
    return rise, setting


def _moon_interference(obj):
    """Mark proximity only inside real visibility windows, never across a gap."""
    def near(t):
        # The warning policy uses the apparent centre. Upper-limb times
        # are reported separately for comparison with published almanacs.
        alt, az = calculate_moon_position(t)
        return alt >= 0 and is_near_moon(*calculate_altaz(obj, t), alt, az, obj.magnitude, t)

    periods = []
    for a, b in obj.visibility_periods:
        t, finish = as_utc(a), as_utc(b)
        opened = t if near(t) else None
        # Align the one-minute samples for all targets so the cached lunar
        # coordinates are reused even with sub-second target rise times.
        tick = t.replace(second=0, microsecond=0) + timedelta(minutes=1)
        while t < finish:
            nxt = min(tick, finish)
            state = near(nxt)
            if state != (opened is not None):
                lo, hi = t, nxt
                while hi-lo > timedelta(seconds=1):
                    mid = lo + (hi-lo)/2
                    if near(mid) == state:
                        hi = mid
                    else:
                        lo = mid
                if state:
                    opened = hi
                else:
                    periods.append((utc_to_local(opened), utc_to_local(hi)))
                    opened = None
            t = nxt
            tick += timedelta(minutes=1)
        if opened is not None and opened < finish:
            periods.append((utc_to_local(opened), b))
    obj.moon_influence_periods = periods
    obj.near_moon = bool(periods)


def build_night_plan(evening=None, *, now=None, objects=None, multi_night=True,
                     mosaic=True, mosaic_only=False, no_duplicates=True,
                     use_margins=True, strategy=SchedulingStrategy.LONGEST_DURATION,
                     object_name=None, object_type=None):
    """Build the complete night. Multi-night mode retains partial exposures."""
    if evening is None:
        start, end = observing_night(now or get_current_datetime(get_local_timezone()))
        # At high latitudes dusk may start after local midnight.
        evening = start.date() - timedelta(days=int(start.hour < 12))
    else:
        start, end = find_configured_twilight(evening)
    profile = planning_profile.get()
    if profile is not None:
        profile.prepare_night(evening, now)
    try:
        sunset, sunrise = find_sunset_sunrise(evening)
    except NoSolarEventError:
        # The Sun can cross the twilight threshold without rising.
        sunset = sunrise = None

    if objects is None:
        objects = get_objects_from_catalog()
    if object_name:
        match = get_object_by_name(object_name, objects)
        objects = [match] if match else []
    if object_type:
        objects = [o for o in objects if object_type.casefold() in
                   (getattr(o, 'object_type', '') or '').casefold()]

    # A caller may reuse a catalog while switching devices, sites or dates.
    # Do not expose an old score on a target filtered out of the new plan.
    objects = list(objects)
    for obj in objects:
        obj.imaging = {}
    opts = imaging_options()
    opts.pop('_models', None)
    if '_log' in opts:
        # Auto and simulated nights can differ from the current calendar date.
        from config.session import logged_integration
        opts['progress'] = logged_integration(opts['_log'], evening)
    multi_night = multi_night and opts.get('multi_night', True)
    visible, insufficient = filter_visible_objects(
        objects, start, end, exclude_insufficient=False if multi_night else None,
        use_margins=use_margins)
    candidates = visible + insufficient
    groups = []
    if mosaic or mosaic_only or strategy == SchedulingStrategy.MOSAIC_GROUPS:
        groups = create_mosaic_groups(candidates, start, end, use_margins=use_margins)
    for group in groups:
        if 'exposure' in opts:
            continue  # describe_imaging budgets the limiting member below.
        required = settings.MIN_VISIBILITY_HOURS
        if group.magnitude is not None:
            group.required_exposure = calculate_required_exposure(
                group.magnitude, settings.BORTLE_INDEX, group.fov)
            required = max(required, group.required_exposure[0])
        group.sufficient_time = group.visibility_hours >= required
        group.is_multi_night_candidate = multi_night and not group.sufficient_time
    moon_rise, moon_set = _moon_events(start, end)
    phase = calculate_moon_phase(start)
    for obj in candidates + groups:
        _moon_interference(obj)
        describe_imaging(obj, start, multi_night)

    if opts and not multi_night:
        # The ledger may make a remaining integration fit, even when the
        # whole unstarted goal could not fit. Compare continuous windows.
        visible = [obj for obj in candidates if obj.sufficient_time]
        insufficient = [obj for obj in candidates if not obj.sufficient_time]
        groups = [group for group in groups if group.sufficient_time]
    targets = groups if mosaic_only else combine_objects_and_groups(
        visible, groups, strategy, no_duplicates)
    # Keep every visible group available to Targets, Sky and Charts, even
    # when the device cannot schedule it. Only bookable groups can suppress
    # their individual members in the scheduler.
    bookable = targets
    if profile is not None:
        eligible = [group for group in groups if profile.keep_group(group)]
        bookable = eligible if mosaic_only else combine_objects_and_groups(
            visible, eligible, strategy, no_duplicates)

    report = ReportGenerator(start, settings.DEFAULT_LOCATION, end, use_margins, evening)
    reported = visible if opts else candidates
    affected = [obj for obj in reported if obj.near_moon]
    report.generate_quick_summary(reported, affected, start, end, phase)
    report.generate_timing_section(sunset, sunrise, start, end, moon_rise, moon_set)
    report.generate_moon_conditions(phase, affected)
    if not candidates:
        report.add_section("TARGETS", "No objects are visible under current conditions.\n")
    if groups or mosaic or mosaic_only:
        report.generate_mosaic_section(groups)
    if not mosaic_only:
        individuals = [o for o in targets if not getattr(o, 'is_mosaic_group', False)]
        excluded = {o.name for g in groups for o in g.objects} if no_duplicates else set()
        report.generate_object_sections(individuals, [o for o in insufficient if o.name not in excluded])

    schedules = {}
    for mode in SchedulingStrategy:
        schedules[mode] = generate_observation_schedule(
            bookable, start, end, strategy=mode, use_margins=use_margins,
            multi_night=multi_night)
        report.generate_schedule_section(schedules[mode], mode)

    return NightPlan(evening, start, end, sunset, sunrise, moon_rise, moon_set,
                     phase, visible, insufficient, groups, targets, schedules,
                     report.generate_report())
