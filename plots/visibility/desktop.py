"""
Desktop visibility chart plotting functions.

This module provides advanced visibility chart plotting optimized for desktop displays
with detailed scheduling information, moon interference visualization, and comprehensive
object analysis.
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle, Patch
from datetime import datetime, timedelta

# Import astronomy functions
from astronomy import find_visibility_window, get_local_timezone
from astronomy.time_utils import UTC, local_to_utc, utc_to_local, format_time

# Import utility functions
from ..utils.common import get_abbreviated_name

# Import configuration constants
from config.settings import GRID_ALPHA

# Constants for visibility plotting
FIGURE_SIZE = (15, 10)
MOON_INTERFERENCE_COLOR_RECOMMENDED = '#DAA520'  # Goldenrod for recommended objects
MOON_INTERFERENCE_COLOR_NON_RECOMMENDED = '#F0E68C'  # Khaki for non-recommended objects
SCHEDULED_COLOR = 'red'
INSUFFICIENT_TIME_COLOR = 'pink'
RECOMMENDED_COLOR = 'green'
NON_RECOMMENDED_COLOR = 'gray'

def plot_visibility_chart(objects, start_time, end_time, schedule=None, title="Object Visibility", use_margins=True):
    """
    Create comprehensive visibility chart showing moon interference and scheduled intervals.
    
    This is the main desktop visibility chart function with advanced features:
    - Base bars show full visibility with colors indicating status/moon interference
    - Scheduled intervals are overlaid with hatching
    - Moon interference periods are highlighted
    - Objects are sorted by visibility start time
    - Current time indicator
    - Comprehensive legend
    
    Parameters:
    -----------
    objects : list
        List of celestial objects to plot
    start_time : datetime
        Start time for visibility window
    end_time : datetime
        End time for visibility window
    schedule : list, optional
        List of scheduled observations [(start, end, obj), ...]
    title : str, optional
        Chart title (will be enhanced with date and times)
    use_margins : bool, optional
        Whether to use extended margins (±5°) for visibility boundaries
        
    Returns:
    --------
    tuple
        (fig, ax) matplotlib figure and axes objects
    """
    # Use UTC for all bar widths and comparisons. A local wall clock can
    # repeat or skip an hour even in the middle of one continuous bar.
    local_tz = get_local_timezone()
    start_time, end_time = local_to_utc(start_time), local_to_utc(end_time)
    current_time = datetime.now(UTC)
    enhanced_title = (f"{title} · {start_time.astimezone(local_tz):%Y-%m-%d %H:%M %Z}"
                      f" – {end_time.astimezone(local_tz):%Y-%m-%d %H:%M %Z}")

    # Create figure with settings for this chart only.
    # Avoid closing global figure state, which can remove other plots.
    fig = plt.figure(figsize=FIGURE_SIZE)
    
    # Calculate dynamic height based on number of objects
    dynamic_height = max(10, len(objects) * 0.3 + 4)
    fig.set_size_inches(15, dynamic_height)
    
    # Full-width subplot - no need to reserve space for legend
    ax = fig.add_subplot(111)
    
    # Get visibility periods and sort objects
    rows = _chart_rows(objects, start_time, end_time, use_margins)
    sorted_objects = [obj for obj, _ in rows]

    # Setup plot with corrected timezone handling and enhanced title
    _setup_visibility_chart_axes(ax, enhanced_title, start_time, end_time, local_tz)

    # Add twilight observation window background
    _add_twilight_background(ax, start_time, end_time, len(sorted_objects))

    # Create mapping for recommended objects and scheduled intervals (in UTC)
    recommended_objects = [obj for _, _, obj in schedule] if schedule else []
    scheduled_intervals = {}
    for start, end, target in schedule or []:
        scheduled_intervals.setdefault(target, []).append(
            (local_to_utc(start), local_to_utc(end))
        )

    for i, (obj, periods) in enumerate(rows):
        _plot_object_visibility_bars(ax, i, obj, start_time, end_time, recommended_objects, periods)
        for interval in scheduled_intervals.get(obj, []):
            _plot_scheduled_interval(ax, i, interval, start_time, end_time, periods)

    # Add vertical line for current time if it's within the plot range
    if start_time <= current_time <= end_time:
        ax.plot([current_time, current_time], [-0.5, len(sorted_objects)-0.5],
                color='red', linestyle='-', linewidth=2, label='Current Time')

    # Customize plot axes
    # Keep group numbers consistent with the trajectory and grid order, even
    # after sorting rows by the start of their visibility windows.
    groups = [o for o in objects if getattr(o, 'is_mosaic_group', False)]
    _setup_object_labels(ax, sorted_objects, {id(o): i for i, o in enumerate(groups, 1)})
    ax.grid(True, axis='x', alpha=GRID_ALPHA)
    
    # Add comprehensive legend
    _add_visibility_chart_legend(ax, schedule, sorted_objects)
    
    # Use full figure width
    fig.tight_layout(rect=(0, 0.8 / fig.get_figheight(), 1, 1))
    
    return fig, ax

def create_mosaic_visibility_chart(groups, start_time, end_time):
    """
    Create a visibility chart specifically for mosaic groups.
    
    Parameters:
    -----------
    groups : list
        List of (group, overlap_periods) tuples
    start_time : datetime
        Start time for visibility window
    end_time : datetime
        End time for visibility window
        
    Returns:
    --------
    tuple
        (fig, ax) matplotlib figure and axes objects
    """
    if not groups:
        return None, None
    
    # Setup figure
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Colors for different groups
    colors = ['red', 'blue', 'green', 'purple', 'orange', 'brown', 'pink', 'olive']
    
    local_tz = get_local_timezone()
    start_time, end_time = local_to_utc(start_time), local_to_utc(end_time)
    total_overlap_time = 0.0

    # Plot each mosaic group
    y_position = 0
    group_labels = []
    
    # Plot groups in reverse order so earliest starting group appears at top
    for i, (group, overlap_periods) in enumerate(reversed(groups)):
        color = colors[i % len(colors)]
        
        # Create group label
        if hasattr(group, 'objects') and group.objects:
            # Get abbreviated names of first few objects
            obj_names = [get_abbreviated_name(obj.name) for obj in group.objects[:3]]
            if len(group.objects) > 3:
                group_label = f"{', '.join(obj_names)} +{len(group.objects)-3}"
            else:
                group_label = ', '.join(obj_names)
        else:
            group_label = f"Group {len(groups)-i}"
        
        group_labels.append(group_label)
        
        # Plot overlap periods as horizontal bars
        for period_start, period_end in overlap_periods:
            begin = max(start_time, local_to_utc(period_start))
            finish = min(end_time, local_to_utc(period_end))
            if finish > begin:
                total_overlap_time += (finish - begin).total_seconds() / 3600
                ax.barh(y_position, finish - begin, left=begin,
                        height=0.6, color=color, alpha=0.7,
                        edgecolor='black', linewidth=0.5)

        y_position += 1

    _night_axis(ax, start_time, end_time, local_tz)
    ax.set_ylim(-0.5, len(groups) - 0.5)
    ax.set_xlabel(f'Time ({local_tz})', fontsize=12)

    # Y axis
    ax.set_yticks(range(len(groups)))
    ax.set_yticklabels(group_labels)
    ax.set_ylabel('Mosaic Groups', fontsize=12)
    
    # Grid
    ax.grid(True, axis='x', alpha=0.3)
    ax.set_axisbelow(True)
    
    # Title
    total_groups = len(groups)
    night_date = start_time.astimezone(local_tz).date()
    ax.set_title(f'Mosaic Groups Visibility Chart - {night_date}\n'
                f'{total_groups} groups, {total_overlap_time:.1f}h total observation time', 
                fontsize=14, fontweight='bold', pad=20)
    
    plt.tight_layout()
    return fig, ax

# Helper functions

def _night_axis(ax, start_time, end_time, tz):
    """Locate ticks in elapsed time and label them in the observing zone.

    Locating ticks in wall time skips one of the two autumn 02:00s. Stepping
    through UTC half-hours retains both, skips nonexistent spring hours and
    aligns to whole hours even for zones with fractional UTC offsets.
    """
    start = start_time.astimezone(tz)
    end = end_time.astimezone(tz)
    changes = start.utcoffset() != end.utcoffset()
    cursor = start.replace(minute=0, second=0, microsecond=0).astimezone(UTC)
    major, minor = [], []
    while cursor <= end_time:
        if cursor >= start_time:
            ticks = major if cursor.astimezone(tz).minute == 0 else minor
            ticks.append(cursor)
        cursor += timedelta(minutes=30)
    ax.set_xticks(major or [start])
    ax.set_xticks(minor, minor=True)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M\n%Z' if changes else '%H:%M', tz=tz))
    ax.set_xlim(start_time, end_time)


def _chart_rows(objects, start_time, end_time, use_margins):
    """Reuse site-local planner windows and sort the earliest to the top."""
    rows = []
    start = utc_to_local(local_to_utc(start_time))
    end = utc_to_local(local_to_utc(end_time))
    for obj in objects:
        periods = find_visibility_window(obj, start, end, use_margins=use_margins)
        if periods:
            rows.append((obj, [(local_to_utc(a), local_to_utc(b)) for a, b in periods]))
    rows.sort(key=lambda item: item[1][0][0], reverse=True)
    return rows


def _get_sorted_objects_for_chart(objects, start_time, end_time, use_margins):
    return [obj for obj, _ in _chart_rows(objects, start_time, end_time, use_margins)]


def _setup_visibility_chart_axes(ax, title, start_time, end_time, tz):
    """Setup axes for visibility chart with proper timezone handling."""
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel(f'Local time ({tz})', fontsize=12)
    ax.set_ylabel('Objects', fontsize=12)
    _night_axis(ax, start_time, end_time, tz)


def _plot_object_visibility_bars(ax, index, obj, start_time, end_time, recommended_objects, periods):
    """Plot one base bar per visibility interval, with lunar overlays."""

    is_recommended = obj in recommended_objects
    has_sufficient_time = getattr(obj, 'sufficient_time', True)
    
    # Determine base color
    if not has_sufficient_time:
        color = 'darkmagenta' if is_recommended else INSUFFICIENT_TIME_COLOR
    else:
        color = RECOMMENDED_COLOR if is_recommended else NON_RECOMMENDED_COLOR
    alpha = 0.8 if is_recommended else 0.4
    
    base_zorder = 5

    for begin, finish in periods:
        plot_start = max(begin, start_time)
        plot_end = min(finish, end_time)

        if plot_start >= plot_end: 
            continue

        # If object has moon influence periods, handle moon interference visualization
        if hasattr(obj, 'moon_influence_periods') and obj.moon_influence_periods:
            # First, draw the entire bar in normal color
            ax.barh(index, plot_end - plot_start, left=plot_start, height=0.3,
                   alpha=alpha, color=color, zorder=base_zorder)
                   
            # Then overlay the moon interference segments
            for start_idx, end_idx in obj.moon_influence_periods:
                # Handle both integer indices and datetime objects
                if isinstance(start_idx, datetime) and isinstance(end_idx, datetime):
                    moon_start = start_idx
                    moon_end = end_idx
                elif isinstance(start_idx, int) and isinstance(end_idx, int):
                    # Convert indices to datetime (assuming 1-minute intervals)
                    moon_start = begin + timedelta(minutes=start_idx)
                    moon_end = begin + timedelta(minutes=end_idx)
                else:
                    continue  # Skip invalid entries
                
                # Convert to elapsed time
                moon_start_utc = local_to_utc(moon_start)
                moon_end_utc = local_to_utc(moon_end)
                
                # Clip to plot boundaries
                moon_plot_start = max(moon_start_utc, plot_start)
                moon_plot_end = min(moon_end_utc, plot_end)
                
                if moon_plot_start < moon_plot_end:
                    # Use different colors for moon interference based on recommendation status
                    moon_color = MOON_INTERFERENCE_COLOR_RECOMMENDED if is_recommended else MOON_INTERFERENCE_COLOR_NON_RECOMMENDED
                    ax.barh(index, moon_plot_end - moon_plot_start, 
                           left=moon_plot_start, height=0.3,
                           alpha=0.9, color=moon_color, 
                           zorder=base_zorder + 1)
        else:
            # No moon interference - draw normal bar
            ax.barh(index, plot_end - plot_start, left=plot_start, height=0.3,
                   alpha=alpha, color=color, zorder=base_zorder)
        
        # Keep labels on opposite sides of short bars, including the longer
        # zone-qualified labels in autumn's repeated hour.
        short = (plot_end - plot_start) < (end_time - start_time) * 0.15
        if plot_start != start_time:
            start_time_str = format_time(plot_start)
            ax.text(plot_start, index, start_time_str, 
                    fontsize=8, ha='right' if short else 'left', va='center',
                    color='black', weight='bold',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.9, edgecolor='none'),
                    zorder=10)
        
        # End time label (right side of bar) - only if different from overall end time
        if plot_end != end_time:
            end_time_str = format_time(plot_end)
            ax.text(plot_end, index, end_time_str, 
                    fontsize=8, ha='left' if short else 'right', va='center',
                    color='black', weight='bold',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor='white', alpha=0.9, edgecolor='none'),
                    zorder=10)

def _plot_scheduled_interval(ax, index, scheduled_interval, start_time, end_time, periods):
    """Plot scheduled interval overlay with hatching"""
    sched_start_utc, sched_end_utc = scheduled_interval
    
    # Clip each scheduled interval separately to avoid hatching visibility gaps.
    for begin, finish in periods:
        plot_start = max(sched_start_utc, start_time, begin)
        plot_end = min(sched_end_utc, end_time, finish)
        if plot_start < plot_end:
            ax.barh(index, plot_end - plot_start, left=plot_start, height=0.35,
                    color='none', edgecolor=SCHEDULED_COLOR, hatch='///',
                    linewidth=1.0, alpha=0.9, zorder=9)


def _setup_object_labels(ax, sorted_objects, group_numbers):
    """Setup Y-axis labels for objects"""
    ax.set_yticks(range(len(sorted_objects)))
    
    # Use custom display names that handle mosaic groups specially
    display_names = []
    for obj in sorted_objects:
        if hasattr(obj, 'is_mosaic_group') and obj.is_mosaic_group:
            # For mosaic groups, show abbreviated names of individual objects
            abbreviated_names = [get_abbreviated_name(individual_obj.name)
                                 for individual_obj in obj.objects]
            names = ', '.join(abbreviated_names)
            display_names.append(f"G{group_numbers[id(obj)]:02d} · {names}")
        else:
            # For individual objects, use the standard abbreviated name
            display_names.append(get_abbreviated_name(obj.name))
    
    ax.set_yticklabels(display_names)

def _add_visibility_chart_legend(ax, schedule, sorted_objects):
    """Add comprehensive legend for visibility chart"""
    legend_handles = []
    
    # Moon interference legend entry
    moon_handle = Patch(facecolor=MOON_INTERFERENCE_COLOR_RECOMMENDED, alpha=0.8, 
                        label='Moon Interference')
    legend_handles.append(moon_handle)
    
    # Scheduled observations legend entry
    if schedule:
        sched_handle = Patch(facecolor='none', edgecolor=SCHEDULED_COLOR, 
                           hatch='///', alpha=0.9, label='Scheduled Observation')
        legend_handles.append(sched_handle)
    
    # Insufficient time legend entry
    if any(not getattr(obj, 'sufficient_time', True) for obj in sorted_objects):
        insuf_handle = Patch(facecolor=INSUFFICIENT_TIME_COLOR, alpha=0.4, 
                           label='Insufficient Time')
        legend_handles.append(insuf_handle)
    
    # Recommended vs non-recommended
    rec_handle = Patch(facecolor=RECOMMENDED_COLOR, alpha=0.8, label='Recommended')
    legend_handles.append(rec_handle)
    
    non_rec_handle = Patch(facecolor=NON_RECOMMENDED_COLOR, alpha=0.4, 
                          label='Non-Recommended')
    legend_handles.append(non_rec_handle)
    
    # Add the legend
    if legend_handles:
        legend = ax.legend(handles=legend_handles, loc='lower center',
                           bbox_transform=ax.figure.transFigure,
                           bbox_to_anchor=(0.5, 0.003), ncol=3, fontsize=10)
        legend.set_in_layout(False)

def _add_twilight_background(ax, start_time, end_time, num_objects):
    """Add a subtle background to show the full twilight observation window"""
    from matplotlib.patches import Rectangle
    
    # Add a very subtle background rectangle to show the full observation window
    twilight_bg = Rectangle(
        (start_time, -0.5), 
        end_time - start_time, 
        num_objects,
        facecolor='lightblue', 
        alpha=0.1,
        zorder=0,
        label='Twilight Window'
    )
    ax.add_patch(twilight_bg)

# All astronomical calculation functions are now properly imported from astronomy module 