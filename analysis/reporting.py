"""
Schedule reporting and formatting functions.
"""

from astronomy import (
    format_time, calculate_required_exposure, get_moon_phase_icon,
    find_visibility_window, calculate_visibility_duration, utc_to_local,
    calculate_required_panels
)
from config import settings
from astronomy.time_utils import as_utc
from astronomy.celestial import calculate_moon_illumination
import math
from .imaging import DEFAULT_WEIGHTS, imaging_options


def _elapsed(a, b):
    return (as_utc(b) - as_utc(a)).total_seconds()


def _windows(periods):
    return ", ".join(f"{format_time(a)} - {format_time(b)}" for a, b in periods)


def _duration(seconds):
    """Keep short integrations and fractional frame lengths visible."""
    hours, seconds = divmod(round(seconds, 6), 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = []
    if hours:
        parts.append(f"{hours:,.0f}h")
    if minutes:
        parts.append(f"{minutes:.0f}m")
    if seconds:
        parts.append(f"{seconds:.6f}".rstrip('0').rstrip('.') + "s")
    return ' '.join(parts) or '0s'


def _frames(count):
    return f"{count:,} {'frame' if count == 1 else 'frames'}"


def _goal(obj, bortle=None):
    """Use the planner's target-specific estimate, including the lunar background."""
    estimate = getattr(obj, 'required_exposure', None)
    if estimate is not None or getattr(obj, 'magnitude', None) is None:
        return estimate
    # Compatibility with scripts passing unplanned catalogue entries.
    return calculate_required_exposure(obj.magnitude, settings.BORTLE_INDEX if bortle is None else bortle,
                                       obj.fov)


def _goal_label(obj):
    return ' (clear-window average)' if (getattr(obj, 'imaging', None) or {}).get('exposure') else ''


def _exposure_lines(obj):
    """Keep the field actually budgeted distinct from full geometric coverage."""
    info = getattr(obj, 'imaging', None) or {}
    grid = info.get('grid')
    if grid:
        columns, rows = grid['columns'], grid['rows']
        if columns and rows:
            count = grid['panels']
            yield f"Planned grid {columns} × {rows} · {count} {'panel' if count == 1 else 'panels'}"
        if grid.get('crop'):
            cols, rows = grid['requiredColumns'], grid['requiredRows']
            size = f"{cols} × {rows} · " if cols and rows else ""
            yield f"Full coverage would need {size}{grid['requiredPanels']} panels"
        if grid.get('note'):
            yield grid['note']
    if info.get('crop'):
        yield info['crop']
    model = info.get('exposure')
    if model:
        yield (f"Per panel {_duration(model['perPanel'])} · {_frames(model['framesPerPanel'])} · "
               f"{model['spectrum']}")
        if model.get('surface') is not None:
            yield f"{model['method']} · {model['surface']:.2f} mag/arcsec²"
        yield (f"Sky with Moon {model['background']:.2f} mag/arcsec² · "
               f"Moon exposure factor {model['moonFactor']:.3f}× vs moonless")
        if model.get('sub95') is not None:
            yield (f"Sky {model['skyRate']:.3g} e⁻/px/s · {model['sub95']:.2g}s per frame "
                   "for ≤5% read-noise loss, subject to tracking and camera limits")
        yield from model.get('warnings', ())


def _slot_lines(obj, start, end, panels):
    """Translate the booked interval into balanced frames and progress."""
    info = getattr(obj, 'imaging', None) or {}
    if not info.get('remaining'):
        return
    seconds = _elapsed(start, end)
    shot_count = round(seconds / settings.SINGLE_EXPOSURE)
    yield f"{start:%H:%M:%S %Z} – {end:%H:%M:%S %Z} · {shot_count} × {settings.SINGLE_EXPOSURE:g}s"
    if panels > 1:
        yield f"{_frames(shot_count // panels)} per panel in this slot"
    if info.get('exposure'):
        from .imaging import slot_progress
        completion = slot_progress(obj, start, end)
        if completion >= 1:
            yield "This slot should complete the remaining goal."
        else:
            fraction = '<1%' if completion < .01 else f'{min(99, round(completion * 100))}%'
            yield f"This slot should cover {fraction} of the remaining goal."
    else:
        yield f"{_duration(max(0, info['remaining'] - seconds))} left after this slot"


def moon_illumination(phase):
    """Approximate lit fraction from the Moon's elongation cycle."""
    return (1 - math.cos(2 * math.pi * phase)) / 2


def print_schedule_strategy_report(schedule, strategy):
    """Print schedule details based on strategy"""
    print(f"\nObservation Schedule ({strategy.value})")
    print("=" * 50)
    
    total_objects = len(schedule)
    total_time = sum(_elapsed(start, end) for start, end, _ in schedule)
    
    print(f"Total objects: {total_objects}")
    print(f"Total observation time: {_duration(total_time)}")
    
    for start, end, obj in schedule:
        print(f"\n{obj.name}")
        print(f"Start: {format_time(start)}")
        print(f"End: {format_time(end)}")
        print(f"Duration: {_duration(_elapsed(start, end))}")
        goal = _goal(obj)
        if goal:
            exposure_time, frames, panels = goal
            print(f"Required exposure: {_duration(exposure_time * 3600)} · {_frames(frames)}{_goal_label(obj)}")
            print(f"Panels: {panels}")
            for line in _slot_lines(obj, start, end, panels):
                print(line)
        for line in _exposure_lines(obj):
            print(line)


def generate_schedule_section_content(schedule, strategy):
    """Generate schedule section content for reports"""
    if not schedule:
        return f"Strategy: {strategy.value}\nNo schedule generated.\n"
        
    content = f"Strategy: {strategy.value}\n\n"
    
    # Calculate total time and format schedule
    total_time = sum(_elapsed(start, end) for start, end, _ in schedule)
    content += f"Total objects: {len(schedule)}\n"
    content += f"Total observation time: {_duration(total_time)}\n\n"
    
    for start, end, obj in schedule:
        seconds = _elapsed(start, end)
        content += (
            f"{obj.name}\n"
            f"  Start: {format_time(start)}\n"
            f"  End: {format_time(end)}\n"
            f"  Duration: {_duration(seconds)}\n"
        )
        goal = _goal(obj)
        if goal:
            exposure_time, frames, panels = goal
            content += f"  Required exposure: {_duration(exposure_time * 3600)} · {_frames(frames)}{_goal_label(obj)}\n"
            if panels > 1:
                content += f"  Mosaic panels: {panels}\n"
            for line in _slot_lines(obj, start, end, panels):
                content += f"  {line}\n"
            crop = (getattr(obj, 'imaging', None) or {}).get('crop')
            if crop:
                content += f"  {crop}\n"
        content += "\n"
    
    return content


def print_combined_report(objects, start_time, end_time, bortle_index):
    """Print a combined report including visibility and imaging information."""
    print("\nNIGHT OBSERVATION REPORT")
    print(f"Date: {start_time.date()}")
    print(f"Location: {settings.DEFAULT_LOCATION['name']}")
    print("-" * 50)
    
    # Sort objects by visibility duration for the entire night
    sorted_objects = []
    for obj in objects:
        visibility_periods = find_visibility_window(obj, start_time, end_time, use_margins=True)
        if visibility_periods:
            duration = calculate_visibility_duration(visibility_periods)
            # Store the visibility periods with the object for later use
            obj.visibility_periods = visibility_periods
            sorted_objects.append((obj, duration))
    
    # Sort by duration in descending order
    sorted_objects.sort(key=lambda x: x[1], reverse=True)
    
    # Print visibility information for each object
    for obj, duration in sorted_objects:
        
        # Calculate total visibility duration in hours
        hours = duration
        
        # Get imaging requirements
        required_exposure = _goal(obj, bortle_index)
        
        print(f"\n{obj.name}:")
        print(f"Visibility: {_windows(obj.visibility_periods)} ({hours:.1f} hours)")
        
        if required_exposure is not None:
            print(f"Planned panels: {required_exposure[2]}")
            print(f"Required exposure: {_duration(required_exposure[0] * 3600)}{_goal_label(obj)}")
        elif obj.fov:
            print(f"Required panels: {calculate_required_panels(obj.fov)}")
        for line in _exposure_lines(obj):
            print(line)
        
        # Check if object is near moon during any visibility period
        if hasattr(obj, 'near_moon') and obj.near_moon:
            print("WARNING: Object will be near the moon during some visibility periods")
        
        # Check if object has sufficient time for imaging
        if required_exposure is not None:
            enough = getattr(obj, 'sufficient_time', hours >= required_exposure[0])
            if enough:
                print("✓ Sufficient time for imaging")
            else:
                print("✗ Insufficient time for imaging")
    
    print("\n" + "-" * 50)


def print_objects_by_type(objects, abbreviate=False):
    """Print objects organized by type"""
    objects_by_type = {}
    for obj in objects:
        obj_type = getattr(obj, 'type', 'unknown')
        if obj_type not in objects_by_type:
            objects_by_type[obj_type] = []
        objects_by_type[obj_type].append(obj)
    
    print("\nObjects by type:")
    print("=" * 50)
    for obj_type, obj_list in objects_by_type.items():
        print(f"\n{obj_type.replace('_', ' ').title()} ({len(obj_list)}):")
        for obj in obj_list:
            print(f"  {obj.name}")
            if not abbreviate:
                if hasattr(obj, 'fov') and obj.fov:
                    print(f"    FOV: {obj.fov}")
                if hasattr(obj, 'comments') and obj.comments:
                    print(f"    Comments: {obj.comments}") 

class ReportGenerator:
    """Class to handle report generation and formatting"""
    def __init__(self, date, location_data, end_time=None, use_margins=True, evening=None):
        self.evening = evening or date.date()
        self.end_time = end_time
        self.use_margins = use_margins
        self.date = date
        self.location = location_data
        self.sections = []
        
    def add_section(self, title, content):
        """Add a section to the report"""
        self.sections.append({
            'title': title,
            'content': content
        })
    
    def format_section(self, section):
        """Format a single section"""
        output = f"\n{section['title']}\n"
        output += "=" * len(section['title']) + "\n"
        output += section['content']
        return output
    
    def generate_quick_summary(self, visible_objects, moon_affected_objects, start_time, end_time, moon_phase):
        """Generate quick summary section"""
        moon_icon, phase_name = get_moon_phase_icon(moon_phase)
        
        # Always show as full observation window (reverted from partial night filtering)
        observation_window_label = "Observation Window"
        
        content = (
            f"Date: {self.evening}\n"
            f"Location: {self.location['name']}\n\n"
            f"Observable Objects: {len(visible_objects)} total ({len(moon_affected_objects)} affected by moon)\n"
            f"{observation_window_label}: {format_time(start_time)} - {format_time(end_time)}\n"
            f"Moon Phase: {moon_icon} {phase_name} ({calculate_moon_illumination(self.date):.1%} illuminated)\n"
            f"Sky brightness: Bortle {settings.BORTLE_INDEX}\n"
            f"Telescope: {settings.SCOPE_NAME}\n"
            f"Local time: {settings.TIMEZONE}, {start_time:%Z %z} to {end_time:%Z %z}\n"
            f"Elapsed: {_elapsed(start_time, end_time) / 3600:.2f} hours\n"
        )
        opts = imaging_options()
        if opts:
            scope = opts['instrument']
            view = getattr(settings, 'BALCONY', None)
            content += (f"Mount: {opts['mount'].upper()} · {scope.get('sensor_model', '')} · "
                        f"{settings.SCOPE_FOV_WIDTH:.3f}° × {settings.SCOPE_FOV_HEIGHT:.3f}°\n"
                        f"Frames: {settings.SINGLE_EXPOSURE:g}s · "
                        f"Setup and each change: {opts.get('overhead', 0):g}s\n"
                        f"Best window weights (span / completion / altitude / Moon / framing / priority): "
                        + ' / '.join(f'{w:g}' for w in opts.get('weights', DEFAULT_WEIGHTS)) + '\n')
            model = opts.get('exposure')
            if model:
                from astronomy.exposure import NPIX
                origin = 'measured' if model['measured'] else 'estimated from Bortle'
                noise = 'calibrated' if model.get('calibrated') else 'assumed'
                content += (
                    f"Moonless sky {model['sqm']:.2f} mag/arcsec² ({origin})\n"
                    f"Filter {model['filterLabel']} · Gain {model['gainLabel']} · "
                    f"Target SNR {model['snr']:g} over {NPIX} pixels\n"
                    f"Read noise {model['readNoise']:.3g} e⁻ ({noise}) · Dark current {model['dark']:g} e⁻/pixel/s · "
                    f"Throughput {model['throughput']:.1%}\n"
                    "Exposure goals use clear-window averages including scattered moonlight. "
                    "Each slot accounts for sky changes during that block. "
                    "Moon proximity warnings are separate.\n"
                )
            if view:
                content += (f"Opening: {view.profile['mode']} · "
                            f"clearance {view.profile['margin']:g}° inward\n")
        self.add_section("QUICK SUMMARY", content)
    
    def generate_timing_section(self, sunset, sunrise, twilight_evening, twilight_morning, moon_rise, moon_set):
        """Generate timing information section"""
        self.end_time = twilight_morning
        content = (
            f"Sunset: {format_time(sunset) if sunset else 'no crossing'}\n"
            f"{settings.TWILIGHT_TYPE.title()} dusk: {format_time(twilight_evening)}\n"
        )
        if moon_rise:
            content += f"Moon Rise: {format_time(moon_rise)}\n"
        if moon_set:
            content += f"Moon Set: {format_time(moon_set)}\n"
        content += (
            f"{settings.TWILIGHT_TYPE.title()} dawn: {format_time(twilight_morning)}\n"
            f"Sunrise: {format_time(sunrise) if sunrise else 'no crossing'}\n"
        )
        self.add_section("TIMING INFORMATION", content)
    
    def generate_moon_conditions(self, moon_phase, moon_affected_objects):
        """Generate moon conditions section"""
        moon_icon, phase_name = get_moon_phase_icon(moon_phase)
        content = (
            f"Phase at dusk: {moon_icon} {phase_name} ({calculate_moon_illumination(self.date):.1%} illuminated)\n"
            f"Objects affected by moon: {len(moon_affected_objects)}\n\n"
        )
        if moon_affected_objects:
            content += "Affected objects:\n"
            for obj in moon_affected_objects:
                periods = getattr(obj, 'moon_influence_periods', [])
                
                # Calculate total minutes properly from timedelta objects
                total_minutes = sum(
                    int(_elapsed(start, end) / 60)
                    for start, end in periods
                )
                
                # Get the actual time ranges for interference
                if periods:
                    interference_times = []
                    for start, end in periods:
                        # Convert to local time for display
                        local_start = utc_to_local(start)
                        local_end = utc_to_local(end)
                        interference_times.append(f"{format_time(local_start)}-{format_time(local_end)}")
                    
                    interference_str = ", ".join(interference_times)
                    content += f"- {obj.name} ({total_minutes} minutes of interference, during: {interference_str})\n"
                else:
                    content += f"- {obj.name} ({total_minutes} minutes of interference)\n"
        else:
            content += "No objects are significantly affected by moon proximity.\n"
        self.add_section("MOON CONDITIONS", content)
    
    def generate_object_sections(self, visible_objects, insufficient_objects):
        """Generate sections for different object categories"""
        done = [o for o in visible_objects if getattr(o, 'imaging', {}).get('goal')
                and not o.imaging['remaining']]
        multi = [o for o in visible_objects if getattr(o, 'is_multi_night_candidate', False)]
        singles = [o for o in visible_objects if o not in multi and o not in done]
        categories = (
            ("PRIME TARGETS", [o for o in singles if not getattr(o, 'near_moon', False)]),
            ("MOON-AFFECTED TARGETS", [o for o in singles if getattr(o, 'near_moon', False)]),
            ("MULTI-NIGHT CANDIDATES", multi),
            ("TIME-LIMITED TARGETS", insufficient_objects),
            ("COMPLETED TARGETS", done),
        )
        for title, targets in categories:
            if targets:
                self.add_section(title, self._format_object_list("", targets))

    def generate_mosaic_section(self, groups):
        if groups:
            content = self._format_object_list(
                f"{len(groups)} groups with overlapping visibility windows", groups)
        else:
            content = "No qualifying groups this night.\n"
        self.add_section("MOSAIC GROUPS", content)

    def _format_object_list(self, header, objects):
        """Use the exact intervals used for selection, including after midnight."""
        if self.end_time is None:
            from astronomy import find_configured_twilight
            self.end_time = find_configured_twilight(self.date)[1]
        rows = []
        for obj in objects:
            periods = find_visibility_window(obj, self.date, self.end_time, self.use_margins)
            if periods:
                rows.append((obj, periods))
        lines = [header] if header else []
        for obj, periods in sorted(rows, key=lambda row: as_utc(row[1][0][0])):
            hours = calculate_visibility_duration(periods)
            lines.extend([obj.name, f"Visibility: {_windows(periods)} ({hours:.2f} hours)"])
            if getattr(obj, 'is_mosaic_group', False):
                for member in obj.objects:
                    lines.append(f"  {member.name} · {_windows(member.visibility_periods)}")
                if getattr(obj, 'is_multi_night_candidate', False):
                    lines.append("Multi-night candidate")
            if getattr(obj, 'moon_influence_periods', None):
                lines.append("Moon interference: " + _windows(obj.moon_influence_periods))
            if getattr(obj, 'object_type', None):
                lines.append(f"Type: {obj.object_type}")
            if obj.fov:
                lines.append(f"Field of view: {obj.fov}")
            info = getattr(obj, 'imaging', None) or {}
            goal = _goal(obj)
            if goal:
                exposure, frames, panels = goal
                if obj.magnitude is not None:
                    label = "Group magnitude (estimate)" if getattr(obj, 'is_mosaic_group', False) else "Magnitude"
                    lines.append(f"{label}: {obj.magnitude:.2f}")
                if panels > 1 and not info.get('grid'):
                    lines.append(f"Mosaic panels needed: {panels}")
                lines.append(f"Recommended exposure: {_duration(exposure * 3600)} · "
                             f"{frames:,} × {settings.SINGLE_EXPOSURE:g}s{_goal_label(obj)}")
            else:
                lines.append("Magnitude unknown. No exposure estimate.")
            lines.extend(_exposure_lines(obj))
            if 'longest' in info and imaging_options():
                lines.append(f"Longest usable block: {info['longest']/60:.1f} min · "
                             f"Imaging score: {info['score']:.1f}/100 · Priority: {info['priority']}/5")
                if info.get('best'):
                    lines.append(f"Best individual block  {info['best'][2]} – {info['best'][3]}")
                if info['goal']:
                    lines.append(f"Logged: {_duration(info['logged'])} · Remaining: {_duration(info['remaining'])}")
                if info['reason']:
                    lines.append(info['reason'])
                for (_, end), reason in zip(periods, getattr(obj, 'exit_reasons', ())):
                    lines.append(f"  {format_time(end)} · {reason}")
            lines.append("")
        return "\n".join(lines)

    def generate_schedule_section(self, schedule, strategy):
        """Generate schedule section using the reporting module"""
        content = generate_schedule_section_content(schedule, strategy)
        self.add_section("RECOMMENDED SCHEDULE", content)
    
    def generate_report(self):
        """Generate the complete report"""
        output = "NIGHT OBSERVATION REPORT\n"
        output += "=" * 23 + "\n"
        
        for section in self.sections:
            output += self.format_section(section)
            
        return output

# ============= VISIBILITY FUNCTIONS =============

# ============= TWILIGHT AND NIGHT FUNCTIONS =============

# ============= OBJECT SELECTION FUNCTIONS =============
# Object selection functions have been moved to analysis.object_selection module

# ============= PLOTTING FUNCTIONS =============

